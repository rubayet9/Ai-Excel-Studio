"""
AI Excel Studio — Excel Domain Enums & Value Objects.

Centralized enum definitions for cell data types, sort orders, filter operators,
formatting types, and other Excel domain concepts used across the application.
"""

from enum import StrEnum


class CellDataType(StrEnum):
    """Possible data types for a spreadsheet cell."""

    STRING = "string"
    NUMBER = "number"
    DATE = "date"
    BOOLEAN = "boolean"
    FORMULA = "formula"
    EMPTY = "empty"
    ERROR = "error"


class SortOrder(StrEnum):
    """Sort direction for column ordering."""

    ASC = "asc"
    DESC = "desc"


class FilterOperator(StrEnum):
    """Operators for row filtering conditions."""

    EQUALS = "equals"
    NOT_EQUALS = "not_equals"
    CONTAINS = "contains"
    NOT_CONTAINS = "not_contains"
    STARTS_WITH = "starts_with"
    ENDS_WITH = "ends_with"
    GREATER_THAN = "gt"
    LESS_THAN = "lt"
    GREATER_EQUAL = "gte"
    LESS_EQUAL = "lte"
    BETWEEN = "between"
    IN_LIST = "in_list"
    IS_EMPTY = "is_empty"
    IS_NOT_EMPTY = "is_not_empty"


class FormatType(StrEnum):
    """Number format categories for cell formatting."""

    GENERAL = "general"
    NUMBER = "number"
    CURRENCY = "currency"
    PERCENTAGE = "percentage"
    DATE = "date"
    TIME = "time"
    TEXT = "text"
    CUSTOM = "custom"


class ChartType(StrEnum):
    """Chart types (enum defined now, rendering deferred to later phase)."""

    BAR = "bar"
    COLUMN = "column"
    LINE = "line"
    PIE = "pie"
    SCATTER = "scatter"
    AREA = "area"


class DuplicateKeep(StrEnum):
    """Which duplicate row to keep during deduplication."""

    FIRST = "first"
    LAST = "last"


class HeaderStyle(StrEnum):
    """Predefined header style presets."""

    DEFAULT = "default"
    BOLD_BORDER = "bold_border"
    BLUE_FILL = "blue_fill"
    DARK_FILL = "dark_fill"
    GREEN_ACCENT = "green_accent"
