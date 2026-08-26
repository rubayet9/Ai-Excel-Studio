import { useState } from "react";
import { Link } from "react-router-dom";
import {
  Upload,
  FileSpreadsheet,
  CheckCircle,
  Loader2,
  ExternalLink,
  Sparkles,
  FileText,
  Trash2,
} from "lucide-react";
import { useIngestionStore } from "../stores/ingestionStore";
import { DropZone } from "../components/ingestion/DropZone";
import { ExtractedTablePreview } from "../components/ingestion/ExtractedTablePreview";

export function ImportPage() {
  const [customWorkbookName, setCustomWorkbookName] = useState("");

  const selectedFile = useIngestionStore((s) => s.selectedFile);
  const previewResult = useIngestionStore((s) => s.previewResult);
  const activeTableIndex = useIngestionStore((s) => s.activeTableIndex);
  const isExtracting = useIngestionStore((s) => s.isExtracting);
  const isConverting = useIngestionStore((s) => s.isConverting);
  const convertedWorkbook = useIngestionStore((s) => s.convertedWorkbook);
  const errorMessage = useIngestionStore((s) => s.errorMessage);

  const setFile = useIngestionStore((s) => s.setFile);
  const setActiveTable = useIngestionStore((s) => s.setActiveTable);
  const updateHeader = useIngestionStore((s) => s.updateHeader);
  const convertDocument = useIngestionStore((s) => s.convertDocument);
  const reset = useIngestionStore((s) => s.reset);

  const handleConvert = async () => {
    const defaultName = selectedFile
      ? `${selectedFile.name.replace(/\.[^/.]+$/, "")}_converted`
      : undefined;
    const finalName = customWorkbookName.trim() || defaultName;
    await convertDocument(1, finalName);
  };

  return (
    <div className="flex-1 flex flex-col h-full bg-surface-950 overflow-y-auto">
      {/* Top Header */}
      <div className="flex items-center justify-between h-14 px-6 bg-surface-900/80 border-b border-surface-800 shrink-0">
        <div className="flex items-center gap-3">
          <div className="w-8 h-8 rounded-xl bg-gradient-to-br from-blue-500 to-indigo-600 flex items-center justify-center text-white shadow-glow">
            <Upload size={17} />
          </div>
          <div>
            <h2 className="text-sm font-semibold text-gray-100">Document Ingestion & OCR</h2>
            <p className="text-[10px] text-surface-400">Extract tables from PDFs and Images directly to Excel</p>
          </div>
        </div>

        {selectedFile && (
          <button
            onClick={reset}
            className="text-xs text-surface-400 hover:text-red-400 flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-surface-800 hover:border-red-500/30 transition-colors"
          >
            <Trash2 size={13} /> Reset
          </button>
        )}
      </div>

      <div className="max-w-5xl mx-auto w-full p-6 space-y-6 flex-1">
        {/* Error Alert */}
        {errorMessage && (
          <div className="p-3.5 rounded-xl bg-red-500/10 border border-red-500/30 text-red-400 text-xs">
            {errorMessage}
          </div>
        )}

        {/* Success Banner */}
        {convertedWorkbook && (
          <div className="glass-card p-5 bg-emerald-500/10 border border-emerald-500/30 rounded-2xl flex items-center justify-between gap-4 animate-fade-in">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 rounded-xl bg-emerald-500/20 text-emerald-400 flex items-center justify-center shrink-0">
                <CheckCircle size={22} />
              </div>
              <div>
                <h4 className="text-sm font-semibold text-gray-100">
                  Successfully converted to {convertedWorkbook.name}.xlsx!
                </h4>
                <p className="text-xs text-emerald-400/80 mt-0.5">
                  {convertedWorkbook.sheet_count} worksheet(s) created and registered in project.
                </p>
              </div>
            </div>

            <Link
              to={`/spreadsheet/${convertedWorkbook.file_id}`}
              className="btn-primary text-xs px-4 py-2 flex items-center gap-2 bg-emerald-600 hover:bg-emerald-500 shrink-0"
            >
              <FileSpreadsheet size={15} /> Open in Spreadsheet <ExternalLink size={13} />
            </Link>
          </div>
        )}

        {/* Upload Drop Zone */}
        {!selectedFile && (
          <DropZone onFileSelected={setFile} isProcessing={isExtracting} />
        )}

        {/* Selected File Details */}
        {selectedFile && !convertedWorkbook && (
          <div className="glass-card p-3.5 bg-surface-900/60 border border-surface-800 rounded-xl flex items-center justify-between gap-3">
            <div className="flex items-center gap-2.5 min-w-0">
              <div className="w-8 h-8 rounded-lg bg-surface-800 text-brand-400 flex items-center justify-center shrink-0">
                <FileText size={16} />
              </div>
              <div className="min-w-0">
                <p className="text-xs font-semibold text-gray-200 truncate">{selectedFile.name}</p>
                <p className="text-[10px] text-surface-400">
                  {(selectedFile.size / 1024).toFixed(1)} KB • {selectedFile.type || "Document"}
                </p>
              </div>
            </div>

            {isExtracting && (
              <div className="flex items-center gap-2 text-xs text-brand-400 shrink-0">
                <Loader2 size={15} className="animate-spin" />
                <span>Extracting tabular data...</span>
              </div>
            )}
          </div>
        )}

        {/* Extracted Table Preview */}
        {previewResult && previewResult.tables.length > 0 && !convertedWorkbook && (
          <div className="space-y-4">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <Sparkles size={16} className="text-brand-400" />
                <h3 className="text-sm font-semibold text-gray-200">
                  Extracted Tables ({previewResult.tables.length})
                </h3>
              </div>
              <span className="text-[11px] text-surface-400">
                Click column headers to rename before generating workbook
              </span>
            </div>

            <ExtractedTablePreview
              tables={previewResult.tables}
              activeTableIndex={activeTableIndex}
              onSelectTable={setActiveTable}
              onUpdateHeader={updateHeader}
            />

            {/* Conversion Controls */}
            <div className="glass-card p-4 bg-surface-900/90 border border-surface-800 rounded-xl flex flex-col sm:flex-row items-center justify-between gap-4">
              <div className="w-full sm:w-auto flex-1 max-w-md">
                <label className="block text-[11px] text-surface-400 mb-1">
                  Destination Workbook Name
                </label>
                <input
                  type="text"
                  value={customWorkbookName}
                  onChange={(e) => setCustomWorkbookName(e.target.value)}
                  placeholder={
                    selectedFile
                      ? `${selectedFile.name.replace(/\.[^/.]+$/, "")}_converted.xlsx`
                      : "workbook_name.xlsx"
                  }
                  className="input-field text-xs py-2 w-full"
                />
              </div>

              <button
                onClick={handleConvert}
                disabled={isConverting}
                className="btn-primary text-xs px-5 py-2.5 flex items-center gap-2 w-full sm:w-auto justify-center"
              >
                {isConverting ? (
                  <>
                    <Loader2 size={14} className="animate-spin" /> Converting...
                  </>
                ) : (
                  <>
                    <FileSpreadsheet size={15} /> Convert to Excel Workbook
                  </>
                )}
              </button>
            </div>
          </div>
        )}

        {previewResult && previewResult.tables.length === 0 && !isExtracting && (
          <div className="text-center py-12 glass-card rounded-2xl border border-surface-800 p-8 space-y-3">
            <p className="text-xs text-surface-400">
              No tabular data detected in this document. You can still convert it into an empty workbook.
            </p>
            <button onClick={handleConvert} className="btn-secondary text-xs px-4 py-2">
              Create Excel Workbook
            </button>
          </div>
        )}
      </div>
    </div>
  );
}
