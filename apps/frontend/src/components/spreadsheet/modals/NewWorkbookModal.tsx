import { useState } from "react";
import { Plus, X, FileSpreadsheet, Loader2 } from "lucide-react";
import { apiClient } from "../../../services/api";
import { useSpreadsheetStore } from "../../../stores/spreadsheetStore";

interface NewWorkbookModalProps {
  isOpen: boolean;
  onClose: () => void;
  projectId?: number;
}

export function NewWorkbookModal({ isOpen, onClose, projectId = 1 }: NewWorkbookModalProps) {
  const [name, setName] = useState("");
  const [sheetNamesStr, setSheetNamesStr] = useState("Sheet1");
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadWorkbook = useSpreadsheetStore((state) => state.loadWorkbook);

  if (!isOpen) return null;

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!name.trim()) {
      setError("Workbook name is required");
      return;
    }

    setIsSubmitting(true);
    setError(null);

    const sheet_names = sheetNamesStr
      .split(",")
      .map((s) => s.trim())
      .filter(Boolean);

    try {
      const created = await apiClient.createWorkbook({
        project_id: projectId,
        name: name.trim(),
        sheet_names: sheet_names.length > 0 ? sheet_names : undefined,
      });

      await loadWorkbook(created.id);
      setName("");
      setSheetNamesStr("Sheet1");
      onClose();
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Failed to create workbook");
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
          <div className="w-9 h-9 rounded-lg bg-brand-500/20 text-brand-400 flex items-center justify-center border border-brand-500/30">
            <FileSpreadsheet size={20} />
          </div>
          <div>
            <h3 className="text-base font-semibold text-gray-100">Create New Workbook</h3>
            <p className="text-xs text-surface-400">Initialize a new .xlsx file with custom sheets</p>
          </div>
        </div>

        {error && (
          <div className="mb-4 p-3 rounded-lg bg-red-500/10 border border-red-500/30 text-red-400 text-xs">
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="block text-xs font-medium text-surface-300 mb-1.5">
              Workbook Name
            </label>
            <input
              type="text"
              placeholder="e.g. Sales_Report_2026"
              value={name}
              onChange={(e) => setName(e.target.value)}
              className="w-full bg-surface-950/80 border border-surface-700/60 rounded-lg px-3 py-2 text-sm text-gray-200 placeholder-surface-500 focus:outline-none focus:border-brand-500 focus:ring-1 focus:ring-brand-500"
              autoFocus
            />
          </div>

          <div>
            <label className="block text-xs font-medium text-surface-300 mb-1.5">
              Sheet Names (comma separated)
            </label>
            <input
              type="text"
              placeholder="Sheet1, Summary, Data"
              value={sheetNamesStr}
              onChange={(e) => setSheetNamesStr(e.target.value)}
              className="w-full bg-surface-950/80 border border-surface-700/60 rounded-lg px-3 py-2 text-sm text-gray-200 placeholder-surface-500 focus:outline-none focus:border-brand-500 focus:ring-1 focus:ring-brand-500"
            />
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
                  <Loader2 size={14} className="animate-spin" /> Creating...
                </>
              ) : (
                <>
                  <Plus size={14} /> Create Workbook
                </>
              )}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
