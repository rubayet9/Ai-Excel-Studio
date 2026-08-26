import { useState } from "react";
import {
  Bold,
  AlignLeft,
  AlignCenter,
  AlignRight,
  DollarSign,
  Percent,
  Hash,
  ArrowUpDown,
  Replace,
  CopyCheck,
  Sparkles,
  Maximize2,
  RefreshCw,
  Palette,
  Wand2,
  Download,
} from "lucide-react";
import { apiClient } from "../../services/api";
import { useSpreadsheetStore } from "../../stores/spreadsheetStore";

export function SpreadsheetToolbar() {
  const activeWorkbookId = useSpreadsheetStore((s) => s.activeWorkbookId);
  const activeSheet = useSpreadsheetStore((s) => s.activeSheet);
  const selectedCell = useSpreadsheetStore((s) => s.selectedCell);
  const selectedRange = useSpreadsheetStore((s) => s.selectedRange);
  const loadPreview = useSpreadsheetStore((s) => s.loadPreview);
  const openModal = useSpreadsheetStore((s) => s.openModal);

  const [headerStyleOpen, setHeaderStyleOpen] = useState(false);
  const [fillColorOpen, setFillColorOpen] = useState(false);

  const getTargetRange = () => {
    if (selectedRange) return selectedRange;
    if (selectedCell) {
      return {
        startRow: selectedCell.row,
        startCol: selectedCell.col,
        endRow: selectedCell.row,
        endCol: selectedCell.col,
      };
    }
    return { startRow: 1, startCol: 1, endRow: 1, endCol: 1 };
  };

  const applyFormat = async (formatDict: Record<string, unknown>) => {
    if (!activeWorkbookId || !activeSheet) return;
    const range = getTargetRange();
    try {
      await apiClient.formatRange(activeWorkbookId, {
        sheet: activeSheet,
        start_row: range.startRow,
        start_col: range.startCol,
        end_row: range.endRow,
        end_col: range.endCol,
        format_dict: formatDict,
      });
      await loadPreview();
    } catch (err) {
      console.error("Format error", err);
    }
  };

  const handleHeaderStyle = async (
    styleName: "default" | "bold_border" | "blue_fill" | "dark_fill" | "green_accent"
  ) => {
    if (!activeWorkbookId || !activeSheet) return;
    setHeaderStyleOpen(false);
    try {
      await apiClient.applyHeaderStyle(activeWorkbookId, {
        sheet: activeSheet,
        style_name: styleName,
      });
      await loadPreview();
    } catch (err) {
      console.error("Header style error", err);
    }
  };

  const handleAutoFit = async () => {
    if (!activeWorkbookId || !activeSheet) return;
    try {
      await apiClient.autofitColumns(activeWorkbookId, activeSheet);
      await loadPreview();
    } catch (err) {
      console.error("Autofit error", err);
    }
  };

  const fillColors = [
    { name: "Blue", hex: "4472C4", bg: "bg-[#4472C4]" },
    { name: "Dark", hex: "333333", bg: "bg-[#333333]" },
    { name: "Green", hex: "70AD47", bg: "bg-[#70AD47]" },
    { name: "Amber", hex: "ED7D31", bg: "bg-[#ED7D31]" },
    { name: "Purple", hex: "7030A0", bg: "bg-[#7030A0]" },
    { name: "Clear", hex: "", bg: "bg-transparent border border-surface-600" },
  ];

  return (
    <div className="flex items-center gap-1.5 px-3 py-1.5 bg-surface-900/90 border-b border-surface-800/80 text-xs overflow-x-auto shrink-0 select-none">
      {/* Quick Format Tools */}
      <div className="flex items-center gap-0.5 pr-2 border-r border-surface-800/80">
        <button
          onClick={() => applyFormat({ font_bold: true })}
          className="btn-ghost p-1.5 hover:text-brand-400"
          title="Bold (Ctrl+B)"
        >
          <Bold size={15} />
        </button>

        <button
          onClick={() => applyFormat({ alignment: "left" })}
          className="btn-ghost p-1.5 hover:text-brand-400"
          title="Align Left"
        >
          <AlignLeft size={15} />
        </button>
        <button
          onClick={() => applyFormat({ alignment: "center" })}
          className="btn-ghost p-1.5 hover:text-brand-400"
          title="Align Center"
        >
          <AlignCenter size={15} />
        </button>
        <button
          onClick={() => applyFormat({ alignment: "right" })}
          className="btn-ghost p-1.5 hover:text-brand-400"
          title="Align Right"
        >
          <AlignRight size={15} />
        </button>

        {/* Fill Color Picker */}
        <div className="relative">
          <button
            onClick={() => setFillColorOpen(!fillColorOpen)}
            className="btn-ghost p-1.5 hover:text-brand-400 flex items-center gap-1"
            title="Cell Fill Color"
          >
            <Palette size={15} />
          </button>
          {fillColorOpen && (
            <div className="absolute top-full left-0 mt-1 p-2 bg-surface-900 border border-surface-700 rounded-lg shadow-xl z-30 grid grid-cols-3 gap-1.5">
              {fillColors.map((color) => (
                <button
                  key={color.name}
                  onClick={() => {
                    setFillColorOpen(false);
                    applyFormat({ fill_color: color.hex });
                  }}
                  className={`w-6 h-6 rounded-md ${color.bg} hover:scale-110 transition-transform`}
                  title={color.name}
                />
              ))}
            </div>
          )}
        </div>
      </div>

      {/* Number Formats */}
      <div className="flex items-center gap-0.5 pr-2 border-r border-surface-800/80">
        <button
          onClick={() => applyFormat({ number_format: "$#,##0.00" })}
          className="btn-ghost p-1.5 hover:text-emerald-400"
          title="Currency Format ($)"
        >
          <DollarSign size={15} />
        </button>
        <button
          onClick={() => applyFormat({ number_format: "0.00%" })}
          className="btn-ghost p-1.5 hover:text-emerald-400"
          title="Percentage Format (%)"
        >
          <Percent size={15} />
        </button>
        <button
          onClick={() => applyFormat({ number_format: "#,##0.00" })}
          className="btn-ghost p-1.5 hover:text-emerald-400"
          title="Number Format (2 decimals)"
        >
          <Hash size={15} />
        </button>
      </div>

      {/* Operations */}
      <div className="flex items-center gap-0.5 pr-2 border-r border-surface-800/80">
        <button
          onClick={() => openModal("filter")}
          className="btn-ghost p-1.5 hover:text-brand-400 flex items-center gap-1 text-surface-300"
          title="Sort & Filter"
        >
          <ArrowUpDown size={15} />
          <span className="hidden sm:inline text-[11px]">Sort</span>
        </button>

        <button
          onClick={() => openModal("findReplace")}
          className="btn-ghost p-1.5 hover:text-sky-400 flex items-center gap-1 text-surface-300"
          title="Find & Replace"
        >
          <Replace size={15} />
          <span className="hidden sm:inline text-[11px]">Find</span>
        </button>

        <button
          onClick={() => openModal("deduplicate")}
          className="btn-ghost p-1.5 hover:text-amber-400 flex items-center gap-1 text-surface-300"
          title="Remove Duplicates"
        >
          <CopyCheck size={15} />
          <span className="hidden sm:inline text-[11px]">Deduplicate</span>
        </button>

        <button
          onClick={() => openModal("cleaning")}
          className="btn-ghost p-1.5 hover:text-brand-400 flex items-center gap-1 text-brand-300 bg-brand-500/10 border border-brand-500/20 rounded-md"
          title="Clean & Transform Data (Regex, Fuzzy Match, Normalization, Outliers)"
        >
          <Wand2 size={14} className="text-brand-400" />
          <span className="text-[11px] font-medium text-brand-300">Clean Data</span>
        </button>

        <button
          onClick={handleAutoFit}
          className="btn-ghost p-1.5 hover:text-brand-400 flex items-center gap-1 text-surface-300"
          title="Auto-fit Column Widths"
        >
          <Maximize2 size={15} />
          <span className="hidden sm:inline text-[11px]">Auto-fit</span>
        </button>
      </div>

      {/* Header Style Presets */}
      <div className="relative">
        <button
          onClick={() => setHeaderStyleOpen(!headerStyleOpen)}
          className="btn-ghost px-2 py-1 hover:text-brand-400 flex items-center gap-1.5 text-surface-300"
          title="Apply Header Style"
        >
          <Sparkles size={14} className="text-brand-400" />
          <span className="text-[11px]">Header Style</span>
        </button>
        {headerStyleOpen && (
          <div className="absolute top-full left-0 mt-1 w-44 py-1 bg-surface-900 border border-surface-700 rounded-lg shadow-xl z-30 space-y-0.5">
            <button
              onClick={() => handleHeaderStyle("blue_fill")}
              className="w-full text-left px-3 py-1.5 text-xs text-gray-200 hover:bg-surface-800 flex items-center gap-2"
            >
              <span className="w-3 h-3 rounded-full bg-[#4472C4]" /> Blue Fill
            </button>
            <button
              onClick={() => handleHeaderStyle("dark_fill")}
              className="w-full text-left px-3 py-1.5 text-xs text-gray-200 hover:bg-surface-800 flex items-center gap-2"
            >
              <span className="w-3 h-3 rounded-full bg-[#333333]" /> Dark Fill
            </button>
            <button
              onClick={() => handleHeaderStyle("green_accent")}
              className="w-full text-left px-3 py-1.5 text-xs text-gray-200 hover:bg-surface-800 flex items-center gap-2"
            >
              <span className="w-3 h-3 rounded-full bg-[#70AD47]" /> Green Accent
            </button>
            <button
              onClick={() => handleHeaderStyle("bold_border")}
              className="w-full text-left px-3 py-1.5 text-xs text-gray-200 hover:bg-surface-800 flex items-center gap-2"
            >
              <span className="w-3 h-3 rounded-full border border-gray-400" /> Bold Border
            </button>
            <button
              onClick={() => handleHeaderStyle("default")}
              className="w-full text-left px-3 py-1.5 text-xs text-gray-200 hover:bg-surface-800 flex items-center gap-2"
            >
              <span className="w-3 h-3 rounded-full bg-surface-700" /> Default Bold
            </button>
          </div>
        )}
      </div>

      <div className="ml-auto flex items-center gap-1.5">
        <button
          onClick={() => openModal("export")}
          className="btn-secondary px-2.5 py-1 text-xs flex items-center gap-1.5 bg-surface-800 hover:bg-surface-700 text-indigo-300 hover:text-indigo-200 border-indigo-500/20"
          title="Export Spreadsheet (XLSX, CSV, PDF, JSON, HTML)"
        >
          <Download size={13} className="text-indigo-400" />
          <span className="font-semibold text-[11px]">Export</span>
        </button>

        <button
          onClick={() => loadPreview()}
          className="btn-ghost p-1.5 hover:text-brand-400"
          title="Refresh Grid Preview"
        >
          <RefreshCw size={14} />
        </button>
      </div>
    </div>
  );
}
