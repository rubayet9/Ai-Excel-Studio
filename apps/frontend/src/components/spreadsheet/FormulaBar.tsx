import { useState, useRef } from "react";
import { Check, X, ChevronDown } from "lucide-react";
import {
  coordinateToCellName,
  useSpreadsheetStore,
} from "../../stores/spreadsheetStore";

export function FormulaBar() {
  const selectedCell = useSpreadsheetStore((s) => s.selectedCell);
  const selectedRange = useSpreadsheetStore((s) => s.selectedRange);
  const formulaInput = useSpreadsheetStore((s) => s.formulaInput);
  const setFormulaInput = useSpreadsheetStore((s) => s.setFormulaInput);
  const commitCellEdit = useSpreadsheetStore((s) => s.commitCellEdit);

  const [fxMenuOpen, setFxMenuOpen] = useState(false);
  const inputRef = useRef<HTMLInputElement>(null);

  // Coordinate display (e.g. "A1" or "A1:D10")
  const cellCoordText = selectedRange
    ? `${coordinateToCellName(selectedRange.startRow, selectedRange.startCol)}:${coordinateToCellName(
        selectedRange.endRow,
        selectedRange.endCol
      )}`
    : selectedCell
    ? coordinateToCellName(selectedCell.row, selectedCell.col)
    : "A1";

  const handleCommit = () => {
    if (!selectedCell) return;
    commitCellEdit(selectedCell.row, selectedCell.col, formulaInput);
  };

  const handleCancel = () => {
    if (!selectedCell) return;
    useSpreadsheetStore.getState().selectCell(selectedCell.row, selectedCell.col);
  };

  const insertFormula = (formulaPrefix: string) => {
    setFormulaInput(`=${formulaPrefix}(`);
    setFxMenuOpen(false);
    if (inputRef.current) {
      inputRef.current.focus();
    }
  };

  const formulas = [
    { name: "SUM", desc: "Adds all numbers in range", example: "SUM(A1:A10)" },
    { name: "AVERAGE", desc: "Calculates arithmetic mean", example: "AVERAGE(B2:B20)" },
    { name: "COUNT", desc: "Counts numeric cells", example: "COUNT(C2:C50)" },
    { name: "IF", desc: "Conditional evaluation", example: 'IF(A1>10, "Yes", "No")' },
    { name: "MAX", desc: "Highest value in range", example: "MAX(D1:D10)" },
    { name: "MIN", desc: "Lowest value in range", example: "MIN(D1:D10)" },
  ];

  return (
    <div className="flex items-center gap-2 px-3 py-1.5 bg-surface-950/80 border-b border-surface-800/80 text-xs shrink-0">
      {/* Name Box (Coordinate) */}
      <div className="w-20 px-2 py-1 text-center font-mono font-medium text-gray-200 bg-surface-900 border border-surface-700/60 rounded select-none truncate">
        {cellCoordText}
      </div>

      <div className="w-px h-4 bg-surface-800" />

      {/* Function Button (fx) */}
      <div className="relative">
        <button
          onClick={() => setFxMenuOpen(!fxMenuOpen)}
          className="flex items-center gap-1 px-1.5 py-1 text-surface-400 hover:text-brand-400 hover:bg-surface-800/60 rounded font-serif italic text-xs"
          title="Insert Function"
        >
          <span className="font-bold">fx</span>
          <ChevronDown size={12} />
        </button>

        {fxMenuOpen && (
          <div className="absolute top-full left-0 mt-1 w-64 py-1.5 bg-surface-900 border border-surface-700 rounded-lg shadow-2xl z-40 space-y-0.5">
            <div className="px-3 py-1 text-[11px] font-semibold text-surface-400 border-b border-surface-800 uppercase tracking-wider">
              Common Formulas
            </div>
            {formulas.map((f) => (
              <button
                key={f.name}
                onClick={() => insertFormula(f.name)}
                className="w-full text-left px-3 py-1.5 hover:bg-surface-800/70 group flex flex-col"
              >
                <span className="text-xs font-mono font-medium text-brand-400 group-hover:text-brand-300">
                  ={f.name}()
                </span>
                <span className="text-[10px] text-surface-400">{f.desc}</span>
              </button>
            ))}
          </div>
        )}
      </div>

      {/* Action Buttons (Accept / Cancel) */}
      <div className="flex items-center gap-0.5">
        <button
          onClick={handleCancel}
          className="p-1 text-surface-500 hover:text-red-400 rounded hover:bg-surface-800"
          title="Cancel (Esc)"
        >
          <X size={14} />
        </button>
        <button
          onClick={handleCommit}
          className="p-1 text-surface-500 hover:text-emerald-400 rounded hover:bg-surface-800"
          title="Commit (Enter)"
        >
          <Check size={14} />
        </button>
      </div>

      <div className="w-px h-4 bg-surface-800" />

      {/* Formula Input */}
      <div className="flex-1 relative">
        <input
          ref={inputRef}
          type="text"
          value={formulaInput}
          onChange={(e) => setFormulaInput(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Enter") {
              e.preventDefault();
              handleCommit();
            } else if (e.key === "Escape") {
              e.preventDefault();
              handleCancel();
            }
          }}
          placeholder="Enter formula or cell value (e.g. =SUM(B2:B10) or 450)"
          className="w-full bg-surface-900/90 border border-surface-700/60 rounded px-2.5 py-1 text-xs font-mono text-gray-100 placeholder-surface-600 focus:outline-none focus:border-brand-500/60 focus:ring-1 focus:ring-brand-500/30"
        />
      </div>
    </div>
  );
}
