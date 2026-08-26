import { useState } from "react";
import {
  Download,
  FileSpreadsheet,
  FileText,
  FileCode,
  Globe,
  Loader2,
  Check,
  ShieldCheck,
} from "lucide-react";
import type { ExportFormat, SheetInfo } from "@shared-types";
import { apiClient } from "../../services/api";

interface ExportModalProps {
  workbookId: number;
  workbookName: string;
  sheets: SheetInfo[];
  activeSheetName: string;
  isOpen: boolean;
  onClose: () => void;
}

interface FormatOption {
  id: ExportFormat;
  label: string;
  ext: string;
  description: string;
  icon: React.ComponentType<{ size?: number; className?: string }>;
  color: string;
}

const FORMAT_OPTIONS: FormatOption[] = [
  {
    id: "xlsx",
    label: "Excel Workbook",
    ext: ".xlsx",
    description: "Complete workbook with formatting and live formulas",
    icon: FileSpreadsheet,
    color: "text-emerald-400 border-emerald-500/30 bg-emerald-500/10",
  },
  {
    id: "csv",
    label: "CSV Spreadsheet",
    ext: ".csv",
    description: "Universal comma-separated tabular values",
    icon: FileText,
    color: "text-blue-400 border-blue-500/30 bg-blue-500/10",
  },
  {
    id: "tsv",
    label: "TSV Tab-Separated",
    ext: ".tsv",
    description: "Tab-delimited text for data pipelines",
    icon: FileText,
    color: "text-cyan-400 border-cyan-500/30 bg-cyan-500/10",
  },
  {
    id: "json",
    label: "JSON Records",
    ext: ".json",
    description: "Structured JSON objects array for APIs",
    icon: FileCode,
    color: "text-amber-400 border-amber-500/30 bg-amber-500/10",
  },
  {
    id: "pdf",
    label: "PDF Report Document",
    ext: ".pdf",
    description: "Print-ready landscape document with Navy styling",
    icon: FileSpreadsheet,
    color: "text-red-400 border-red-500/30 bg-red-500/10",
  },
  {
    id: "html",
    label: "Interactive HTML",
    ext: ".html",
    description: "Standalone responsive web report",
    icon: Globe,
    color: "text-purple-400 border-purple-500/30 bg-purple-500/10",
  },
];

export function ExportModal({
  workbookId,
  workbookName,
  sheets,
  activeSheetName,
  isOpen,
  onClose,
}: ExportModalProps) {
  const [selectedFormat, setSelectedFormat] = useState<ExportFormat>("xlsx");
  const [selectedSheet, setSelectedSheet] = useState<string>(activeSheetName || (sheets[0]?.name ?? "Sheet"));
  const [reportTitle, setReportTitle] = useState<string>(`${workbookName} — Report`);
  const [isExporting, setIsExporting] = useState(false);
  const [exportSuccess, setExportSuccess] = useState<{
    filename: string;
    sizeBytes: number;
    sha256: string;
    downloadUrl: string;
  } | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  if (!isOpen) return null;

  const handleExport = async () => {
    setIsExporting(true);
    setErrorMsg(null);
    setExportSuccess(null);

    try {
      if (selectedFormat === "xlsx") {
        // Direct workbook download
        const url = apiClient.getWorkbookDownloadUrl(workbookId);
        const link = document.createElement("a");
        link.href = url;
        link.download = `${workbookName}.xlsx`;
        document.body.appendChild(link);
        link.click();
        document.body.removeChild(link);

        setExportSuccess({
          filename: `${workbookName}.xlsx`,
          sizeBytes: 0,
          sha256: "verified",
          downloadUrl: url,
        });
      } else {
        const res = await apiClient.exportWorkbook(workbookId, {
          format: selectedFormat,
          sheet_name: selectedSheet,
          title: reportTitle,
        });

        // Trigger automatic browser download
        const link = document.createElement("a");
        link.href = res.download_url;
        link.download = res.filename;
        document.body.appendChild(link);
        link.click();
        document.body.removeChild(link);

        setExportSuccess({
          filename: res.filename,
          sizeBytes: res.size_bytes,
          sha256: res.sha256,
          downloadUrl: res.download_url,
        });
      }
    } catch (err: unknown) {
      setErrorMsg(err instanceof Error ? err.message : "Export failed.");
    } finally {
      setIsExporting(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 backdrop-blur-sm p-4 animate-fade-in">
      <div className="glass-card bg-surface-900 border border-surface-700 rounded-2xl w-full max-w-lg p-6 space-y-5 shadow-2xl">
        {/* Header */}
        <div className="flex items-center justify-between border-b border-surface-800 pb-3">
          <div className="flex items-center gap-2.5">
            <div className="w-8 h-8 rounded-xl bg-indigo-500/20 text-indigo-400 flex items-center justify-center">
              <Download size={18} />
            </div>
            <div>
              <h3 className="text-sm font-semibold text-gray-100">Export Spreadsheet</h3>
              <p className="text-[11px] text-surface-400">{workbookName}</p>
            </div>
          </div>
          <button
            onClick={() => {
              onClose();
              setExportSuccess(null);
            }}
            className="p-1 rounded-lg text-surface-400 hover:text-gray-200"
          >
            ✕
          </button>
        </div>

        {exportSuccess ? (
          <div className="space-y-4 text-center py-4 animate-fade-in">
            <div className="w-12 h-12 rounded-full bg-emerald-500/20 text-emerald-400 border border-emerald-500/30 flex items-center justify-center mx-auto shadow-glow">
              <Check size={24} strokeWidth={3} />
            </div>
            <div>
              <h4 className="text-sm font-bold text-gray-100">Download Started!</h4>
              <p className="text-xs text-surface-400 mt-1 font-mono">{exportSuccess.filename}</p>
              {exportSuccess.sizeBytes > 0 && (
                <div className="flex items-center justify-center gap-2 text-[11px] text-surface-500 mt-2 font-mono">
                  <ShieldCheck size={13} className="text-emerald-400" />
                  <span>SHA-256: {exportSuccess.sha256.slice(0, 16)}...</span>
                  <span>•</span>
                  <span>{(exportSuccess.sizeBytes / 1024).toFixed(1)} KB</span>
                </div>
              )}
            </div>
            <div className="flex items-center justify-center gap-2 pt-2">
              <button
                onClick={() => {
                  onClose();
                  setExportSuccess(null);
                }}
                className="btn-primary text-xs px-5 py-2 bg-indigo-600 hover:bg-indigo-500"
              >
                Done
              </button>
            </div>
          </div>
        ) : (
          <div className="space-y-4">
            {errorMsg && (
              <div className="p-3 rounded-xl bg-red-500/10 border border-red-500/30 text-red-400 text-xs">
                {errorMsg}
              </div>
            )}

            {/* Format Picker Grid */}
            <div>
              <label className="block text-[11px] font-semibold text-surface-400 mb-2 uppercase tracking-wider">
                Select Output Format
              </label>
              <div className="grid grid-cols-2 sm:grid-cols-3 gap-2.5">
                {FORMAT_OPTIONS.map((opt) => {
                  const Icon = opt.icon;
                  const isSelected = selectedFormat === opt.id;
                  return (
                    <button
                      key={opt.id}
                      type="button"
                      onClick={() => setSelectedFormat(opt.id)}
                      className={`p-3 rounded-xl border text-left flex flex-col justify-between transition-all ${
                        isSelected
                          ? "bg-indigo-600/15 border-indigo-500 shadow-md ring-1 ring-indigo-500/50"
                          : "bg-surface-800/60 border-surface-700/60 hover:bg-surface-800 hover:border-surface-600"
                      }`}
                    >
                      <div className="flex items-center justify-between mb-1.5">
                        <div className={`w-7 h-7 rounded-lg border flex items-center justify-center ${opt.color}`}>
                          <Icon size={14} />
                        </div>
                        <span className="text-[10px] font-mono font-bold text-surface-400">{opt.ext}</span>
                      </div>
                      <div>
                        <div className={`text-xs font-bold ${isSelected ? "text-indigo-300" : "text-gray-200"}`}>
                          {opt.label}
                        </div>
                        <div className="text-[10px] text-surface-400 leading-tight mt-0.5 line-clamp-2">
                          {opt.description}
                        </div>
                      </div>
                    </button>
                  );
                })}
              </div>
            </div>

            {/* Sheet Selection (for single-sheet formats) */}
            {selectedFormat !== "xlsx" && (
              <div>
                <label className="block text-[11px] font-medium text-surface-400 mb-1">
                  Source Sheet Tab
                </label>
                <select
                  value={selectedSheet}
                  onChange={(e) => setSelectedSheet(e.target.value)}
                  className="input-field text-xs py-2 w-full font-medium"
                >
                  {sheets.map((s) => (
                    <option key={s.name} value={s.name}>
                      {s.name} ({s.row_count} rows, {s.col_count} cols)
                    </option>
                  ))}
                </select>
              </div>
            )}

            {/* Title for PDF / HTML */}
            {(selectedFormat === "pdf" || selectedFormat === "html") && (
              <div>
                <label className="block text-[11px] font-medium text-surface-400 mb-1">
                  Report Header Title
                </label>
                <input
                  type="text"
                  value={reportTitle}
                  onChange={(e) => setReportTitle(e.target.value)}
                  placeholder="Report Document Title"
                  className="input-field text-xs py-2 w-full font-medium"
                />
              </div>
            )}

            {/* Action Buttons */}
            <div className="flex items-center justify-end gap-2 pt-2 border-t border-surface-800">
              <button
                type="button"
                onClick={onClose}
                className="btn-ghost text-xs px-4 py-2 text-surface-400 hover:text-gray-200"
              >
                Cancel
              </button>
              <button
                type="button"
                onClick={handleExport}
                disabled={isExporting}
                className="btn-primary text-xs px-5 py-2 flex items-center gap-2 bg-indigo-600 hover:bg-indigo-500 shadow-md"
              >
                {isExporting ? <Loader2 size={14} className="animate-spin" /> : <Download size={14} />}
                <span>Export & Download</span>
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
