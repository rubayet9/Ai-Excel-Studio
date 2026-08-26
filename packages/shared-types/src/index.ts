/**
 * AI Excel Studio — Shared TypeScript Types
 *
 * Types shared between frontend, desktop, and any TypeScript packages.
 */

// ============================================================
// Health
// ============================================================

export interface HealthResponse {
  status: string;
  app_name: string;
  version: string;
  timestamp: string;
  services: Record<string, string>;
}

// ============================================================
// API Error
// ============================================================

export interface ApiError {
  error: {
    code: string;
    message: string;
    details: Record<string, unknown>;
    request_id?: string;
  };
}

// ============================================================
// Project
// ============================================================

export interface Project {
  id: number;
  uuid: string;
  name: string;
  description: string;
  created_at: string;
  updated_at: string;
}

// ============================================================
// File
// ============================================================

export type FileSourceType =
  | "upload"
  | "generated"
  | "temporary"
  | "template"
  | "imported";

export interface FileInfo {
  id: number;
  uuid: string;
  project_id: number;
  original_name: string;
  stored_name: string;
  mime_type: string;
  size_bytes: number;
  sha256: string;
  source_type: FileSourceType;
  path: string;
  created_at: string;
}

// ============================================================
// Workbook
// ============================================================

export interface WorkbookVersion {
  id: number;
  uuid: string;
  workbook_id: number;
  version_number: number;
  parent_version_id: number | null;
  operation_id: string | null;
  file_id: number;
  change_summary: string | null;
  created_at: string;
}

export interface WorkbookInfo {
  id: number;
  uuid: string;
  project_id: number;
  file_id: number;
  name: string;
  format: string;
  sheet_count: number;
  metadata?: Record<string, unknown>;
  created_at: string;
  updated_at: string;
  versions?: WorkbookVersion[];
}

export interface SheetInfo {
  name: string;
  row_count: number;
  col_count: number;
}

export interface SheetPreview {
  sheet_name: string;
  headers: (string | number | boolean | null)[];
  rows: (string | number | boolean | null)[][];
  total_rows: number;
  total_cols: number;
  page: number;
  page_size: number;
}

export interface CellWriteRequest {
  sheet: string;
  row: number;
  col: number;
  value: unknown;
  number_format?: string;
}

export interface SortRangeRequest {
  sheet: string;
  start_row: number;
  end_row: number;
  start_col: number;
  end_col: number;
  sort_col: number;
  order: "asc" | "desc";
}

export interface DeduplicateRequest {
  sheet: string;
  columns?: number[];
  keep?: "first" | "last";
}

export interface FindReplaceRequest {
  sheet: string;
  find_val: string;
  replace_val: string;
  match_case?: boolean;
}

export interface FormatRangeRequest {
  sheet: string;
  start_row: number;
  start_col: number;
  end_row: number;
  end_col: number;
  format_dict: {
    number_format?: string;
    font_bold?: boolean;
    font_size?: number;
    font_color?: string;
    fill_color?: string;
    alignment?: "left" | "center" | "right";
    border?: boolean;
  };
}

export interface HeaderStyleRequest {
  sheet: string;
  style_name: "default" | "bold_border" | "blue_fill" | "dark_fill" | "green_accent";
}

// ============================================================
// Job
// ============================================================

export type JobStatus =
  | "queued"
  | "planning"
  | "awaiting_confirmation"
  | "validating_plan"
  | "running"
  | "validating_output"
  | "repairing"
  | "completed"
  | "failed"
  | "cancelled";

export interface JobStep {
  id: number;
  uuid: string;
  job_id: number;
  sequence: number;
  tool_name: string;
  description?: string | null;
  status: string;
  input_json?: Record<string, unknown> | null;
  output_json?: Record<string, unknown> | null;
  error_json?: Record<string, unknown> | null;
  started_at?: string | null;
  finished_at?: string | null;
  created_at: string;
}

export interface Job {
  id: number;
  uuid: string;
  project_id: number;
  job_type: string;
  status: JobStatus;
  progress: number;
  user_prompt: string | null;
  plan_json?: ExecutionPlan | null;
  result_json?: Record<string, unknown> | null;
  error_json?: Record<string, unknown> | null;
  started_at?: string | null;
  finished_at?: string | null;
  created_at: string;
  steps: JobStep[];
}

// ============================================================
// AI / Execution Plan / Conversations
// ============================================================

export interface ExecutionPlan {
  intent: string;
  summary: string;
  requires_confirmation: boolean;
  steps: ExecutionStep[];
}

export interface ExecutionStep {
  id: string;
  tool: string;
  description?: string;
  arguments: Record<string, unknown>;
}

export interface AIMessage {
  id: number;
  uuid: string;
  conversation_id: number;
  role: string;
  content: string;
  structured_json?: Record<string, unknown> | null;
  created_at: string;
}

export interface AIConversation {
  id: number;
  uuid: string;
  project_id: number;
  provider: string;
  model: string;
  title: string;
  created_at: string;
  updated_at: string;
  messages: AIMessage[];
}

export interface ToolResult {
  success: boolean;
  tool: string;
  summary: string;
  data: Record<string, unknown>;
  warnings: string[];
  metrics: Record<string, unknown>;
  error_code?: string;
  message?: string;
  recoverable?: boolean;
}

// ============================================================
// Document Ingestion
// ============================================================

export interface ExtractedTable {
  page_number?: number;
  table_index?: number;
  table_name?: string;
  headers: string[];
  rows: (string | number | boolean | null)[][];
  row_count: number;
  col_count: number;
  confidence?: number;
}

export interface DocumentExtractionResult {
  file_type: "pdf" | "image";
  tables: ExtractedTable[];
  total_tables: number;
}

// ============================================================
// Data Cleaning & Transformation
// ============================================================

export type CleaningOperationType =
  | "clean_whitespace"
  | "change_case"
  | "deduplicate_exact"
  | "deduplicate_fuzzy"
  | "standardize_dates"
  | "standardize_phone_numbers"
  | "split_column"
  | "merge_columns"
  | "impute_missing"
  | "filter_rows";

export interface CleaningApplyRequest {
  workbook_id: number;
  sheet_name?: string;
  operation: CleaningOperationType;
  params: Record<string, unknown>;
  change_summary?: string;
}

export interface CleaningPreviewRequest {
  headers: string[];
  rows: (string | number | boolean | null)[][];
  operation: CleaningOperationType;
  params: Record<string, unknown>;
}

export interface CleaningPreviewResult {
  success: boolean;
  operation: string;
  headers: string[];
  rows: (string | number | boolean | null)[][];
  total_rows: number;
}

export interface OutlierDetectRequest {
  workbook_id: number;
  sheet_name?: string;
  columns: string[];
  method?: "iqr" | "zscore";
  threshold?: number;
}

export interface OutlierColumnResult {
  outlier_count: number;
  row_indices: number[];
  bounds: Record<string, number>;
  values: (number | string)[];
}

export interface OutlierDetectionResult {
  success: boolean;
  workbook_id: number;
  sheet_name?: string;
  method: string;
  threshold: number;
  outliers: Record<string, OutlierColumnResult>;
}

// ============================================================
// Google Places
// ============================================================

export interface PlaceItem {
  place_id?: string;
  name: string;
  category?: string;
  rating?: number | null;
  review_count?: number;
  phone?: string;
  address?: string;
  website?: string;
  maps_url?: string;
  business_status?: string;
  latitude?: number | null;
  longitude?: number | null;
}

export interface PlacesSearchRequest {
  query: string;
  max_results?: number;
  included_type?: string;
  latitude?: number;
  longitude?: number;
  radius_meters?: number;
}

export interface PlacesSearchResult {
  success: boolean;
  query: string;
  total_results: number;
  places: PlaceItem[];
  attribution: {
    required_attribution: string;
    powered_by: string;
  };
}

export interface PlacesExportRequest {
  project_id: number;
  workbook_id?: number;
  workbook_name?: string;
  sheet_name?: string;
  places: PlaceItem[];
}

export interface PlacesConfigResult {
  is_configured: boolean;
  attribution: {
    required_attribution: string;
    powered_by: string;
  };
}

// ============================================================
// Templates
// ============================================================

export interface TemplateInfo {
  id: string;
  name: string;
  category: string;
  description: string;
  icon: string;
  sheet_name: string;
  key_formulas: string[];
  features: string[];
}

export interface TemplateInstantiateRequest {
  project_id: number;
  workbook_name?: string;
  sheet_name?: string;
}

export interface TemplateInstantiateResult {
  success: boolean;
  workbook_id: number;
  workbook_name: string;
  sheet_name: string;
  template_id: string;
  version_number: number;
  preview: SheetPreview;
}

// ============================================================
// Exports
// ============================================================

export type ExportFormat = "xlsx" | "csv" | "tsv" | "json" | "pdf" | "html";

export interface ExportRequest {
  format: ExportFormat;
  sheet_name?: string;
  title?: string;
  job_id?: number;
}

export interface ExportResult {
  success: boolean;
  export_id: number;
  file_id: number;
  filename: string;
  format: ExportFormat;
  size_bytes: number;
  sha256: string;
  download_url: string;
}

// ============================================================
// WebSocket Events
// ============================================================

export type WSEventType =
  | "job.created"
  | "job.planning"
  | "job.step.started"
  | "job.step.completed"
  | "job.step.failed"
  | "job.validation.started"
  | "job.validation.failed"
  | "job.repair.started"
  | "job.completed"
  | "job.failed";

export interface WSEvent {
  type: WSEventType;
  job_id: string;
  step_id?: string;
  data: Record<string, unknown>;
  timestamp: string;
}

// ============================================================
// Navigation
// ============================================================

export type NavigationPage =
  | "dashboard"
  | "ai-workspace"
  | "spreadsheet"
  | "import"
  | "places"
  | "templates"
  | "history"
  | "settings";
