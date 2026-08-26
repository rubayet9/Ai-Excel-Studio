import { useState, useRef, useEffect } from "react";
import {
  columnNumberToName,
  useSpreadsheetStore,
} from "../../stores/spreadsheetStore";

const DEFAULT_ROW_COUNT = 40;
const DEFAULT_COL_COUNT = 16;

export function SpreadsheetGrid() {
  const preview = useSpreadsheetStore((s) => s.preview);
  const selectedCell = useSpreadsheetStore((s) => s.selectedCell);
  const selectedRange = useSpreadsheetStore((s) => s.selectedRange);
  const isEditing = useSpreadsheetStore((s) => s.isEditing);
  const selectCell = useSpreadsheetStore((s) => s.selectCell);
  const setIsEditing = useSpreadsheetStore((s) => s.setIsEditing);
  const commitCellEdit = useSpreadsheetStore((s) => s.commitCellEdit);

  const [editValue, setEditValue] = useState("");
  const inputRef = useRef<HTMLInputElement>(null);
  const gridContainerRef = useRef<HTMLDivElement>(null);

  // Compute total visible grid rows and cols (min size 40x16)
  const actualRows = (preview?.rows?.length || 0) + 1; // +1 for header row
  const totalGridRows = Math.max(actualRows, DEFAULT_ROW_COUNT);

  const actualCols = preview?.headers?.length || (preview?.rows?.[0]?.length || 0);
  const totalGridCols = Math.max(actualCols, DEFAULT_COL_COUNT);

  // Helper to read cell value from preview data
  const getCellValue = (row: number, col: number): string | number | boolean | null => {
    if (!preview) return null;
    if (row === 1) {
      // Header row
      return preview.headers[col - 1] ?? null;
    }
    const dataRowIdx = row - 2;
    const rowData = preview.rows[dataRowIdx];
    return rowData ? rowData[col - 1] ?? null : null;
  };

  // Keyboard navigation & Shortcuts
  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (!selectedCell) return;

    if (isEditing) {
      if (e.key === "Enter") {
        e.preventDefault();
        commitCellEdit(selectedCell.row, selectedCell.col, editValue);
        setIsEditing(false);
        selectCell(Math.min(selectedCell.row + 1, totalGridRows), selectedCell.col);
      } else if (e.key === "Escape") {
        e.preventDefault();
        setIsEditing(false);
      } else if (e.key === "Tab") {
        e.preventDefault();
        commitCellEdit(selectedCell.row, selectedCell.col, editValue);
        setIsEditing(false);
        selectCell(selectedCell.row, Math.min(selectedCell.col + 1, totalGridCols));
      }
      return;
    }

    // Navigation when not editing
    if (e.key === "ArrowUp") {
      e.preventDefault();
      selectCell(Math.max(1, selectedCell.row - 1), selectedCell.col);
    } else if (e.key === "ArrowDown") {
      e.preventDefault();
      selectCell(Math.min(totalGridRows, selectedCell.row + 1), selectedCell.col);
    } else if (e.key === "ArrowLeft") {
      e.preventDefault();
      selectCell(selectedCell.row, Math.max(1, selectedCell.col - 1));
    } else if (e.key === "ArrowRight") {
      e.preventDefault();
      selectCell(selectedCell.row, Math.min(totalGridCols, selectedCell.col + 1));
    } else if (e.key === "Tab") {
      e.preventDefault();
      if (e.shiftKey) {
        selectCell(selectedCell.row, Math.max(1, selectedCell.col - 1));
      } else {
        selectCell(selectedCell.row, Math.min(totalGridCols, selectedCell.col + 1));
      }
    } else if (e.key === "Enter") {
      e.preventDefault();
      const currentVal = getCellValue(selectedCell.row, selectedCell.col);
      setEditValue(currentVal !== null ? String(currentVal) : "");
      setIsEditing(true);
    } else if (e.key === "Delete" || e.key === "Backspace") {
      e.preventDefault();
      commitCellEdit(selectedCell.row, selectedCell.col, "");
    } else if (e.key.length === 1 && !e.ctrlKey && !e.metaKey && !e.altKey) {
      // Direct typing into cell starts edit mode
      setEditValue(e.key);
      setIsEditing(true);
    }
  };

  useEffect(() => {
    if (isEditing && inputRef.current) {
      inputRef.current.focus();
    }
  }, [isEditing]);

  const handleCellDoubleClick = (row: number, col: number) => {
    selectCell(row, col);
    const val = getCellValue(row, col);
    setEditValue(val !== null ? String(val) : "");
    setIsEditing(true);
  };

  const isCellSelected = (r: number, c: number) => {
    if (selectedCell && selectedCell.row === r && selectedCell.col === c) return true;
    if (
      selectedRange &&
      r >= selectedRange.startRow &&
      r <= selectedRange.endRow &&
      c >= selectedRange.startCol &&
      c <= selectedRange.endCol
    ) {
      return true;
    }
    return false;
  };

  return (
    <div
      ref={gridContainerRef}
      tabIndex={0}
      onKeyDown={handleKeyDown}
      className="flex-1 overflow-auto bg-surface-950 outline-none select-none relative focus:ring-0"
    >
      <table className="border-collapse table-fixed text-xs font-sans">
        {/* Column Headers */}
        <thead className="sticky top-0 z-20 bg-surface-900 shadow-sm">
          <tr>
            {/* Top-Left Corner Cell */}
            <th className="sticky left-0 z-30 w-12 min-w-[48px] h-7 bg-surface-900 border-r border-b border-surface-800 text-center text-surface-500 font-mono text-[10px]" />

            {/* Column Letter Headers (A, B, C...) */}
            {Array.from({ length: totalGridCols }).map((_, cIdx) => {
              const colNum = cIdx + 1;
              const isColActive = selectedCell?.col === colNum;
              return (
                <th
                  key={cIdx}
                  className={`w-32 min-w-[120px] max-w-[200px] h-7 border-r border-b border-surface-800 font-mono text-[11px] font-semibold text-center truncate px-2 transition-colors ${
                    isColActive
                      ? "bg-brand-500/20 text-brand-300 border-b-brand-500/50"
                      : "text-surface-400 bg-surface-900/90"
                  }`}
                >
                  {columnNumberToName(colNum)}
                </th>
              );
            })}
          </tr>
        </thead>

        {/* Rows Body */}
        <tbody>
          {Array.from({ length: totalGridRows }).map((_, rIdx) => {
            const rowNum = rIdx + 1;
            const isHeaderRow = rowNum === 1;
            const isRowActive = selectedCell?.row === rowNum;

            return (
              <tr key={rIdx} className="group">
                {/* Row Number Header (1, 2, 3...) */}
                <td
                  className={`sticky left-0 z-10 w-12 min-w-[48px] h-7 border-r border-b border-surface-800 font-mono text-[10px] text-center transition-colors truncate select-none ${
                    isRowActive
                      ? "bg-brand-500/20 text-brand-300 font-bold"
                      : "bg-surface-900 text-surface-500 group-hover:text-surface-300"
                  }`}
                >
                  {rowNum}
                </td>

                {/* Data Cells in Row */}
                {Array.from({ length: totalGridCols }).map((_, cIdx) => {
                  const colNum = cIdx + 1;
                  const isSelected = isCellSelected(rowNum, colNum);
                  const isCurrentActive = selectedCell?.row === rowNum && selectedCell?.col === colNum;
                  const cellValue = getCellValue(rowNum, colNum);

                  return (
                    <td
                      key={cIdx}
                      onClick={() => {
                        if (!isEditing) {
                          selectCell(rowNum, colNum);
                        }
                      }}
                      onDoubleClick={() => handleCellDoubleClick(rowNum, colNum)}
                      className={`relative h-7 px-2 border-r border-b border-surface-800/80 truncate cursor-cell transition-all ${
                        isHeaderRow
                          ? "font-semibold text-gray-100 bg-surface-900/40"
                          : "text-gray-200"
                      } ${
                        isCurrentActive
                          ? "ring-2 ring-brand-500 ring-inset bg-brand-500/10 z-10"
                          : isSelected
                          ? "bg-brand-500/15"
                          : "hover:bg-surface-900/30"
                      }`}
                    >
                      {isCurrentActive && isEditing ? (
                        <input
                          ref={inputRef}
                          type="text"
                          value={editValue}
                          onChange={(e) => setEditValue(e.target.value)}
                          onBlur={() => {
                            commitCellEdit(rowNum, colNum, editValue);
                            setIsEditing(false);
                          }}
                          className="absolute inset-0 w-full h-full px-2 bg-surface-950 text-gray-100 font-mono text-xs outline-none ring-2 ring-brand-400 z-20"
                        />
                      ) : (
                        <span className="block truncate">
                          {cellValue !== null && cellValue !== undefined
                            ? String(cellValue)
                            : ""}
                        </span>
                      )}
                    </td>
                  );
                })}
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
