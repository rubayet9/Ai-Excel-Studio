import { useState } from "react";
import { CopyCheck, X, Loader2, Check } from "lucide-react";
import { apiClient } from "../../../services/api";
import { useSpreadsheetStore } from "../../../stores/spreadsheetStore";

interface DeduplicateModalProps {
  isOpen: boolean;
  onClose: () => void;
}

export function DeduplicateModal({ isOpen, onClose }: DeduplicateModalProps) {
  const [selectedCols, setSelectedCols] = useState<number[]>([]);
  const [keep, setKeep] = useState<"first" | "last">("first");
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [resultMessage, setResultMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const activeWorkbookId = useSpreadsheetStore((s) => s.activeWorkbookId);
  const activeSheet = useSpreadsheetStore((s) => s.activeSheet);
  const preview = useSpreadsheetStore((s) => s.preview);
  const loadPreview = useSpreadsheetStore((s) => s.loadPreview);

  if (!isOpen) return null;

  const headers = preview?.headers || [];

  const toggleColumn = (colIdx: number) => {
    setSelectedCols((prev) =>
      prev.includes(colIdx) ? prev.filter((c) => c !== colIdx) : [...prev, colIdx]
    );
  };

  const toggleAll = () => {
    if (selectedCols.length === headers.length) {
      setSelectedCols([]);
    } else {
      setSelectedCols(headers.map((_: unknown, i: number) => i + 1));
    }
  };

  const handleExecute = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!activeWorkbookId || !activeSheet) {
      setError("No active sheet selected.");
      return;
    }

    setIsSubmitting(true);
    setError(null);
    setResultMessage(null);

    try {
      const res = await apiClient.deduplicate(activeWorkbookId, {
        sheet: activeSheet,
        columns: selectedCols.length > 0 ? selectedCols : undefined,
        keep,
      });

      setResultMessage(`Removed ${res.rows_removed} duplicate rows.`);
      await loadPreview();
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Deduplication failed");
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
          <div className="w-9 h-9 rounded-lg bg-amber-500/20 text-amber-400 flex items-center justify-center border border-amber-500/30">
            <CopyCheck size={20} />
          </div>
          <div>
            <h3 className="text-base font-semibold text-gray-100">Remove Duplicates</h3>
            <p className="text-xs text-surface-400">
              Deduplicate rows in sheet: <span className="font-mono text-brand-400 font-medium">{activeSheet}</span>
            </p>
          </div>
        </div>

        {error && (
          <div className="mb-4 p-3 rounded-lg bg-red-500/10 border border-red-500/30 text-red-400 text-xs">
            {error}
          </div>
        )}

        {resultMessage && (
          <div className="mb-4 p-3 rounded-lg bg-emerald-500/10 border border-emerald-500/30 text-emerald-400 text-xs flex items-center gap-2">
            <Check size={14} /> {resultMessage}
          </div>
        )}

        <form onSubmit={handleExecute} className="space-y-4">
          <div>
            <div className="flex items-center justify-between mb-2">
              <label className="text-xs font-medium text-surface-300">
                Match Duplicate Columns
              </label>
              <button
                type="button"
                onClick={toggleAll}
                className="text-[11px] text-brand-400 hover:text-brand-300"
              >
                {selectedCols.length === headers.length ? "Deselect All" : "Select All"}
              </button>
            </div>

            <div className="max-h-40 overflow-y-auto rounded-lg border border-surface-800 bg-surface-950/60 p-2 space-y-1">
              {headers.map((h: unknown, idx: number) => {
                const colNum = idx + 1;
                const isChecked = selectedCols.includes(colNum);
                return (
                  <label
                    key={idx}
                    className="flex items-center gap-2 px-2 py-1 rounded hover:bg-surface-800/40 text-xs text-surface-300 cursor-pointer"
                  >
                    <input
                      type="checkbox"
                      checked={isChecked}
                      onChange={() => toggleColumn(colNum)}
                      className="rounded border-surface-700 text-brand-500 focus:ring-brand-500 bg-surface-900"
                    />
                    <span className="font-medium text-gray-200">
                      {String(h || `Column ${colNum}`)}
                    </span>
                  </label>
                );
              })}
            </div>
            <p className="text-[11px] text-surface-500 mt-1">
              {selectedCols.length === 0
                ? "No column selected: all columns must match to count as duplicate."
                : `Matching on ${selectedCols.length} selected column(s).`}
            </p>
          </div>

          <div>
            <label className="block text-xs font-medium text-surface-300 mb-1.5">
              Keep Occurrence
            </label>
            <div className="grid grid-cols-2 gap-2">
              <button
                type="button"
                onClick={() => setKeep("first")}
                className={`px-3 py-1.5 rounded-lg text-xs font-medium border transition-colors ${
                  keep === "first"
                    ? "bg-brand-500/20 border-brand-500/40 text-brand-300"
                    : "bg-surface-950 border-surface-800 text-surface-400 hover:text-gray-300"
                }`}
              >
                Keep First
              </button>
              <button
                type="button"
                onClick={() => setKeep("last")}
                className={`px-3 py-1.5 rounded-lg text-xs font-medium border transition-colors ${
                  keep === "last"
                    ? "bg-brand-500/20 border-brand-500/40 text-brand-300"
                    : "bg-surface-950 border-surface-800 text-surface-400 hover:text-gray-300"
                }`}
              >
                Keep Last
              </button>
            </div>
          </div>

          <div className="flex items-center justify-end gap-2.5 pt-3 border-t border-surface-800/60">
            <button
              type="button"
              onClick={onClose}
              className="btn-secondary text-xs px-3.5 py-1.5"
            >
              Close
            </button>
            <button
              type="submit"
              disabled={isSubmitting}
              className="btn-primary text-xs px-4 py-1.5 flex items-center gap-1.5"
            >
              {isSubmitting ? (
                <>
                  <Loader2 size={14} className="animate-spin" /> Deduplicating...
                </>
              ) : (
                <>
                  <CopyCheck size={14} /> Remove Duplicates
                </>
              )}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
