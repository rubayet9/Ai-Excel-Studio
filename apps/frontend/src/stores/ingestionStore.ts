/**
 * AI Excel Studio — Ingestion State Store
 *
 * Zustand store for PDF/Image document upload, tabular preview extraction,
 * column header mapping, and Excel workbook conversion.
 */

import { create } from "zustand";
import type { DocumentExtractionResult, WorkbookInfo } from "@shared-types";
import { apiClient } from "../services/api";

interface IngestionState {
  selectedFile: File | null;
  previewResult: DocumentExtractionResult | null;
  activeTableIndex: number;
  isExtracting: boolean;
  isConverting: boolean;
  convertedWorkbook: WorkbookInfo | null;
  errorMessage: string | null;

  // Actions
  setFile: (file: File | null) => void;
  extractPreview: (file: File) => Promise<void>;
  updateHeader: (tableIndex: number, colIndex: number, newHeader: string) => void;
  setActiveTable: (index: number) => void;
  convertDocument: (projectId: number, workbookName?: string) => Promise<WorkbookInfo | null>;
  reset: () => void;
}

export const useIngestionStore = create<IngestionState>((set, get) => ({
  selectedFile: null,
  previewResult: null,
  activeTableIndex: 0,
  isExtracting: false,
  isConverting: false,
  convertedWorkbook: null,
  errorMessage: null,

  setFile: (file: File | null) => {
    set({ selectedFile: file, previewResult: null, convertedWorkbook: null, errorMessage: null });
    if (file) {
      get().extractPreview(file);
    }
  },

  extractPreview: async (file: File) => {
    set({ isExtracting: true, errorMessage: null, previewResult: null });
    try {
      const formData = new FormData();
      formData.append("file", file);

      const result = await apiClient.extractDocumentPreview(formData);
      set({
        previewResult: result,
        activeTableIndex: 0,
        isExtracting: false,
      });
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : "Failed to extract preview from document.";
      set({ isExtracting: false, errorMessage: msg });
    }
  },

  updateHeader: (tableIndex: number, colIndex: number, newHeader: string) => {
    const { previewResult } = get();
    if (!previewResult || !previewResult.tables[tableIndex]) return;

    const updatedTables = [...previewResult.tables];
    const targetTable = { ...updatedTables[tableIndex] };
    const updatedHeaders = [...targetTable.headers];
    updatedHeaders[colIndex] = newHeader;
    targetTable.headers = updatedHeaders;
    updatedTables[tableIndex] = targetTable;

    set({
      previewResult: {
        ...previewResult,
        tables: updatedTables,
      },
    });
  },

  setActiveTable: (index: number) => set({ activeTableIndex: index }),

  convertDocument: async (projectId: number, workbookName?: string) => {
    const { selectedFile } = get();
    if (!selectedFile) return null;

    set({ isConverting: true, errorMessage: null });
    try {
      const formData = new FormData();
      formData.append("project_id", projectId.toString());
      formData.append("file", selectedFile);
      if (workbookName) {
        formData.append("workbook_name", workbookName);
      }

      const wb = await apiClient.uploadAndConvertDocument(formData);
      set({ convertedWorkbook: wb, isConverting: false });
      return wb;
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : "Failed to convert document to Excel.";
      set({ isConverting: false, errorMessage: msg });
      return null;
    }
  },

  reset: () =>
    set({
      selectedFile: null,
      previewResult: null,
      activeTableIndex: 0,
      isExtracting: false,
      isConverting: false,
      convertedWorkbook: null,
      errorMessage: null,
    }),
}));
