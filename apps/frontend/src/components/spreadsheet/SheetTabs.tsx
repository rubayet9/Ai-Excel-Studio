import { useState } from "react";
import {
  Plus,
  MoreVertical,
  Edit2,
  Trash2,
  ChevronLeft,
  ChevronRight,
  Check,
  X,
  Loader2,
} from "lucide-react";
import { useSpreadsheetStore } from "../../stores/spreadsheetStore";

export function SheetTabs() {
  const sheets = useSpreadsheetStore((s) => s.sheets);
  const activeSheet = useSpreadsheetStore((s) => s.activeSheet);
  const preview = useSpreadsheetStore((s) => s.preview);
  const isSaving = useSpreadsheetStore((s) => s.isSaving);
  const currentPage = useSpreadsheetStore((s) => s.currentPage);
  const pageSize = useSpreadsheetStore((s) => s.pageSize);

  const changeSheet = useSpreadsheetStore((s) => s.changeSheet);
  const addSheet = useSpreadsheetStore((s) => s.addSheet);
  const renameSheet = useSpreadsheetStore((s) => s.renameSheet);
  const deleteSheet = useSpreadsheetStore((s) => s.deleteSheet);
  const loadPreview = useSpreadsheetStore((s) => s.loadPreview);

  const [isAdding, setIsAdding] = useState(false);
  const [newSheetName, setNewSheetName] = useState("");

  const [renamingSheet, setRenamingSheet] = useState<string | null>(null);
  const [renameValue, setRenameValue] = useState("");

  const [menuOpenSheet, setMenuOpenSheet] = useState<string | null>(null);

  const handleAddSubmit = async () => {
    if (!newSheetName.trim()) {
      setIsAdding(false);
      return;
    }
    await addSheet(newSheetName.trim());
    setNewSheetName("");
    setIsAdding(false);
  };

  const handleRenameSubmit = async (oldName: string) => {
    if (!renameValue.trim() || renameValue === oldName) {
      setRenamingSheet(null);
      return;
    }
    await renameSheet(oldName, renameValue.trim());
    setRenamingSheet(null);
  };

  const totalRows = preview?.total_rows || 0;
  const totalCols = preview?.total_cols || 0;
  const totalPages = Math.ceil(Math.max(totalRows - 1, 1) / pageSize) || 1;

  return (
    <div className="flex items-center justify-between h-9 px-3 bg-surface-900 border-t border-surface-800 text-xs shrink-0 select-none">
      {/* Left: Sheet Tabs List */}
      <div className="flex items-center gap-1 overflow-x-auto py-1">
        {sheets.map((sheet) => {
          const isActive = activeSheet === sheet.name;
          const isRenaming = renamingSheet === sheet.name;

          return (
            <div
              key={sheet.name}
              className={`group relative flex items-center h-7 px-3 rounded-md transition-all cursor-pointer font-medium ${
                isActive
                  ? "bg-surface-950 text-brand-400 shadow-sm border border-surface-700/80"
                  : "text-surface-400 hover:text-gray-200 hover:bg-surface-800/60"
              }`}
              onClick={() => {
                if (!isRenaming && !isActive) {
                  changeSheet(sheet.name);
                }
              }}
            >
              {isRenaming ? (
                <div className="flex items-center gap-1" onClick={(e) => e.stopPropagation()}>
                  <input
                    type="text"
                    value={renameValue}
                    onChange={(e) => setRenameValue(e.target.value)}
                    onKeyDown={(e) => {
                      if (e.key === "Enter") handleRenameSubmit(sheet.name);
                      if (e.key === "Escape") setRenamingSheet(null);
                    }}
                    autoFocus
                    className="w-20 px-1 py-0.5 bg-surface-900 border border-brand-500 rounded text-xs text-gray-100 outline-none"
                  />
                  <button
                    onClick={() => handleRenameSubmit(sheet.name)}
                    className="text-emerald-400 hover:text-emerald-300"
                  >
                    <Check size={12} />
                  </button>
                  <button
                    onClick={() => setRenamingSheet(null)}
                    className="text-surface-400 hover:text-red-400"
                  >
                    <X size={12} />
                  </button>
                </div>
              ) : (
                <>
                  <span className="truncate max-w-[120px]">{sheet.name}</span>

                  {/* Context Menu Button */}
                  <button
                    onClick={(e) => {
                      e.stopPropagation();
                      setMenuOpenSheet(menuOpenSheet === sheet.name ? null : sheet.name);
                    }}
                    className="ml-1.5 p-0.5 opacity-0 group-hover:opacity-100 text-surface-400 hover:text-gray-200 rounded transition-opacity"
                    title="Sheet options"
                  >
                    <MoreVertical size={12} />
                  </button>

                  {/* Dropdown Menu */}
                  {menuOpenSheet === sheet.name && (
                    <div
                      className="absolute bottom-full left-0 mb-1 w-32 py-1 bg-surface-900 border border-surface-700 rounded-lg shadow-xl z-40 space-y-0.5 text-xs"
                      onClick={(e) => e.stopPropagation()}
                    >
                      <button
                        onClick={() => {
                          setRenameValue(sheet.name);
                          setRenamingSheet(sheet.name);
                          setMenuOpenSheet(null);
                        }}
                        className="w-full text-left px-2.5 py-1 text-gray-200 hover:bg-surface-800 flex items-center gap-2"
                      >
                        <Edit2 size={12} className="text-surface-400" /> Rename
                      </button>
                      {sheets.length > 1 && (
                        <button
                          onClick={() => {
                            setMenuOpenSheet(null);
                            deleteSheet(sheet.name);
                          }}
                          className="w-full text-left px-2.5 py-1 text-red-400 hover:bg-red-500/10 flex items-center gap-2"
                        >
                          <Trash2 size={12} /> Delete
                        </button>
                      )}
                    </div>
                  )}
                </>
              )}
            </div>
          );
        })}

        {/* Add Sheet Input or Button */}
        {isAdding ? (
          <div className="flex items-center gap-1 px-2 h-7 bg-surface-950 border border-surface-700 rounded-md">
            <input
              type="text"
              placeholder="Sheet Name"
              value={newSheetName}
              onChange={(e) => setNewSheetName(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === "Enter") handleAddSubmit();
                if (e.key === "Escape") setIsAdding(false);
              }}
              autoFocus
              className="w-24 px-1 py-0.5 bg-transparent text-xs text-gray-100 placeholder-surface-500 outline-none"
            />
            <button onClick={handleAddSubmit} className="text-emerald-400 hover:text-emerald-300">
              <Check size={12} />
            </button>
            <button onClick={() => setIsAdding(false)} className="text-surface-400 hover:text-red-400">
              <X size={12} />
            </button>
          </div>
        ) : (
          <button
            onClick={() => setIsAdding(true)}
            className="flex items-center justify-center w-7 h-7 rounded-md text-surface-400 hover:text-brand-400 hover:bg-surface-800/60 transition-colors"
            title="Add New Sheet"
          >
            <Plus size={14} />
          </button>
        )}
      </div>

      {/* Right: Metrics & Pagination */}
      <div className="flex items-center gap-3 text-[11px] text-surface-500 shrink-0">
        {/* Saving Indicator */}
        {isSaving && (
          <span className="flex items-center gap-1 text-brand-400 animate-pulse">
            <Loader2 size={11} className="animate-spin" /> Saving...
          </span>
        )}

        <span>
          Rows: <strong className="text-surface-300 font-mono">{totalRows}</strong>
        </span>
        <div className="w-px h-3 bg-surface-800" />
        <span>
          Cols: <strong className="text-surface-300 font-mono">{totalCols}</strong>
        </span>

        {/* Page navigation for large datasets */}
        {totalPages > 1 && (
          <>
            <div className="w-px h-3 bg-surface-800" />
            <div className="flex items-center gap-1">
              <button
                disabled={currentPage <= 1}
                onClick={() => loadPreview(undefined, currentPage - 1)}
                className="p-0.5 rounded hover:bg-surface-800 disabled:opacity-30 disabled:cursor-not-allowed"
                title="Previous Page"
              >
                <ChevronLeft size={13} />
              </button>
              <span className="font-mono">
                {currentPage} / {totalPages}
              </span>
              <button
                disabled={currentPage >= totalPages}
                onClick={() => loadPreview(undefined, currentPage + 1)}
                className="p-0.5 rounded hover:bg-surface-800 disabled:opacity-30 disabled:cursor-not-allowed"
                title="Next Page"
              >
                <ChevronRight size={13} />
              </button>
            </div>
          </>
        )}
      </div>
    </div>
  );
}
