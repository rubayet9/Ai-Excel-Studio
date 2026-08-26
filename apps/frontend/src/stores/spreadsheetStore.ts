/**
 * AI Excel Studio — Spreadsheet State Store
 *
 * Zustand store managing interactive spreadsheet workspace state:
 * active workbook, sheets, paginated preview data, active cell, range selection,
 * formula bar sync, and direct cell operations with backend persistence.
 */

import { create } from "zustand";
import type { SheetInfo, SheetPreview, WorkbookInfo } from "@shared-types";
import { apiClient } from "../services/api";

export interface CellCoordinate {
  row: number; // 1-indexed (row 1 is typically header, row 2 is first data row)
  col: number; // 1-indexed (col 1 = A, col 2 = B, ...)
}

export interface CellRange {
  startRow: number;
  startCol: number;
  endRow: number;
  endCol: number;
}

export type SpreadsheetModal =
  | "newWorkbook"
  | "findReplace"
  | "deduplicate"
  | "filter"
  | "cleaning"
  | "export"
  | null;

interface SpreadsheetState {
  // Active Workbook
  activeWorkbookId: number | null;
  activeWorkbook: WorkbookInfo | null;
  sheets: SheetInfo[];
  activeSheet: string | null;

  // Grid Data (Paginated Sheet Preview)
  preview: SheetPreview | null;
  isLoading: boolean;
  isSaving: boolean;
  errorMessage: string | null;

  // Pagination
  currentPage: number;
  pageSize: number;

  // Selection & Editing
  selectedCell: CellCoordinate | null;
  selectedRange: CellRange | null;
  formulaInput: string;
  isEditing: boolean;

  // Modals
  activeModal: SpreadsheetModal;

  // Actions
  setActiveWorkbookId: (id: number | null) => void;
  loadWorkbook: (workbookId: number, preferredSheet?: string) => Promise<void>;
  loadPreview: (sheetName?: string, page?: number) => Promise<void>;
  changeSheet: (sheetName: string) => Promise<void>;
  selectCell: (row: number, col: number) => void;
  selectRange: (startRow: number, startCol: number, endRow: number, endCol: number) => void;
  setFormulaInput: (input: string) => void;
  setIsEditing: (editing: boolean) => void;
  commitCellEdit: (row: number, col: number, value: unknown) => Promise<void>;
  addSheet: (name: string) => Promise<void>;
  renameSheet: (oldName: string, newName: string) => Promise<void>;
  deleteSheet: (name: string) => Promise<void>;
  openModal: (modal: SpreadsheetModal) => void;
  clearError: () => void;
}

export function columnNumberToName(colNum: number): string {
  let temp = colNum;
  let letter = "";
  while (temp > 0) {
    const mod = (temp - 1) % 26;
    letter = String.fromCharCode(65 + mod) + letter;
    temp = Math.floor((temp - mod) / 26);
  }
  return letter || "A";
}

export function coordinateToCellName(row: number, col: number): string {
  return `${columnNumberToName(col)}${row}`;
}

export const useSpreadsheetStore = create<SpreadsheetState>((set, get) => ({
  activeWorkbookId: null,
  activeWorkbook: null,
  sheets: [],
  activeSheet: null,

  preview: null,
  isLoading: false,
  isSaving: false,
  errorMessage: null,

  currentPage: 1,
  pageSize: 100,

  selectedCell: { row: 1, col: 1 },
  selectedRange: null,
  formulaInput: "",
  isEditing: false,

  activeModal: null,

  setActiveWorkbookId: (id) => set({ activeWorkbookId: id }),

  loadWorkbook: async (workbookId: number, preferredSheet?: string) => {
    set({ isLoading: true, errorMessage: null, activeWorkbookId: workbookId });
    try {
      const [wb, sheetList] = await Promise.all([
        apiClient.getWorkbook(workbookId),
        apiClient.listSheets(workbookId),
      ]);

      const selectedSheet =
        preferredSheet && sheetList.some((s) => s.name === preferredSheet)
          ? preferredSheet
          : sheetList[0]?.name ?? null;

      set({
        activeWorkbook: wb,
        sheets: sheetList,
        activeSheet: selectedSheet,
        currentPage: 1,
      });

      if (selectedSheet) {
        const preview = await apiClient.getWorkbookPreview(
          workbookId,
          selectedSheet,
          1,
          get().pageSize
        );
        const firstVal = preview.headers[0] ?? "";
        set({
          preview,
          isLoading: false,
          selectedCell: { row: 1, col: 1 },
          formulaInput: String(firstVal ?? ""),
        });
      } else {
        set({ preview: null, isLoading: false });
      }
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : "Failed to load workbook";
      set({ isLoading: false, errorMessage: msg });
    }
  },

  loadPreview: async (sheetName?: string, page?: number) => {
    const { activeWorkbookId, activeSheet, currentPage, pageSize } = get();
    if (!activeWorkbookId) return;

    const targetSheet = sheetName || activeSheet || undefined;
    const targetPage = page !== undefined ? page : currentPage;

    set({ isLoading: true, errorMessage: null });
    try {
      const preview = await apiClient.getWorkbookPreview(
        activeWorkbookId,
        targetSheet,
        targetPage,
        pageSize
      );
      set({
        preview,
        activeSheet: preview.sheet_name,
        currentPage: targetPage,
        isLoading: false,
      });
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : "Failed to load sheet data";
      set({ isLoading: false, errorMessage: msg });
    }
  },

  changeSheet: async (sheetName: string) => {
    const { activeWorkbookId, pageSize } = get();
    if (!activeWorkbookId) return;

    set({ isLoading: true, activeSheet: sheetName, currentPage: 1 });
    try {
      const preview = await apiClient.getWorkbookPreview(
        activeWorkbookId,
        sheetName,
        1,
        pageSize
      );
      const firstVal = preview.headers[0] ?? "";
      set({
        preview,
        selectedCell: { row: 1, col: 1 },
        selectedRange: null,
        formulaInput: String(firstVal ?? ""),
        isLoading: false,
      });
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : "Failed to change sheet";
      set({ isLoading: false, errorMessage: msg });
    }
  },

  selectCell: (row: number, col: number) => {
    const { preview } = get();
    let cellVal = "";

    if (preview) {
      if (row === 1) {
        // Header row
        cellVal = preview.headers[col - 1] !== undefined ? String(preview.headers[col - 1] ?? "") : "";
      } else {
        // Data row (row 2 corresponds to preview.rows[0])
        const dataRowIdx = row - 2;
        const rowData = preview.rows[dataRowIdx];
        if (rowData && rowData[col - 1] !== undefined) {
          cellVal = String(rowData[col - 1] ?? "");
        }
      }
    }

    set({
      selectedCell: { row, col },
      selectedRange: null,
      formulaInput: cellVal,
      isEditing: false,
    });
  },

  selectRange: (startRow, startCol, endRow, endCol) => {
    set({
      selectedRange: {
        startRow: Math.min(startRow, endRow),
        startCol: Math.min(startCol, endCol),
        endRow: Math.max(startRow, endRow),
        endCol: Math.max(startCol, endCol),
      },
    });
  },

  setFormulaInput: (input: string) => set({ formulaInput: input }),

  setIsEditing: (editing: boolean) => set({ isEditing: editing }),

  commitCellEdit: async (row: number, col: number, value: unknown) => {
    const { activeWorkbookId, activeSheet, preview } = get();
    if (!activeWorkbookId || !activeSheet || !preview) return;

    // Optimistic local update
    const updatedPreview = { ...preview };
    if (row === 1) {
      const headers = [...updatedPreview.headers];
      while (headers.length < col) headers.push("");
      headers[col - 1] = value as string | number | boolean | null;
      updatedPreview.headers = headers;
    } else {
      const dataRowIdx = row - 2;
      const rows = [...updatedPreview.rows];
      while (rows.length <= dataRowIdx) rows.push([]);
      const rowData = [...(rows[dataRowIdx] || [])];
      while (rowData.length < col) rowData.push("");
      rowData[col - 1] = value as string | number | boolean | null;
      rows[dataRowIdx] = rowData;
      updatedPreview.rows = rows;
    }

    set({ preview: updatedPreview, isSaving: true, formulaInput: String(value ?? "") });

    try {
      await apiClient.writeCell(activeWorkbookId, {
        sheet: activeSheet,
        row,
        col,
        value,
      });
      set({ isSaving: false });
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : "Failed to save cell edit";
      set({ isSaving: false, errorMessage: msg });
    }
  },

  addSheet: async (name: string) => {
    const { activeWorkbookId } = get();
    if (!activeWorkbookId) return;

    set({ isLoading: true });
    try {
      const updatedSheets = await apiClient.addSheet(activeWorkbookId, { name });
      set({ sheets: updatedSheets });
      await get().changeSheet(name);
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : "Failed to add sheet";
      set({ isLoading: false, errorMessage: msg });
    }
  },

  renameSheet: async (oldName: string, newName: string) => {
    const { activeWorkbookId, activeSheet } = get();
    if (!activeWorkbookId) return;

    set({ isLoading: true });
    try {
      const updatedSheets = await apiClient.renameSheet(activeWorkbookId, oldName, {
        new_name: newName,
      });
      set({
        sheets: updatedSheets,
        activeSheet: activeSheet === oldName ? newName : activeSheet,
      });
      await get().loadPreview(activeSheet === oldName ? newName : activeSheet || undefined);
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : "Failed to rename sheet";
      set({ isLoading: false, errorMessage: msg });
    }
  },

  deleteSheet: async (name: string) => {
    const { activeWorkbookId, activeSheet } = get();
    if (!activeWorkbookId) return;

    set({ isLoading: true });
    try {
      const updatedSheets = await apiClient.deleteSheet(activeWorkbookId, name);
      set({ sheets: updatedSheets });
      if (activeSheet === name) {
        const nextSheet = updatedSheets[0]?.name;
        if (nextSheet) {
          await get().changeSheet(nextSheet);
        } else {
          set({ activeSheet: null, preview: null, isLoading: false });
        }
      } else {
        set({ isLoading: false });
      }
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : "Failed to delete sheet";
      set({ isLoading: false, errorMessage: msg });
    }
  },

  openModal: (modal) => set({ activeModal: modal }),

  clearError: () => set({ errorMessage: null }),
}));
