import { useState } from "react";
import { Table, Check, Edit2, Sparkles } from "lucide-react";
import type { ExtractedTable } from "@shared-types";

interface ExtractedTablePreviewProps {
  tables: ExtractedTable[];
  activeTableIndex: number;
  onSelectTable: (index: number) => void;
  onUpdateHeader: (tableIndex: number, colIndex: number, newHeader: string) => void;
}

export function ExtractedTablePreview({
  tables,
  activeTableIndex,
  onSelectTable,
  onUpdateHeader,
}: ExtractedTablePreviewProps) {
  const [editingCol, setEditingCol] = useState<number | null>(null);
  const [tempHeader, setTempHeader] = useState("");

  const currentTable = tables[activeTableIndex] || tables[0];
  if (!currentTable) return null;

  const startEditHeader = (colIdx: number, currentName: string) => {
    setEditingCol(colIdx);
    setTempHeader(currentName);
  };

  const saveHeader = (colIdx: number) => {
    if (tempHeader.trim()) {
      onUpdateHeader(activeTableIndex, colIdx, tempHeader.trim());
    }
    setEditingCol(null);
  };

  return (
    <div className="glass-card bg-surface-900/80 border border-surface-800 rounded-xl overflow-hidden space-y-3 p-4 animate-fade-in">
      {/* Table Selector Tabs */}
      <div className="flex items-center justify-between gap-3 border-b border-surface-800/80 pb-3">
        <div className="flex items-center gap-2 overflow-x-auto py-1">
          {tables.map((tbl, idx) => (
            <button
              key={idx}
              onClick={() => onSelectTable(idx)}
              className={`px-3 py-1.5 rounded-lg text-xs font-medium transition-all flex items-center gap-1.5 shrink-0 ${
                activeTableIndex === idx
                  ? "bg-brand-500/20 text-brand-400 border border-brand-500/30 shadow-sm"
                  : "bg-surface-800/50 text-surface-400 hover:text-gray-200 hover:bg-surface-800 border border-surface-700/50"
              }`}
            >
              <Table size={13} />
              <span>
                {tbl.table_name || `Table ${idx + 1}`}
                {tbl.page_number ? ` (Page ${tbl.page_number})` : ""}
              </span>
            </button>
          ))}
        </div>

        {/* Metrics */}
        <div className="flex items-center gap-3 text-xs text-surface-400 shrink-0">
          <span>
            {currentTable.row_count} rows × {currentTable.col_count} columns
          </span>
          {currentTable.confidence && (
            <span className="flex items-center gap-1 text-[11px] px-2 py-0.5 rounded-full bg-brand-500/10 text-brand-400 border border-brand-500/20">
              <Sparkles size={11} /> {Math.round(currentTable.confidence * 100)}% Match
            </span>
          )}
        </div>
      </div>

      {/* Grid Preview */}
      <div className="overflow-x-auto max-h-80 border border-surface-800 rounded-lg">
        <table className="w-full text-xs text-left border-collapse">
          <thead>
            <tr className="bg-surface-800/90 text-surface-300 font-semibold border-b border-surface-700">
              <th className="py-2.5 px-3 w-10 text-center text-surface-500 font-mono text-[10px] border-r border-surface-700">
                #
              </th>
              {currentTable.headers.map((header, colIdx) => (
                <th
                  key={colIdx}
                  className="py-2.5 px-3 font-mono text-gray-200 border-r border-surface-700/60 min-w-[130px] group"
                >
                  {editingCol === colIdx ? (
                    <div className="flex items-center gap-1">
                      <input
                        type="text"
                        value={tempHeader}
                        onChange={(e) => setTempHeader(e.target.value)}
                        onKeyDown={(e) => {
                          if (e.key === "Enter") saveHeader(colIdx);
                          if (e.key === "Escape") setEditingCol(null);
                        }}
                        autoFocus
                        className="w-full bg-surface-950 text-brand-400 border border-brand-500 rounded px-1.5 py-0.5 text-xs focus:outline-none"
                      />
                      <button
                        onClick={() => saveHeader(colIdx)}
                        className="p-1 hover:text-brand-400"
                      >
                        <Check size={12} />
                      </button>
                    </div>
                  ) : (
                    <div
                      onClick={() => startEditHeader(colIdx, header)}
                      className="flex items-center justify-between cursor-pointer hover:text-brand-400"
                    >
                      <span className="truncate">{header}</span>
                      <Edit2 size={11} className="opacity-0 group-hover:opacity-60 transition-opacity" />
                    </div>
                  )}
                </th>
              ))}
            </tr>
          </thead>
          <tbody className="divide-y divide-surface-800/60">
            {currentTable.rows.map((row, rIdx) => (
              <tr key={rIdx} className="hover:bg-surface-800/30 transition-colors">
                <td className="py-2 px-3 text-center text-surface-500 font-mono text-[10px] bg-surface-900/40 border-r border-surface-800">
                  {rIdx + 1}
                </td>
                {currentTable.headers.map((_, cIdx) => (
                  <td
                    key={cIdx}
                    className="py-2 px-3 text-surface-300 border-r border-surface-800/60 font-mono truncate max-w-[200px]"
                  >
                    {row[cIdx] !== null && row[cIdx] !== undefined ? String(row[cIdx]) : ""}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
