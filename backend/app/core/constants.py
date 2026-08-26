"""
AI Excel Studio — Application Constants.

Centralized constants used across the application.
Do not scatter magic values throughout the codebase.
"""

# --- Application ---
APP_NAME = "AI Excel Studio"
APP_VERSION = "0.1.0"

# --- File Extensions ---
ALLOWED_EXCEL_EXTENSIONS = {".xlsx", ".xls", ".xlsm", ".xlsb"}
ALLOWED_CSV_EXTENSIONS = {".csv", ".tsv"}
ALLOWED_PDF_EXTENSIONS = {".pdf"}
ALLOWED_IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
ALLOWED_EXPORT_EXTENSIONS = {".xlsx", ".csv", ".tsv", ".json", ".html", ".pdf"}
ALLOWED_UPLOAD_EXTENSIONS = (
    ALLOWED_EXCEL_EXTENSIONS
    | ALLOWED_CSV_EXTENSIONS
    | ALLOWED_PDF_EXTENSIONS
    | ALLOWED_IMAGE_EXTENSIONS
    | ALLOWED_EXPORT_EXTENSIONS
)

# --- MIME Types ---
MIME_TYPE_MAP = {
    ".xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    ".xls": "application/vnd.ms-excel",
    ".xlsm": "application/vnd.ms-excel.sheet.macroEnabled.12",
    ".csv": "text/csv",
    ".tsv": "text/tab-separated-values",
    ".pdf": "application/pdf",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png",
    ".webp": "image/webp",
    ".json": "application/json",
    ".html": "text/html",
}

# --- Job ---
MAX_REPAIR_ATTEMPTS = 3
MAX_TOOL_CALLS_PER_JOB = 50
DEFAULT_JOB_TIMEOUT_SECONDS = 300

JOB_STATUSES = {
    "queued",
    "planning",
    "validating_plan",
    "running",
    "validating_output",
    "repairing",
    "completed",
    "failed",
    "cancelled",
}

# --- AI ---
DEFAULT_AI_PROVIDER = "gemini"
DEFAULT_AI_MODEL = "gemini-2.0-flash"
DEFAULT_AI_TEMPERATURE = 0.1
DEFAULT_AI_MAX_OUTPUT_TOKENS = 8192
DEFAULT_AI_TIMEOUT_SECONDS = 60
DEFAULT_AI_RETRY_COUNT = 3

# --- Database ---
DB_ECHO = False

# --- Excel ---
MAX_PREVIEW_ROWS = 100
MAX_SAMPLE_ROWS_FOR_AI = 20
DEFAULT_COLUMN_WIDTH = 15
HEADER_ROW_INDEX = 1

# --- Tool Permissions ---
class ToolPermission:
    """Permission levels for tool operations."""

    READ_ONLY = "read_only"
    DATA_MODIFY = "data_modify"
    FILE_CREATE = "file_create"
    FILE_EXPORT = "file_export"
    EXTERNAL_API = "external_api"
    DESTRUCTIVE = "destructive"

# --- Source Types ---
class SourceType:
    """File source type constants."""

    UPLOAD = "upload"
    GENERATED = "generated"
    TEMPORARY = "temporary"
    TEMPLATE = "template"
    IMPORTED = "imported"
