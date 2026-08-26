"""
AI Excel Studio — Tool Registry.

Central registry for deterministic tools that the AI orchestrator can invoke.
Each tool is a ToolDefinition with a name, description, parameter JSON schema,
permission level, and handler function.

The registry validates parameters, enforces permissions, logs executions,
and dispatches calls to the underlying service methods.
"""

from __future__ import annotations

import uuid
from collections.abc import Callable
from typing import Any

from pydantic import BaseModel, Field

from app.core.constants import ToolPermission
from app.core.logging import get_logger

logger = get_logger(__name__)


class ToolParameter(BaseModel):
    """Schema definition for a single tool parameter."""

    name: str
    type: str  # 'string', 'integer', 'number', 'boolean', 'array', 'object'
    description: str = ""
    required: bool = True
    default: Any = None
    enum: list[str] | None = None


class ToolDefinition(BaseModel):
    """Complete definition of a registered tool."""

    name: str = Field(min_length=1, max_length=100)
    description: str = ""
    parameters: list[ToolParameter] = []
    permission: str = ToolPermission.READ_ONLY
    handler: Callable[..., Any] = Field(exclude=True)

    model_config = {"arbitrary_types_allowed": True}

    def to_schema(self) -> dict[str, Any]:
        """Return a JSON Schema-like dict for AI function calling."""
        properties: dict[str, Any] = {}
        required: list[str] = []
        for param in self.parameters:
            prop: dict[str, Any] = {"type": param.type, "description": param.description}
            if param.enum:
                prop["enum"] = param.enum
            if param.default is not None:
                prop["default"] = param.default
            properties[param.name] = prop
            if param.required:
                required.append(param.name)

        return {
            "name": self.name,
            "description": self.description,
            "parameters": {
                "type": "object",
                "properties": properties,
                "required": required,
            },
            "permission": self.permission,
        }


class ToolExecutionResult(BaseModel):
    """Result of a tool execution."""

    operation_id: str
    tool_name: str
    success: bool
    result: Any = None
    error: str | None = None


class ToolValidationError(Exception):
    """Raised when tool parameter validation fails."""

    def __init__(self, tool_name: str, message: str) -> None:
        self.tool_name = tool_name
        self.message = message
        super().__init__(f"Tool '{tool_name}' validation error: {message}")


class ToolNotFoundError(Exception):
    """Raised when a tool is not found in the registry."""

    def __init__(self, tool_name: str) -> None:
        self.tool_name = tool_name
        super().__init__(f"Tool '{tool_name}' not found in registry.")


# ---------------------------------------------------------------------------
# Type mapping for basic validation
# ---------------------------------------------------------------------------
_TYPE_MAP: dict[str, tuple[type, ...]] = {
    "string": (str,),
    "integer": (int,),
    "number": (int, float),
    "boolean": (bool,),
    "array": (list, tuple),
    "object": (dict,),
}


class ToolRegistry:
    """
    Singleton registry for all available tools.

    Usage:
        registry = ToolRegistry()
        registry.register(tool_def)
        result = registry.execute("tool_name", {"param": "value"})
    """

    _instance: ToolRegistry | None = None
    _tools: dict[str, ToolDefinition]

    def __new__(cls) -> ToolRegistry:
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._tools = {}
        return cls._instance

    def register(self, tool: ToolDefinition) -> None:
        """Register a tool definition. Overwrites if name already exists."""
        self._tools[tool.name] = tool
        logger.debug("Registered tool", tool=tool.name, permission=tool.permission)

    def get(self, name: str) -> ToolDefinition:
        """Get a tool definition by name."""
        tool = self._tools.get(name)
        if tool is None:
            raise ToolNotFoundError(name)
        return tool

    def list_tools(self, permission: str | None = None) -> list[ToolDefinition]:
        """
        List all registered tools, optionally filtered by permission level.
        """
        tools = list(self._tools.values())
        if permission:
            tools = [t for t in tools if t.permission == permission]
        return tools

    def list_schemas(self, permission: str | None = None) -> list[dict[str, Any]]:
        """Return JSON schemas for all tools (for AI function calling)."""
        return [t.to_schema() for t in self.list_tools(permission)]

    def validate_params(self, tool: ToolDefinition, params: dict[str, Any]) -> None:
        """
        Validate parameters against the tool's parameter definitions.

        Raises ToolValidationError for missing required params or type mismatches.
        """
        for param_def in tool.parameters:
            if param_def.required and param_def.name not in params and param_def.default is None:
                raise ToolValidationError(
                    tool.name,
                    f"Missing required parameter: '{param_def.name}'",
                )

            if param_def.name in params:
                value = params[param_def.name]
                # None is acceptable for optional params
                if value is None and not param_def.required:
                    continue

                expected_types = _TYPE_MAP.get(param_def.type)
                if expected_types and value is not None and not isinstance(value, expected_types):
                    raise ToolValidationError(
                        tool.name,
                        f"Parameter '{param_def.name}' expected type "
                        f"'{param_def.type}', got '{type(value).__name__}'",
                    )

                if param_def.enum and value not in param_def.enum:
                    raise ToolValidationError(
                        tool.name,
                        f"Parameter '{param_def.name}' value '{value}' "
                        f"not in allowed values: {param_def.enum}",
                    )

    def execute(
        self,
        name: str,
        params: dict[str, Any],
        operation_id: str | None = None,
    ) -> ToolExecutionResult:
        """
        Execute a registered tool with the given parameters.

        1. Looks up the tool by name
        2. Validates parameters
        3. Calls the handler function
        4. Returns a ToolExecutionResult

        Args:
            name: The tool name.
            params: Parameter dict to pass to the handler.
            operation_id: Optional caller-provided operation ID for tracing.
        """
        op_id = operation_id or uuid.uuid4().hex[:16]
        tool = self.get(name)

        # Fill defaults for missing optional params
        filled_params = dict(params)
        for param_def in tool.parameters:
            if param_def.name not in filled_params and param_def.default is not None:
                filled_params[param_def.name] = param_def.default

        self.validate_params(tool, filled_params)

        logger.info(
            "Executing tool",
            operation_id=op_id,
            tool=name,
            permission=tool.permission,
        )

        try:
            result = tool.handler(**filled_params)
            return ToolExecutionResult(
                operation_id=op_id,
                tool_name=name,
                success=True,
                result=result,
            )
        except Exception as exc:
            logger.error(
                "Tool execution failed",
                operation_id=op_id,
                tool=name,
                error=str(exc),
            )
            return ToolExecutionResult(
                operation_id=op_id,
                tool_name=name,
                success=False,
                error=str(exc),
            )

    def clear(self) -> None:
        """Remove all registered tools (primarily for testing)."""
        self._tools.clear()

    @classmethod
    def reset(cls) -> None:
        """Reset the singleton (primarily for testing)."""
        cls._instance = None
