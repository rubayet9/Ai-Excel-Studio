import { useState } from "react";
import { Filter, X, Loader2, ArrowUpDown } from "lucide-react";
import { apiClient } from "../../../services/api";
import { useSpreadsheetStore } from "../../../stores/spreadsheetStore";

interface FilterModalProps {
  isOpen: boolean;
  onClose: () => void;
}

export function FilterModal({ isOpen, onClose }: FilterModalProps) {
  const [colIdx, setColIdx] = useState<number>(1);
  const [sortOrder, setSortOrder] = useState<"asc" | "desc">("asc");
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const activeWorkbookId = useSpreadsheetStore((s) => s.activeWorkbookId);
  const activeSheet = useSpreadsheetStore((s) => s.activeSheet);
  const preview = useSpreadsheetStore((s) => s.preview);
  const loadPreview = useSpreadsheetStore((s) => s.loadPreview);

  if (!isOpen) return null;

  const headers = preview?.headers || [];
  const totalRows = preview?.total_rows || 1;
  const totalCols = preview?.total_cols || 1;

  const handleSort = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!activeWorkbookId || !activeSheet) {
      setError("No active sheet selected.");
      return;
    }
    if (totalRows <= 1) {
      setError("Sheet has no data rows to sort.");
      return;
    }

    setIsSubmitting(true);
    setError(null);

    try {
      await apiClient.sortRange(activeWorkbookId, {
        sheet: activeSheet,
        start_row: 2, // Sort data rows, preserve header
        end_row: totalRows,
        start_col: 1,
        end_col: totalCols,
        sort_col: colIdx,
        order: sortOrder,
      });

      await loadPreview();
      onClose();
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Sort operation failed");
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm animate-fade-in">
      <div className="glass-card w-full max-w-md p-6 bg-surface-900/90 border border-surface-700/60 shadow-2xl relative">
        <button
          onClick={onClose}
          className="absolute top-4 right-4 text-surface-400 hover:text-gray-200 transition-colors"
        >
          <X size={18} />
        </button>

        <div className="flex items-center gap-2.5 mb-5">
          <div className="w-9 h-9 rounded-lg bg-emerald-500/20 text-emerald-400 flex items-center justify-center border border-emerald-500/30">
            <Filter size={20} />
          </div>
          <div>
            <h3 className="text-base font-semibold text-gray-100">Sort & Order Range</h3>
            <p className="text-xs text-surface-400">
              Sort rows in sheet: <span className="font-mono text-brand-400 font-medium">{activeSheet}</span>
            </p>
          </div>
        </div>

        {error && (
          <div className="mb-4 p-3 rounded-lg bg-red-500/10 border border-red-500/30 text-red-400 text-xs">
            {error}
          </div>
        )}

        <form onSubmit={handleSort} className="space-y-4">
          <div>
            <label className="block text-xs font-medium text-surface-300 mb-1.5">
              Sort By Column
            </label>
            <select
              value={colIdx}
              onChange={(e) => setColIdx(Number(e.target.value))}
              className="w-full bg-surface-950/80 border border-surface-700/60 rounded-lg px-3 py-2 text-sm text-gray-200 focus:outline-none focus:border-brand-500"
            >
              {headers.map((h: unknown, i: number) => (
                <option key={i} value={i + 1}>
                  {String(h || `Column ${i + 1}`)}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-xs font-medium text-surface-300 mb-1.5">
              Sort Direction
            </label>
            <div className="grid grid-cols-2 gap-2">
              <button
                type="button"
                onClick={() => setSortOrder("asc")}
                className={`px-3 py-2 rounded-lg text-xs font-medium border flex items-center justify-center gap-1.5 transition-colors ${
                  sortOrder === "asc"
                    ? "bg-brand-500/20 border-brand-500/40 text-brand-300"
                    : "bg-surface-950 border-surface-800 text-surface-400 hover:text-gray-300"
                }`}
              >
                <ArrowUpDown size={14} /> Ascending (A → Z, 0 → 9)
              </button>
              <button
                type="button"
                onClick={() => setSortOrder("desc")}
                className={`px-3 py-2 rounded-lg text-xs font-medium border flex items-center justify-center gap-1.5 transition-colors ${
                  sortOrder === "desc"
                    ? "bg-brand-500/20 border-brand-500/40 text-brand-300"
                    : "bg-surface-950 border-surface-800 text-surface-400 hover:text-gray-300"
                }`}
              >
                <ArrowUpDown size={14} className="rotate-180" /> Descending (Z → A, 9 → 0)
              </button>
            </div>
          </div>

          <div className="flex items-center justify-end gap-2.5 pt-3 border-t border-surface-800/60">
            <button
              type="button"
              onClick={onClose}
              className="btn-secondary text-xs px-3.5 py-1.5"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={isSubmitting}
              className="btn-primary text-xs px-4 py-1.5 flex items-center gap-1.5"
            >
              {isSubmitting ? (
                <>
                  <Loader2 size={14} className="animate-spin" /> Sorting...
                </>
              ) : (
                <>
                  <Filter size={14} /> Apply Sort
                </>
              )}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
