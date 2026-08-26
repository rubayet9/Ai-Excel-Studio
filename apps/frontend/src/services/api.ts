/**
 * AI Excel Studio — API Client Service
 *
 * Centralized API communication layer. All backend calls go through here.
 */

import type {
  AIConversation,
  AIMessage,
  CellWriteRequest,
  CleaningApplyRequest,
  CleaningPreviewRequest,
  CleaningPreviewResult,
  DeduplicateRequest,
  DocumentExtractionResult,
  ExecutionPlan,
  FileInfo,
  FindReplaceRequest,
  FormatRangeRequest,
  HeaderStyleRequest,
  HealthResponse,
  Job,
  OutlierDetectRequest,
  OutlierDetectionResult,
  ExportRequest,
  ExportResult,
  PlacesConfigResult,
  PlacesExportRequest,
  PlacesSearchRequest,
  PlacesSearchResult,
  Project,
  SheetInfo,
  SheetPreview,
  SortRangeRequest,
  TemplateInfo,
  TemplateInstantiateRequest,
  TemplateInstantiateResult,
  WorkbookInfo,
} from "@shared-types";

const API_BASE = "/api/v1";

class ApiClientError extends Error {
  constructor(
    public status: number,
    public code: string,
    message: string,
    public details: Record<string, unknown> = {}
  ) {
    super(message);
    this.name = "ApiClientError";
  }
}

async function request<T>(
  endpoint: string,
  options?: RequestInit
): Promise<T> {
  const url = `${API_BASE}${endpoint}`;
  const isFormData = options?.body instanceof FormData;
  const headers: Record<string, string> = {
    ...(!isFormData ? { "Content-Type": "application/json" } : {}),
    ...(options?.headers as Record<string, string>),
  };

  const response = await fetch(url, {
    ...options,
    headers,
  });

  if (!response.ok) {
    let errorData: Record<string, unknown> = {};
    try {
      errorData = await response.json();
    } catch {
      // Response may not be JSON
    }

    const error = (errorData as { error?: { code?: string; message?: string; details?: Record<string, unknown> } }).error;
    throw new ApiClientError(
      response.status,
      error?.code ?? "UNKNOWN_ERROR",
      error?.message ?? `Request failed with status ${response.status}`,
      error?.details ?? {}
    );
  }

  // If 204 No Content
  if (response.status === 204) {
    return {} as T;
  }

  return response.json() as Promise<T>;
}

/**
 * API client with typed methods for all backend endpoints.
 */
export const apiClient = {
  // --- Health ---
  getHealth: (): Promise<HealthResponse> => request("/health"),

  // --- Projects ---
  getProjects: (): Promise<Project[]> => request("/projects"),
  getProject: (id: number): Promise<Project> => request(`/projects/${id}`),
  createProject: (data: { name: string; description?: string }): Promise<Project> =>
    request("/projects", {
      method: "POST",
      body: JSON.stringify(data),
    }),

  // --- Files ---
  getProjectFiles: (projectId: number): Promise<FileInfo[]> =>
    request(`/files/project/${projectId}`),
  uploadFile: async (projectId: number, file: File): Promise<FileInfo> => {
    const formData = new FormData();
    formData.append("project_id", projectId.toString());
    formData.append("file", file);

    const response = await fetch(`${API_BASE}/files/upload`, {
      method: "POST",
      body: formData,
    });

    if (!response.ok) {
      let errorData: Record<string, unknown> = {};
      try {
        errorData = await response.json();
      } catch {
        // Non-JSON
      }
      const error = (errorData as { error?: { code?: string; message?: string; details?: Record<string, unknown> } }).error;
      throw new ApiClientError(
        response.status,
        error?.code ?? "UPLOAD_ERROR",
        error?.message ?? "File upload failed",
        error?.details ?? {}
      );
    }
    return response.json() as Promise<FileInfo>;
  },

  // --- Workbooks ---
  createWorkbook: (data: {
    project_id: number;
    name: string;
    sheet_names?: string[];
  }): Promise<WorkbookInfo> =>
    request("/workbooks", {
      method: "POST",
      body: JSON.stringify(data),
    }),

  getWorkbook: (id: number): Promise<WorkbookInfo> =>
    request(`/workbooks/${id}`),

  getWorkbookInfo: (id: number): Promise<{
    file_name: string;
    format: string;
    sheets: SheetInfo[];
    named_ranges: string[];
  }> => request(`/workbooks/${id}/info`),

  getWorkbookPreview: (
    id: number,
    sheet?: string,
    page: number = 1,
    pageSize: number = 100
  ): Promise<SheetPreview> => {
    const params = new URLSearchParams({
      page: page.toString(),
      page_size: pageSize.toString(),
    });
    if (sheet) params.append("sheet", sheet);
    return request(`/workbooks/${id}/preview?${params.toString()}`);
  },

  listProjectWorkbooks: (projectId: number): Promise<WorkbookInfo[]> =>
    request(`/workbooks/project/${projectId}`),

  // --- Sheet Operations ---
  listSheets: (workbookId: number): Promise<SheetInfo[]> =>
    request(`/workbooks/${workbookId}/sheets`),

  addSheet: (
    workbookId: number,
    data: { name: string; position?: number }
  ): Promise<SheetInfo[]> =>
    request(`/workbooks/${workbookId}/sheets`, {
      method: "POST",
      body: JSON.stringify(data),
    }),

  renameSheet: (
    workbookId: number,
    sheetName: string,
    data: { new_name: string }
  ): Promise<SheetInfo[]> =>
    request(`/workbooks/${workbookId}/sheets/${encodeURIComponent(sheetName)}`, {
      method: "PATCH",
      body: JSON.stringify(data),
    }),

  deleteSheet: (
    workbookId: number,
    sheetName: string
  ): Promise<SheetInfo[]> =>
    request(`/workbooks/${workbookId}/sheets/${encodeURIComponent(sheetName)}`, {
      method: "DELETE",
    }),

  // --- Direct Cell & Range Operations ---
  writeCell: (
    workbookId: number,
    data: CellWriteRequest
  ): Promise<{ success: boolean; row: number; col: number; value: unknown }> =>
    request(`/workbooks/${workbookId}/cells/write`, {
      method: "POST",
      body: JSON.stringify(data),
    }),

  sortRange: (
    workbookId: number,
    data: SortRangeRequest
  ): Promise<{ success: boolean; order: string }> =>
    request(`/workbooks/${workbookId}/operations/sort`, {
      method: "POST",
      body: JSON.stringify(data),
    }),

  deduplicate: (
    workbookId: number,
    data: DeduplicateRequest
  ): Promise<{ success: boolean; rows_removed: number }> =>
    request(`/workbooks/${workbookId}/operations/deduplicate`, {
      method: "POST",
      body: JSON.stringify(data),
    }),

  findReplace: (
    workbookId: number,
    data: FindReplaceRequest
  ): Promise<{ success: boolean; replacements: number }> =>
    request(`/workbooks/${workbookId}/operations/find-replace`, {
      method: "POST",
      body: JSON.stringify(data),
    }),

  formatRange: (
    workbookId: number,
    data: FormatRangeRequest
  ): Promise<{ success: boolean }> =>
    request(`/workbooks/${workbookId}/operations/format`, {
      method: "POST",
      body: JSON.stringify(data),
    }),

  applyHeaderStyle: (
    workbookId: number,
    data: HeaderStyleRequest
  ): Promise<{ success: boolean; style_name: string }> =>
    request(`/workbooks/${workbookId}/operations/header-style`, {
      method: "POST",
      body: JSON.stringify(data),
    }),

  autofitColumns: (
    workbookId: number,
    sheet: string
  ): Promise<{ success: boolean }> =>
    request(`/workbooks/${workbookId}/operations/autofit?sheet=${encodeURIComponent(sheet)}`, {
      method: "POST",
    }),

  // --- AI Planning & Chat ---
  generateAIPlan: (data: {
    project_id: number;
    prompt: string;
    context?: Record<string, unknown>;
  }): Promise<ExecutionPlan> =>
    request("/ai/plan", {
      method: "POST",
      body: JSON.stringify(data),
    }),

  sendAIChat: (data: {
    project_id: number;
    conversation_id?: number;
    message: string;
    context?: Record<string, unknown>;
  }): Promise<AIMessage> =>
    request("/ai/chat", {
      method: "POST",
      body: JSON.stringify(data),
    }),

  getAIConversation: (projectId: number): Promise<AIConversation> =>
    request(`/ai/conversations/${projectId}`),

  // --- Jobs ---
  submitJob: (data: {
    project_id: number;
    user_prompt: string;
    context?: Record<string, unknown>;
    auto_run?: boolean;
  }): Promise<Job> =>
    request("/jobs", {
      method: "POST",
      body: JSON.stringify(data),
    }),

  getJob: (jobId: number): Promise<Job> => request(`/jobs/${jobId}`),

  confirmJob: (jobId: number): Promise<Job> =>
    request(`/jobs/${jobId}/confirm`, {
      method: "POST",
    }),

  cancelJob: (jobId: number): Promise<Job> =>
    request(`/jobs/${jobId}/cancel`, {
      method: "POST",
    }),

  listProjectJobs: (
    projectId: number,
    status?: string,
    limit: number = 20
  ): Promise<Job[]> => {
    const params = new URLSearchParams({ limit: limit.toString() });
    if (status) params.append("status", status);
    return request(`/jobs/project/${projectId}?${params.toString()}`);
  },

  // --- Document Ingestion ---
  extractDocumentPreview: (
    formData: FormData
  ): Promise<DocumentExtractionResult> =>
    request("/ingestion/extract", {
      method: "POST",
      body: formData,
    }),

  convertDocument: (data: {
    project_id: number;
    file_id: number;
    workbook_name?: string;
  }): Promise<WorkbookInfo> =>
    request("/ingestion/convert", {
      method: "POST",
      body: JSON.stringify(data),
    }),

  uploadAndConvertDocument: (formData: FormData): Promise<WorkbookInfo> =>
    request("/ingestion/upload-and-convert", {
      method: "POST",
      body: formData,
    }),

  // --- Data Cleaning & Transformation ---
  applyCleaning: (data: CleaningApplyRequest): Promise<{
    success: boolean;
    operation: string;
    version_number: number;
    initial_rows: number;
    final_rows: number;
    preview: SheetPreview;
  }> =>
    request("/cleaning/apply", {
      method: "POST",
      body: JSON.stringify(data),
    }),

  previewCleaning: (data: CleaningPreviewRequest): Promise<CleaningPreviewResult> =>
    request("/cleaning/preview", {
      method: "POST",
      body: JSON.stringify(data),
    }),

  detectOutliers: (data: OutlierDetectRequest): Promise<OutlierDetectionResult> =>
    request("/cleaning/outliers", {
      method: "POST",
      body: JSON.stringify(data),
    }),

  // --- Google Places ---
  getPlacesConfig: (): Promise<PlacesConfigResult> =>
    request("/places/config"),

  searchPlaces: (data: PlacesSearchRequest): Promise<PlacesSearchResult> =>
    request("/places/search", {
      method: "POST",
      body: JSON.stringify(data),
    }),

  exportPlacesToWorkbook: (data: PlacesExportRequest): Promise<{
    success: boolean;
    workbook_id: number;
    workbook_name: string;
    sheet_name: string;
    version_number: number;
    exported_count: number;
    preview: SheetPreview;
    attribution: {
      required_attribution: string;
      powered_by: string;
    };
  }> =>
    request("/places/export-to-workbook", {
      method: "POST",
      body: JSON.stringify(data),
    }),

  // --- Templates ---
  listTemplates: (): Promise<{
    success: boolean;
    total_templates: number;
    templates: TemplateInfo[];
  }> =>
    request("/templates"),

  getTemplateDetail: (templateId: string): Promise<{
    success: boolean;
    template: TemplateInfo;
  }> =>
    request(`/templates/${templateId}`),

  instantiateTemplate: (
    templateId: string,
    data: TemplateInstantiateRequest
  ): Promise<TemplateInstantiateResult> =>
    request(`/templates/${templateId}/instantiate`, {
      method: "POST",
      body: JSON.stringify(data),
    }),

  // --- Export & Download ---
  exportWorkbook: (
    workbookId: number,
    data: ExportRequest
  ): Promise<ExportResult> =>
    request(`/workbooks/${workbookId}/export`, {
      method: "POST",
      body: JSON.stringify(data),
    }),

  getExportDownloadUrl: (exportId: number): string =>
    `/api/v1/exports/${exportId}/download`,

  getWorkbookDownloadUrl: (workbookId: number): string =>
    `/api/v1/workbooks/${workbookId}/download`,
};

export { ApiClientError };
