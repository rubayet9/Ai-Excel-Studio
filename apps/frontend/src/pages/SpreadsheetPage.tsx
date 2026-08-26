import { useEffect, useState } from "react";
import { useParams, useNavigate } from "react-router-dom";
import {
  FileSpreadsheet,
  Plus,
  Sparkles,
  ChevronDown,
  Loader2,
  AlertCircle,
} from "lucide-react";
import { apiClient } from "../services/api";
import { useSpreadsheetStore } from "../stores/spreadsheetStore";
import { SpreadsheetToolbar } from "../components/spreadsheet/SpreadsheetToolbar";
import { FormulaBar } from "../components/spreadsheet/FormulaBar";
import { SpreadsheetGrid } from "../components/spreadsheet/SpreadsheetGrid";
import { SheetTabs } from "../components/spreadsheet/SheetTabs";
import { NewWorkbookModal } from "../components/spreadsheet/modals/NewWorkbookModal";
import { FindReplaceModal } from "../components/spreadsheet/modals/FindReplaceModal";
import { DeduplicateModal } from "../components/spreadsheet/modals/DeduplicateModal";
import { FilterModal } from "../components/spreadsheet/modals/FilterModal";
import { DataCleaningModal } from "../components/spreadsheet/DataCleaningModal";
import { ExportModal } from "../components/spreadsheet/ExportModal";
import type { WorkbookInfo } from "@shared-types";

export function SpreadsheetPage() {
  const { workbookId } = useParams<{ workbookId?: string }>();
  const navigate = useNavigate();

  const [projectWorkbooks, setProjectWorkbooks] = useState<WorkbookInfo[]>([]);
  const [wbDropdownOpen, setWbDropdownOpen] = useState(false);

  const activeWorkbookId = useSpreadsheetStore((s) => s.activeWorkbookId);
  const activeWorkbook = useSpreadsheetStore((s) => s.activeWorkbook);
  const activeSheet = useSpreadsheetStore((s) => s.activeSheet);
  const preview = useSpreadsheetStore((s) => s.preview);
  const isLoading = useSpreadsheetStore((s) => s.isLoading);
  const errorMessage = useSpreadsheetStore((s) => s.errorMessage);
  const activeModal = useSpreadsheetStore((s) => s.activeModal);

  const loadWorkbook = useSpreadsheetStore((s) => s.loadWorkbook);
  const loadPreview = useSpreadsheetStore((s) => s.loadPreview);
  const openModal = useSpreadsheetStore((s) => s.openModal);

  // Load project workbooks on mount
  useEffect(() => {
    const fetchWorkbooks = async () => {
      try {
        const wbs = await apiClient.listProjectWorkbooks(1);
        setProjectWorkbooks(wbs);

        if (workbookId) {
          const parsedId = parseInt(workbookId, 10);
          if (!isNaN(parsedId)) {
            loadWorkbook(parsedId);
            return;
          }
        }

        // If no workbook in URL, pick the first available workbook or leave null
        if (wbs.length > 0 && !activeWorkbookId) {
          loadWorkbook(wbs[0].id);
        }
      } catch (err) {
        console.error("Failed to fetch project workbooks", err);
      }
    };
    fetchWorkbooks();
  }, [workbookId]);

  const handleSelectWorkbook = (wb: WorkbookInfo) => {
    setWbDropdownOpen(false);
    navigate(`/spreadsheet/${wb.id}`);
    loadWorkbook(wb.id);
  };

  const handleCreateSampleWorkbook = async () => {
    try {
      const created = await apiClient.createWorkbook({
        project_id: 1,
        name: "Financial_Overview_2026",
        sheet_names: ["Revenue", "Expenses", "Summary"],
      });

      // Write sample data to first sheet
      await apiClient.writeCell(created.id, {
        sheet: "Revenue",
        row: 1,
        col: 1,
        value: "Category",
      });
      await apiClient.writeCell(created.id, {
        sheet: "Revenue",
        row: 1,
        col: 2,
        value: "Q1",
      });
      await apiClient.writeCell(created.id, {
        sheet: "Revenue",
        row: 1,
        col: 3,
        value: "Q2",
      });
      await apiClient.writeCell(created.id, {
        sheet: "Revenue",
        row: 1,
        col: 4,
        value: "Total",
      });

      await apiClient.writeCell(created.id, {
        sheet: "Revenue",
        row: 2,
        col: 1,
        value: "Subscriptions",
      });
      await apiClient.writeCell(created.id, {
        sheet: "Revenue",
        row: 2,
        col: 2,
        value: 12500,
        number_format: "$#,##0",
      });
      await apiClient.writeCell(created.id, {
        sheet: "Revenue",
        row: 2,
        col: 3,
        value: 15400,
        number_format: "$#,##0",
      });
      await apiClient.writeCell(created.id, {
        sheet: "Revenue",
        row: 2,
        col: 4,
        value: "=SUM(B2:C2)",
      });

      await apiClient.writeCell(created.id, {
        sheet: "Revenue",
        row: 3,
        col: 1,
        value: "Consulting",
      });
      await apiClient.writeCell(created.id, {
        sheet: "Revenue",
        row: 3,
        col: 2,
        value: 8000,
        number_format: "$#,##0",
      });
      await apiClient.writeCell(created.id, {
        sheet: "Revenue",
        row: 3,
        col: 3,
        value: 9500,
        number_format: "$#,##0",
      });
      await apiClient.writeCell(created.id, {
        sheet: "Revenue",
        row: 3,
        col: 4,
        value: "=SUM(B3:C3)",
      });

      // Refresh list and select
      const wbs = await apiClient.listProjectWorkbooks(1);
      setProjectWorkbooks(wbs);
      navigate(`/spreadsheet/${created.id}`);
      await loadWorkbook(created.id);
    } catch (err) {
      console.error("Failed to create sample workbook", err);
    }
  };

  return (
    <div className="flex flex-col h-full bg-surface-950 overflow-hidden">
      {/* Top Spreadsheet Header */}
      <div className="flex items-center justify-between h-11 px-4 bg-surface-900/90 border-b border-surface-800 shrink-0 select-none">
        {/* Left: Workbook Selector Dropdown */}
        <div className="flex items-center gap-2">
          <div className="relative">
            <button
              onClick={() => setWbDropdownOpen(!wbDropdownOpen)}
              className="flex items-center gap-2 px-2.5 py-1.5 rounded-lg bg-surface-800/80 hover:bg-surface-700/80 text-xs font-semibold text-gray-200 border border-surface-700/50 transition-colors"
            >
              <FileSpreadsheet size={15} className="text-emerald-400" />
              <span className="truncate max-w-[200px]">
                {activeWorkbook?.name || "Select Workbook"}
              </span>
              <ChevronDown size={13} className="text-surface-400" />
            </button>

            {wbDropdownOpen && (
              <div className="absolute top-full left-0 mt-1 w-64 py-1.5 bg-surface-900 border border-surface-700 rounded-xl shadow-2xl z-50 space-y-0.5 animate-fade-in">
                <div className="px-3 py-1 text-[11px] font-semibold text-surface-400 border-b border-surface-800 uppercase tracking-wider">
                  Project Workbooks
                </div>
                <div className="max-h-48 overflow-y-auto py-1">
                  {projectWorkbooks.map((wb) => (
                    <button
                      key={wb.id}
                      onClick={() => handleSelectWorkbook(wb)}
                      className={`w-full text-left px-3 py-1.5 text-xs flex items-center justify-between hover:bg-surface-800/70 transition-colors ${
                        activeWorkbookId === wb.id ? "bg-brand-500/15 text-brand-400 font-medium" : "text-gray-200"
                      }`}
                    >
                      <span className="truncate">{wb.name}</span>
                      <span className="text-[10px] text-surface-500 font-mono">
                        {wb.sheet_count} sheet{wb.sheet_count > 1 ? "s" : ""}
                      </span>
                    </button>
                  ))}
                  {projectWorkbooks.length === 0 && (
                    <div className="px-3 py-2 text-xs text-surface-500 text-center">
                      No workbooks found
                    </div>
                  )}
                </div>
                <div className="border-t border-surface-800 pt-1 px-1">
                  <button
                    onClick={() => {
                      setWbDropdownOpen(false);
                      openModal("newWorkbook");
                    }}
                    className="w-full text-left px-2 py-1.5 rounded text-xs text-brand-400 hover:bg-brand-500/10 flex items-center gap-1.5 font-medium"
                  >
                    <Plus size={13} /> New Workbook
                  </button>
                </div>
              </div>
            )}
          </div>

          <button
            onClick={() => openModal("newWorkbook")}
            className="btn-secondary text-xs px-2.5 py-1.5 flex items-center gap-1.5"
            title="Create New Workbook"
          >
            <Plus size={14} /> <span className="hidden sm:inline">New</span>
          </button>
        </div>

        {/* Right: Quick Action Buttons */}
        <div className="flex items-center gap-2">
          {projectWorkbooks.length === 0 && (
            <button
              onClick={handleCreateSampleWorkbook}
              className="btn-primary text-xs px-3 py-1 flex items-center gap-1.5"
            >
              <Sparkles size={13} /> Sample Sheet
            </button>
          )}
        </div>
      </div>

      {/* Main Workspace Area */}
      {errorMessage && (
        <div className="m-3 p-3 rounded-lg bg-red-500/10 border border-red-500/30 text-red-400 text-xs flex items-center gap-2 shrink-0">
          <AlertCircle size={15} /> {errorMessage}
        </div>
      )}

      {isLoading && !activeWorkbook ? (
        <div className="flex-1 flex items-center justify-center text-surface-400 gap-2">
          <Loader2 size={24} className="animate-spin text-brand-400" />
          <span className="text-sm">Loading spreadsheet...</span>
        </div>
      ) : activeWorkbook ? (
        <div className="flex-1 flex flex-col min-h-0">
          <SpreadsheetToolbar />
          <FormulaBar />
          <SpreadsheetGrid />
          <SheetTabs />
        </div>
      ) : (
        /* Empty State */
        <div className="flex-1 flex flex-col items-center justify-center p-8 text-center animate-fade-in">
          <div className="w-16 h-16 rounded-2xl bg-gradient-to-br from-brand-500/20 to-blue-500/10 border border-brand-500/30 flex items-center justify-center mb-4 shadow-glow">
            <FileSpreadsheet size={32} className="text-brand-400" />
          </div>
          <h2 className="text-xl font-bold text-gray-100 mb-1.5">No Workbook Open</h2>
          <p className="text-surface-400 text-xs max-w-sm mb-6">
            Create a new Excel workbook, import an existing file, or generate one with sample data to start.
          </p>

          <div className="flex flex-wrap items-center justify-center gap-3">
            <button
              onClick={() => openModal("newWorkbook")}
              className="btn-primary text-xs px-4 py-2 flex items-center gap-2"
            >
              <Plus size={15} /> Create Workbook
            </button>
            <button
              onClick={handleCreateSampleWorkbook}
              className="btn-secondary text-xs px-4 py-2 flex items-center gap-2"
            >
              <Sparkles size={15} className="text-brand-400" /> Load Financial Demo
            </button>
          </div>
        </div>
      )}

      {/* Modals */}
      <NewWorkbookModal
        isOpen={activeModal === "newWorkbook"}
        onClose={() => openModal(null)}
      />
      <FindReplaceModal
        isOpen={activeModal === "findReplace"}
        onClose={() => openModal(null)}
      />
      <DeduplicateModal
        isOpen={activeModal === "deduplicate"}
        onClose={() => openModal(null)}
      />
      <FilterModal
        isOpen={activeModal === "filter"}
        onClose={() => openModal(null)}
      />
      {activeWorkbookId && activeSheet && (
        <DataCleaningModal
          isOpen={activeModal === "cleaning"}
          onClose={() => openModal(null)}
          workbookId={activeWorkbookId}
          sheetName={activeSheet}
          headers={(preview?.headers || []).map(String)}
          sampleRows={preview?.rows || []}
          onApplied={() => {
            loadPreview();
          }}
        />
      )}
      {activeWorkbookId && activeWorkbook && (
        <ExportModal
          isOpen={activeModal === "export"}
          onClose={() => openModal(null)}
          workbookId={activeWorkbookId}
          workbookName={activeWorkbook.name}
          sheets={useSpreadsheetStore.getState().sheets}
          activeSheetName={activeSheet || "Sheet"}
        />
      )}
    </div>
  );
}
