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

export interface WorkbookInfo {
  id: number;
  uuid: string;
  project_id: number;
  file_id: number;
  name: string;
  format: string;
  sheet_count: number;
  metadata: Record<string, unknown>;
  created_at: string;
  updated_at: string;
}

export interface SheetInfo {
  name: string;
  index: number;
  row_count: number;
  col_count: number;
  has_merged_cells: boolean;
  has_filters: boolean;
}

// ============================================================
// Job
// ============================================================

export type JobStatus =
  | "queued"
  | "planning"
  | "validating_plan"
  | "running"
  | "validating_output"
  | "repairing"
  | "completed"
  | "failed"
  | "cancelled";

export interface Job {
  id: number;
  uuid: string;
  project_id: number;
  job_type: string;
  status: JobStatus;
  progress: number;
  user_prompt: string;
  plan: ExecutionPlan | null;
  result: Record<string, unknown> | null;
  error: Record<string, unknown> | null;
  started_at: string | null;
  finished_at: string | null;
  created_at: string;
}

export interface JobStep {
  id: number;
  uuid: string;
  job_id: number;
  sequence: number;
  tool_name: string;
  description: string;
  status: JobStatus;
  input: Record<string, unknown>;
  output: Record<string, unknown> | null;
  error: Record<string, unknown> | null;
  started_at: string | null;
  finished_at: string | null;
}

// ============================================================
// AI / Execution Plan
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
