"""
AI Excel Studio — Tool Registry Unit Tests.

Tests tool registration, retrieval, parameter validation, permission checks,
and execution dispatch.
"""

import pytest

from app.core.constants import ToolPermission
from app.tools.registry import (
    ToolDefinition,
    ToolNotFoundError,
    ToolParameter,
    ToolRegistry,
    ToolValidationError,
)


@pytest.fixture(autouse=True)
def clean_registry() -> None:
    """Reset the singleton registry before each test."""
    ToolRegistry.reset()


def _dummy_handler(name: str, count: int = 1) -> dict:
    """Simple handler for testing."""
    return {"name": name, "count": count}


def _error_handler(message: str) -> None:
    """Handler that raises an error for testing."""
    raise ValueError(f"Test error: {message}")


def _make_test_tool(
    name: str = "test_tool",
    permission: str = ToolPermission.READ_ONLY,
) -> ToolDefinition:
    """Create a test tool definition."""
    return ToolDefinition(
        name=name,
        description="A test tool for unit tests.",
        parameters=[
            ToolParameter(name="name", type="string", description="Name param."),
            ToolParameter(
                name="count", type="integer",
                description="Count param.", required=False, default=1,
            ),
        ],
        permission=permission,
        handler=_dummy_handler,
    )


class TestToolRegistration:
    """Tests for registering and retrieving tools."""

    def test_register_and_get(self) -> None:
        registry = ToolRegistry()
        tool = _make_test_tool()
        registry.register(tool)
        retrieved = registry.get("test_tool")
        assert retrieved.name == "test_tool"
        assert retrieved.permission == ToolPermission.READ_ONLY

    def test_get_nonexistent_tool(self) -> None:
        registry = ToolRegistry()
        with pytest.raises(ToolNotFoundError, match="no_such_tool"):
            registry.get("no_such_tool")

    def test_list_all_tools(self) -> None:
        registry = ToolRegistry()
        registry.register(_make_test_tool("tool_a"))
        registry.register(_make_test_tool("tool_b"))
        registry.register(_make_test_tool("tool_c"))
        all_tools = registry.list_tools()
        assert len(all_tools) == 3
        names = {t.name for t in all_tools}
        assert names == {"tool_a", "tool_b", "tool_c"}

    def test_list_tools_by_permission(self) -> None:
        registry = ToolRegistry()
        registry.register(_make_test_tool("read_tool", ToolPermission.READ_ONLY))
        registry.register(_make_test_tool("write_tool", ToolPermission.DATA_MODIFY))
        registry.register(_make_test_tool("create_tool", ToolPermission.FILE_CREATE))

        read_tools = registry.list_tools(permission=ToolPermission.READ_ONLY)
        assert len(read_tools) == 1
        assert read_tools[0].name == "read_tool"

    def test_register_overwrites(self) -> None:
        registry = ToolRegistry()
        registry.register(_make_test_tool("tool"))
        registry.register(ToolDefinition(
            name="tool",
            description="Updated tool",
            parameters=[],
            permission=ToolPermission.DATA_MODIFY,
            handler=_dummy_handler,
        ))
        tool = registry.get("tool")
        assert tool.description == "Updated tool"

    def test_list_schemas(self) -> None:
        registry = ToolRegistry()
        registry.register(_make_test_tool())
        schemas = registry.list_schemas()
        assert len(schemas) == 1
        schema = schemas[0]
        assert schema["name"] == "test_tool"
        assert "parameters" in schema
        assert "name" in schema["parameters"]["properties"]

    def test_clear_registry(self) -> None:
        registry = ToolRegistry()
        registry.register(_make_test_tool())
        registry.clear()
        assert len(registry.list_tools()) == 0


class TestToolSchema:
    """Tests for tool schema generation."""

    def test_to_schema_structure(self) -> None:
        tool = _make_test_tool()
        schema = tool.to_schema()
        assert schema["name"] == "test_tool"
        assert schema["description"] == "A test tool for unit tests."
        assert schema["permission"] == ToolPermission.READ_ONLY
        params = schema["parameters"]
        assert params["type"] == "object"
        assert "name" in params["properties"]
        assert "count" in params["properties"]
        assert "name" in params["required"]
        assert "count" not in params["required"]

    def test_to_schema_with_enum(self) -> None:
        tool = ToolDefinition(
            name="enum_tool",
            parameters=[
                ToolParameter(
                    name="direction", type="string",
                    enum=["asc", "desc"],
                ),
            ],
            handler=_dummy_handler,
        )
        schema = tool.to_schema()
        assert schema["parameters"]["properties"]["direction"]["enum"] == ["asc", "desc"]


class TestParameterValidation:
    """Tests for parameter validation logic."""

    def test_valid_params(self) -> None:
        registry = ToolRegistry()
        tool = _make_test_tool()
        registry.register(tool)
        # Should not raise
        registry.validate_params(tool, {"name": "Alice", "count": 5})

    def test_missing_required_param(self) -> None:
        registry = ToolRegistry()
        tool = _make_test_tool()
        registry.register(tool)
        with pytest.raises(ToolValidationError, match="Missing required"):
            registry.validate_params(tool, {"count": 5})

    def test_wrong_type_string_vs_int(self) -> None:
        registry = ToolRegistry()
        tool = _make_test_tool()
        registry.register(tool)
        with pytest.raises(ToolValidationError, match="expected type"):
            registry.validate_params(tool, {"name": 123})

    def test_wrong_type_int_vs_string(self) -> None:
        registry = ToolRegistry()
        tool = _make_test_tool()
        registry.register(tool)
        with pytest.raises(ToolValidationError, match="expected type"):
            registry.validate_params(tool, {"name": "Alice", "count": "five"})

    def test_enum_valid_value(self) -> None:
        registry = ToolRegistry()
        tool = ToolDefinition(
            name="enum_test",
            parameters=[
                ToolParameter(name="order", type="string", enum=["asc", "desc"]),
            ],
            handler=_dummy_handler,
        )
        registry.register(tool)
        # Should not raise
        registry.validate_params(tool, {"order": "asc"})

    def test_enum_invalid_value(self) -> None:
        registry = ToolRegistry()
        tool = ToolDefinition(
            name="enum_test",
            parameters=[
                ToolParameter(name="order", type="string", enum=["asc", "desc"]),
            ],
            handler=_dummy_handler,
        )
        registry.register(tool)
        with pytest.raises(ToolValidationError, match="not in allowed"):
            registry.validate_params(tool, {"order": "random"})

    def test_optional_param_missing_ok(self) -> None:
        registry = ToolRegistry()
        tool = _make_test_tool()
        registry.register(tool)
        # Only required "name" provided, "count" is optional
        registry.validate_params(tool, {"name": "Alice"})


class TestToolExecution:
    """Tests for tool execution dispatch."""

    def test_execute_success(self) -> None:
        registry = ToolRegistry()
        registry.register(_make_test_tool())
        result = registry.execute("test_tool", {"name": "Alice", "count": 3})
        assert result.success is True
        assert result.result == {"name": "Alice", "count": 3}
        assert result.tool_name == "test_tool"
        assert result.error is None

    def test_execute_with_defaults(self) -> None:
        registry = ToolRegistry()
        registry.register(_make_test_tool())
        result = registry.execute("test_tool", {"name": "Bob"})
        assert result.success is True
        assert result.result == {"name": "Bob", "count": 1}

    def test_execute_nonexistent_tool(self) -> None:
        registry = ToolRegistry()
        with pytest.raises(ToolNotFoundError):
            registry.execute("no_tool", {})

    def test_execute_handler_error(self) -> None:
        registry = ToolRegistry()
        tool = ToolDefinition(
            name="error_tool",
            parameters=[
                ToolParameter(name="message", type="string"),
            ],
            handler=_error_handler,
        )
        registry.register(tool)
        result = registry.execute("error_tool", {"message": "boom"})
        assert result.success is False
        assert "Test error: boom" in result.error

    def test_execute_validation_fails(self) -> None:
        registry = ToolRegistry()
        registry.register(_make_test_tool())
        with pytest.raises(ToolValidationError):
            registry.execute("test_tool", {"count": 5})  # missing "name"

    def test_execute_custom_operation_id(self) -> None:
        registry = ToolRegistry()
        registry.register(_make_test_tool())
        result = registry.execute("test_tool", {"name": "Alice"}, operation_id="op-123")
        assert result.operation_id == "op-123"


class TestSingleton:
    """Tests for singleton behavior."""

    def test_same_instance(self) -> None:
        a = ToolRegistry()
        b = ToolRegistry()
        assert a is b

    def test_reset_creates_new_instance(self) -> None:
        a = ToolRegistry()
        a.register(_make_test_tool())
        ToolRegistry.reset()
        b = ToolRegistry()
        assert len(b.list_tools()) == 0
