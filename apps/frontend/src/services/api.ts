/**
 * AI Excel Studio — API Client Service
 *
 * Centralized API communication layer. All backend calls go through here.
 */

import type { HealthResponse } from "@shared-types";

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
  const response = await fetch(url, {
    headers: {
      "Content-Type": "application/json",
      ...options?.headers,
    },
    ...options,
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

  return response.json() as Promise<T>;
}

/**
 * API client with typed methods for all backend endpoints.
 */
export const apiClient = {
  // --- Health ---
  getHealth: (): Promise<HealthResponse> => request("/health"),

  // --- Projects ---
  // (Phase 2)

  // --- Files ---
  // (Phase 3)

  // --- Workbooks ---
  // (Phase 4)

  // --- AI ---
  // (Phase 6)

  // --- Jobs ---
  // (Phase 6)

  // --- Imports ---
  // (Phase 7)

  // --- Exports ---
  // (Phase 8)

  // --- Places ---
  // (Phase 9)
};

export { ApiClientError };
