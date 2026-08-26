import { useState } from "react";
import { Replace, X, Loader2, Check } from "lucide-react";
import { apiClient } from "../../../services/api";
import { useSpreadsheetStore } from "../../../stores/spreadsheetStore";

interface FindReplaceModalProps {
  isOpen: boolean;
  onClose: () => void;
}

export function FindReplaceModal({ isOpen, onClose }: FindReplaceModalProps) {
  const [findVal, setFindVal] = useState("");
  const [replaceVal, setReplaceVal] = useState("");
  const [matchCase, setMatchCase] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [resultMessage, setResultMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const activeWorkbookId = useSpreadsheetStore((s) => s.activeWorkbookId);
  const activeSheet = useSpreadsheetStore((s) => s.activeSheet);
  const loadPreview = useSpreadsheetStore((s) => s.loadPreview);

  if (!isOpen) return null;

  const handleExecute = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!findVal) {
      setError("Please specify what text to find.");
      return;
    }
    if (!activeWorkbookId || !activeSheet) {
      setError("No active sheet selected.");
      return;
    }

    setIsSubmitting(true);
    setError(null);
    setResultMessage(null);

    try {
      const res = await apiClient.findReplace(activeWorkbookId, {
        sheet: activeSheet,
        find_val: findVal,
        replace_val: replaceVal,
        match_case: matchCase,
      });

      setResultMessage(`Replaced ${res.replacements} occurrences.`);
      await loadPreview();
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Find and replace failed");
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
          <div className="w-9 h-9 rounded-lg bg-sky-500/20 text-sky-400 flex items-center justify-center border border-sky-500/30">
            <Replace size={20} />
          </div>
          <div>
            <h3 className="text-base font-semibold text-gray-100">Find & Replace</h3>
            <p className="text-xs text-surface-400">
              Replace values in sheet: <span className="font-mono text-brand-400 font-medium">{activeSheet}</span>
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
            <label className="block text-xs font-medium text-surface-300 mb-1.5">
              Find Text
            </label>
            <input
              type="text"
              placeholder="Search value..."
              value={findVal}
              onChange={(e) => setFindVal(e.target.value)}
              className="w-full bg-surface-950/80 border border-surface-700/60 rounded-lg px-3 py-2 text-sm text-gray-200 placeholder-surface-500 focus:outline-none focus:border-brand-500"
              autoFocus
            />
          </div>

          <div>
            <label className="block text-xs font-medium text-surface-300 mb-1.5">
              Replace With
            </label>
            <input
              type="text"
              placeholder="New replacement text..."
              value={replaceVal}
              onChange={(e) => setReplaceVal(e.target.value)}
              className="w-full bg-surface-950/80 border border-surface-700/60 rounded-lg px-3 py-2 text-sm text-gray-200 placeholder-surface-500 focus:outline-none focus:border-brand-500"
            />
          </div>

          <div className="flex items-center gap-2 pt-1">
            <input
              type="checkbox"
              id="matchCaseCheck"
              checked={matchCase}
              onChange={(e) => setMatchCase(e.target.checked)}
              className="rounded border-surface-700 text-brand-500 focus:ring-brand-500 bg-surface-950"
            />
            <label htmlFor="matchCaseCheck" className="text-xs text-surface-300 select-none cursor-pointer">
              Match case (case-sensitive)
            </label>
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
                  <Loader2 size={14} className="animate-spin" /> Replacing...
                </>
              ) : (
                <>
                  <Replace size={14} /> Replace All
                </>
              )}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
