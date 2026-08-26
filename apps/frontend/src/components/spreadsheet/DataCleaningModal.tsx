import { useState, useEffect } from "react";
import {
  Sparkles,
  X,
  Check,
  Loader2,
  Calendar,
  Phone,
  Split,
  Combine,
  Type,
  TrendingDown,
  Filter,
  Layers,
  AlertCircle,
  Eye,
} from "lucide-react";
import type {
  CleaningOperationType,
  CleaningPreviewResult,
  OutlierDetectionResult,
} from "@shared-types";
import { apiClient } from "../../services/api";

interface DataCleaningModalProps {
  isOpen: boolean;
  onClose: () => void;
  workbookId: number;
  sheetName: string;
  headers: string[];
  sampleRows: (string | number | boolean | null)[][];
  onApplied: () => void;
}

interface OperationOption {
  id: CleaningOperationType | "detect_outliers";
  label: string;
  description: string;
  icon: React.ComponentType<{ size?: number; className?: string }>;
  color: string;
}

const OPERATIONS: OperationOption[] = [
  {
    id: "clean_whitespace",
    label: "Trim Whitespace",
    description: "Strip leading/trailing spaces and collapse redundant spaces",
    icon: Sparkles,
    color: "text-blue-400 bg-blue-500/10 border-blue-500/20",
  },
  {
    id: "change_case",
    label: "Standardize Case",
    description: "Convert text to Title Case, UPPERCASE, lowercase, snake_case",
    icon: Type,
    color: "text-purple-400 bg-purple-500/10 border-purple-500/20",
  },
  {
    id: "deduplicate_exact",
    label: "Exact Deduplication",
    description: "Identify and remove exact duplicate rows across columns",
    icon: Layers,
    color: "text-amber-400 bg-amber-500/10 border-amber-500/20",
  },
  {
    id: "deduplicate_fuzzy",
    label: "Fuzzy Deduplication",
    description: "Detect near-duplicate typos with RapidFuzz similarity matching",
    icon: Layers,
    color: "text-orange-400 bg-orange-500/10 border-orange-500/20",
  },
  {
    id: "standardize_dates",
    label: "Standardize Dates",
    description: "Normalize varied date formats into uniform YYYY-MM-DD",
    icon: Calendar,
    color: "text-emerald-400 bg-emerald-500/10 border-emerald-500/20",
  },
  {
    id: "standardize_phone_numbers",
    label: "Standardize Phones",
    description: "Format phone numbers into international standard E.164",
    icon: Phone,
    color: "text-cyan-400 bg-cyan-500/10 border-cyan-500/20",
  },
  {
    id: "split_column",
    label: "Split Column",
    description: "Split text into multiple columns by comma, space, or delimiter",
    icon: Split,
    color: "text-indigo-400 bg-indigo-500/10 border-indigo-500/20",
  },
  {
    id: "merge_columns",
    label: "Merge Columns",
    description: "Concatenate multiple columns into a single unified column",
    icon: Combine,
    color: "text-violet-400 bg-violet-500/10 border-violet-500/20",
  },
  {
    id: "detect_outliers",
    label: "Anomaly & Outliers",
    description: "Statistically flag IQR and Z-Score outliers in numeric columns",
    icon: TrendingDown,
    color: "text-rose-400 bg-rose-500/10 border-rose-500/20",
  },
  {
    id: "impute_missing",
    label: "Impute Missing",
    description: "Fill blanks using mean, median, mode, or constant value",
    icon: AlertCircle,
    color: "text-teal-400 bg-teal-500/10 border-teal-500/20",
  },
  {
    id: "filter_rows",
    label: "Filter & Delete",
    description: "Filter and remove rows matching a custom condition",
    icon: Filter,
    color: "text-red-400 bg-red-500/10 border-red-500/20",
  },
];

export function DataCleaningModal({
  isOpen,
  onClose,
  workbookId,
  sheetName,
  headers,
  sampleRows,
  onApplied,
}: DataCleaningModalProps) {
  const [activeOp, setActiveOp] = useState<CleaningOperationType | "detect_outliers">("clean_whitespace");
  const [selectedColumns, setSelectedColumns] = useState<string[]>([]);
  
  // Specific Operation Options
  const [caseType, setCaseType] = useState<"title" | "upper" | "lower" | "sentence" | "snake" | "camel">("title");
  const [fuzzyThreshold, setFuzzyThreshold] = useState<number>(85);
  const [targetDateFormat, setTargetDateFormat] = useState<string>("%Y-%m-%d");
  const [phoneFormat, setPhoneFormat] = useState<"E164" | "NATIONAL" | "INTERNATIONAL">("E164");
  const [phoneRegion, setPhoneRegion] = useState<string>("US");
  const [splitDelimiter, setSplitDelimiter] = useState<string>(",");
  const [mergeNewName, setMergeNewName] = useState<string>("Merged_Column");
  const [mergeSeparator, setMergeSeparator] = useState<string>(" ");
  const [imputeStrategy, setImputeStrategy] = useState<"mean" | "median" | "mode" | "forward" | "constant">("constant");
  const [imputeFillValue, setImputeFillValue] = useState<string>("N/A");
  const [filterOperator, setFilterOperator] = useState<string>("is_null");
  const [filterValue, setFilterValue] = useState<string>("");

  // Preview / Execution State
  const [previewData, setPreviewData] = useState<CleaningPreviewResult | null>(null);
  const [outlierResults, setOutlierResults] = useState<OutlierDetectionResult | null>(null);
  const [isPreviewing, setIsPreviewing] = useState(false);
  const [isApplying, setIsApplying] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  // Initialize selected column with first header
  useEffect(() => {
    if (headers && headers.length > 0) {
      setSelectedColumns([headers[0]]);
    }
  }, [headers]);

  if (!isOpen) return null;

  const toggleColumn = (col: string) => {
    if (selectedColumns.includes(col)) {
      setSelectedColumns(selectedColumns.filter((c) => c !== col));
    } else {
      setSelectedColumns([...selectedColumns, col]);
    }
  };

  const selectSingleColumn = (col: string) => {
    setSelectedColumns([col]);
  };

  const getParams = (): Record<string, unknown> => {
    switch (activeOp) {
      case "clean_whitespace":
        return { columns: selectedColumns, mode: "all" };
      case "change_case":
        return { columns: selectedColumns, case_type: caseType };
      case "deduplicate_exact":
        return { subset: selectedColumns.length > 0 ? selectedColumns : undefined, keep: "first" };
      case "deduplicate_fuzzy":
        return { column: selectedColumns[0] || headers[0], threshold: fuzzyThreshold, keep: "first" };
      case "standardize_dates":
        return { columns: selectedColumns, target_format: targetDateFormat };
      case "standardize_phone_numbers":
        return { columns: selectedColumns, default_region: phoneRegion, format_type: phoneFormat };
      case "split_column":
        return { column: selectedColumns[0] || headers[0], delimiter: splitDelimiter };
      case "merge_columns":
        return { columns: selectedColumns, new_column_name: mergeNewName, separator: mergeSeparator };
      case "impute_missing":
        return { columns: selectedColumns, strategy: imputeStrategy, fill_value: imputeFillValue };
      case "filter_rows":
        return { column: selectedColumns[0] || headers[0], operator: filterOperator, value: filterValue };
      default:
        return {};
    }
  };

  const handlePreview = async () => {
    setErrorMsg(null);
    if (activeOp === "detect_outliers") {
      setIsPreviewing(true);
      try {
        const res = await apiClient.detectOutliers({
          workbook_id: workbookId,
          sheet_name: sheetName,
          columns: selectedColumns,
          method: "iqr",
          threshold: 1.5,
        });
        setOutlierResults(res);
        setPreviewData(null);
      } catch (err: unknown) {
        setErrorMsg(err instanceof Error ? err.message : "Outlier detection failed.");
      } finally {
        setIsPreviewing(false);
      }
      return;
    }

    setIsPreviewing(true);
    try {
      const res = await apiClient.previewCleaning({
        headers,
        rows: sampleRows.slice(0, 15),
        operation: activeOp as CleaningOperationType,
        params: getParams(),
      });
      setPreviewData(res);
      setOutlierResults(null);
    } catch (err: unknown) {
      setErrorMsg(err instanceof Error ? err.message : "Dry run preview failed.");
    } finally {
      setIsPreviewing(false);
    }
  };

  const handleApply = async () => {
    if (activeOp === "detect_outliers") return;
    setIsApplying(true);
    setErrorMsg(null);
    try {
      await apiClient.applyCleaning({
        workbook_id: workbookId,
        sheet_name: sheetName,
        operation: activeOp as CleaningOperationType,
        params: getParams(),
      });
      onApplied();
      onClose();
    } catch (err: unknown) {
      setErrorMsg(err instanceof Error ? err.message : "Failed to apply transformation.");
    } finally {
      setIsApplying(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 backdrop-blur-sm p-4 animate-fade-in">
      <div className="glass-card bg-surface-900/95 border border-surface-700/80 rounded-2xl w-full max-w-4xl max-h-[90vh] flex flex-col overflow-hidden shadow-2xl">
        {/* Header */}
        <div className="flex items-center justify-between px-6 py-4 border-b border-surface-800 shrink-0">
          <div className="flex items-center gap-3">
            <div className="w-8 h-8 rounded-xl bg-brand-500/20 text-brand-400 border border-brand-500/30 flex items-center justify-center shadow-glow">
              <Sparkles size={17} />
            </div>
            <div>
              <h3 className="text-sm font-semibold text-gray-100">Data Cleaning & Transformation</h3>
              <p className="text-[11px] text-surface-400">Sheet: {sheetName}</p>
            </div>
          </div>
          <button
            onClick={onClose}
            className="p-1.5 rounded-lg text-surface-400 hover:text-gray-200 hover:bg-surface-800 transition-colors"
          >
            <X size={18} />
          </button>
        </div>

        {/* Body Split */}
        <div className="flex-1 flex overflow-hidden">
          {/* Sidebar Operations */}
          <div className="w-64 border-r border-surface-800 overflow-y-auto p-3 space-y-1 shrink-0 bg-surface-950/40">
            <span className="text-[10px] uppercase tracking-wider font-semibold text-surface-500 px-2.5 py-1 block">
              Transformation Tools
            </span>
            {OPERATIONS.map((op) => {
              const Icon = op.icon;
              const isSelected = activeOp === op.id;
              return (
                <button
                  key={op.id}
                  onClick={() => {
                    setActiveOp(op.id);
                    setPreviewData(null);
                    setOutlierResults(null);
                  }}
                  className={`w-full text-left px-3 py-2 rounded-xl transition-all flex items-start gap-2.5 ${
                    isSelected
                      ? "bg-surface-800 border border-surface-700 shadow-sm"
                      : "hover:bg-surface-800/40 text-surface-400 hover:text-gray-200"
                  }`}
                >
                  <div className={`p-1.5 rounded-lg border shrink-0 mt-0.5 ${op.color}`}>
                    <Icon size={14} />
                  </div>
                  <div className="min-w-0">
                    <p className={`text-xs font-semibold truncate ${isSelected ? "text-gray-100" : ""}`}>
                      {op.label}
                    </p>
                    <p className="text-[10px] text-surface-500 truncate leading-tight mt-0.5">
                      {op.description}
                    </p>
                  </div>
                </button>
              );
            })}
          </div>

          {/* Configuration & Preview Area */}
          <div className="flex-1 overflow-y-auto p-6 space-y-5">
            {errorMsg && (
              <div className="p-3 rounded-xl bg-red-500/10 border border-red-500/30 text-red-400 text-xs flex items-center gap-2 animate-fade-in">
                <AlertCircle size={14} className="shrink-0" />
                <span>{errorMsg}</span>
              </div>
            )}

            {/* Target Column Selection */}
            <div>
              <label className="block text-xs font-semibold text-gray-200 mb-2">
                Select Target Column(s)
              </label>
              <div className="flex flex-wrap gap-1.5">
                {headers.map((col) => {
                  const isChecked = selectedColumns.includes(col);
                  const isSingleColOp = ["deduplicate_fuzzy", "split_column", "filter_rows"].includes(activeOp);

                  return (
                    <button
                      key={col}
                      onClick={() => (isSingleColOp ? selectSingleColumn(col) : toggleColumn(col))}
                      className={`px-3 py-1 rounded-lg text-xs font-mono transition-all flex items-center gap-1.5 border ${
                        isChecked
                          ? "bg-brand-500/20 text-brand-400 border-brand-500/40 shadow-sm"
                          : "bg-surface-800/60 text-surface-400 border-surface-700 hover:bg-surface-800 hover:text-gray-200"
                      }`}
                    >
                      {isChecked && <Check size={12} />}
                      <span>{col}</span>
                    </button>
                  );
                })}
              </div>
            </div>

            {/* Dynamic Operation Parameters */}
            <div className="glass-card p-4 rounded-xl border border-surface-800 bg-surface-950/50 space-y-4">
              <h4 className="text-xs font-semibold text-gray-300">Operation Configuration</h4>

              {activeOp === "change_case" && (
                <div>
                  <label className="block text-[11px] text-surface-400 mb-1.5">Desired Text Casing</label>
                  <div className="grid grid-cols-3 gap-2">
                    {(["title", "upper", "lower", "sentence", "snake", "camel"] as const).map((c) => (
                      <button
                        key={c}
                        onClick={() => setCaseType(c)}
                        className={`px-3 py-1.5 rounded-lg text-xs border capitalize font-mono text-center transition-all ${
                          caseType === c
                            ? "bg-brand-500/20 text-brand-400 border-brand-500/40"
                            : "bg-surface-800/40 text-surface-400 border-surface-700 hover:text-gray-200"
                        }`}
                      >
                        {c}
                      </button>
                    ))}
                  </div>
                </div>
              )}

              {activeOp === "deduplicate_fuzzy" && (
                <div>
                  <div className="flex justify-between text-xs mb-1.5">
                    <span className="text-surface-400">Similarity Threshold</span>
                    <span className="text-brand-400 font-mono font-semibold">{fuzzyThreshold}%</span>
                  </div>
                  <input
                    type="range"
                    min={50}
                    max={99}
                    value={fuzzyThreshold}
                    onChange={(e) => setFuzzyThreshold(Number(e.target.value))}
                    className="w-full accent-brand-500 cursor-pointer"
                  />
                  <p className="text-[10px] text-surface-500 mt-1">
                    Higher threshold (e.g. 85%) requires closer string matching. Lower (60%) merges broader variations.
                  </p>
                </div>
              )}

              {activeOp === "standardize_dates" && (
                <div>
                  <label className="block text-[11px] text-surface-400 mb-1.5">Target Date Format</label>
                  <select
                    value={targetDateFormat}
                    onChange={(e) => setTargetDateFormat(e.target.value)}
                    className="input-field text-xs py-2 w-full font-mono"
                  >
                    <option value="%Y-%m-%d">YYYY-MM-DD (ISO 8601, Standard)</option>
                    <option value="%m/%d/%Y">MM/DD/YYYY (US Format)</option>
                    <option value="%d/%m/%Y">DD/MM/YYYY (UK / EU Format)</option>
                    <option value="%B %d, %Y">Month DD, YYYY</option>
                  </select>
                </div>
              )}

              {activeOp === "standardize_phone_numbers" && (
                <div className="grid grid-cols-2 gap-3">
                  <div>
                    <label className="block text-[11px] text-surface-400 mb-1.5">Formatting Standard</label>
                    <select
                      value={phoneFormat}
                      onChange={(e) => setPhoneFormat(e.target.value as any)}
                      className="input-field text-xs py-2 w-full"
                    >
                      <option value="E164">E.164 (+14155551234)</option>
                      <option value="NATIONAL">National ((415) 555-1234)</option>
                      <option value="INTERNATIONAL">International (+1 415-555-1234)</option>
                    </select>
                  </div>
                  <div>
                    <label className="block text-[11px] text-surface-400 mb-1.5">Fallback Region</label>
                    <input
                      type="text"
                      value={phoneRegion}
                      onChange={(e) => setPhoneRegion(e.target.value.toUpperCase())}
                      placeholder="US, GB, CA"
                      maxLength={2}
                      className="input-field text-xs py-2 w-full uppercase font-mono"
                    />
                  </div>
                </div>
              )}

              {activeOp === "split_column" && (
                <div>
                  <label className="block text-[11px] text-surface-400 mb-1.5">Delimiter</label>
                  <input
                    type="text"
                    value={splitDelimiter}
                    onChange={(e) => setSplitDelimiter(e.target.value)}
                    placeholder="e.g. , or space"
                    className="input-field text-xs py-2 w-full font-mono"
                  />
                </div>
              )}

              {activeOp === "merge_columns" && (
                <div className="grid grid-cols-2 gap-3">
                  <div>
                    <label className="block text-[11px] text-surface-400 mb-1.5">New Column Name</label>
                    <input
                      type="text"
                      value={mergeNewName}
                      onChange={(e) => setMergeNewName(e.target.value)}
                      className="input-field text-xs py-2 w-full font-mono"
                    />
                  </div>
                  <div>
                    <label className="block text-[11px] text-surface-400 mb-1.5">Separator</label>
                    <input
                      type="text"
                      value={mergeSeparator}
                      onChange={(e) => setMergeSeparator(e.target.value)}
                      placeholder="Space, comma, hyphen"
                      className="input-field text-xs py-2 w-full font-mono"
                    />
                  </div>
                </div>
              )}

              {activeOp === "impute_missing" && (
                <div className="grid grid-cols-2 gap-3">
                  <div>
                    <label className="block text-[11px] text-surface-400 mb-1.5">Imputation Strategy</label>
                    <select
                      value={imputeStrategy}
                      onChange={(e) => setImputeStrategy(e.target.value as any)}
                      className="input-field text-xs py-2 w-full"
                    >
                      <option value="constant">Constant Value</option>
                      <option value="mean">Mean (Average)</option>
                      <option value="median">Median</option>
                      <option value="mode">Mode (Most Common)</option>
                      <option value="forward">Forward Fill</option>
                    </select>
                  </div>
                  {imputeStrategy === "constant" && (
                    <div>
                      <label className="block text-[11px] text-surface-400 mb-1.5">Fill Value</label>
                      <input
                        type="text"
                        value={imputeFillValue}
                        onChange={(e) => setImputeFillValue(e.target.value)}
                        className="input-field text-xs py-2 w-full"
                      />
                    </div>
                  )}
                </div>
              )}

              {activeOp === "filter_rows" && (
                <div className="grid grid-cols-2 gap-3">
                  <div>
                    <label className="block text-[11px] text-surface-400 mb-1.5">Comparison Condition</label>
                    <select
                      value={filterOperator}
                      onChange={(e) => setFilterOperator(e.target.value)}
                      className="input-field text-xs py-2 w-full"
                    >
                      <option value="is_null">Is Empty / Null</option>
                      <option value="is_not_null">Is Not Empty</option>
                      <option value="contains">Contains Text</option>
                      <option value="==">Equals (==)</option>
                      <option value="!=">Not Equals (!=)</option>
                      <option value="<">Less Than (&lt;)</option>
                      <option value=">">Greater Than (&gt;)</option>
                    </select>
                  </div>
                  {!["is_null", "is_not_null"].includes(filterOperator) && (
                    <div>
                      <label className="block text-[11px] text-surface-400 mb-1.5">Value</label>
                      <input
                        type="text"
                        value={filterValue}
                        onChange={(e) => setFilterValue(e.target.value)}
                        className="input-field text-xs py-2 w-full"
                      />
                    </div>
                  )}
                </div>
              )}
            </div>

            {/* Dry-Run Preview Table */}
            {previewData && (
              <div className="space-y-2 animate-fade-in">
                <div className="flex items-center justify-between text-xs">
                  <span className="font-semibold text-gray-200 flex items-center gap-1.5">
                    <Eye size={13} className="text-brand-400" /> Transformation Preview ({previewData.total_rows} rows)
                  </span>
                  <span className="text-[10px] text-surface-400">Sample of first 15 rows</span>
                </div>
                <div className="overflow-x-auto max-h-48 border border-surface-800 rounded-lg">
                  <table className="w-full text-xs text-left border-collapse">
                    <thead>
                      <tr className="bg-surface-800/80 text-surface-300 border-b border-surface-700">
                        {previewData.headers.map((h, i) => (
                          <th key={i} className="py-2 px-3 font-mono text-gray-200 border-r border-surface-700/60">
                            {h}
                          </th>
                        ))}
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-surface-800">
                      {previewData.rows.map((r, ri) => (
                        <tr key={ri} className="hover:bg-surface-800/30">
                          {r.map((c, ci) => (
                            <td key={ci} className="py-1.5 px-3 font-mono text-surface-300 border-r border-surface-800 truncate max-w-[150px]">
                              {c !== null && c !== undefined ? String(c) : ""}
                            </td>
                          ))}
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            )}

            {/* Outliers Result */}
            {outlierResults && (
              <div className="space-y-2 animate-fade-in">
                <h4 className="text-xs font-semibold text-gray-200">Outlier Analysis Results</h4>
                <div className="grid grid-cols-1 gap-2">
                  {Object.entries(outlierResults.outliers).map(([col, res]) => (
                    <div key={col} className="glass-card p-3 rounded-xl border border-surface-800 text-xs">
                      <div className="flex justify-between font-mono font-semibold text-gray-200 mb-1">
                        <span>{col}</span>
                        <span className="text-rose-400">{res.outlier_count} anomaly value(s)</span>
                      </div>
                      {res.outlier_count > 0 ? (
                        <div className="flex flex-wrap gap-1 mt-2">
                          {res.values.map((v, vi) => (
                            <span key={vi} className="px-2 py-0.5 rounded-full bg-rose-500/15 text-rose-400 border border-rose-500/30 font-mono text-[11px]">
                              {v} (Row #{res.row_indices[vi] + 1})
                            </span>
                          ))}
                        </div>
                      ) : (
                        <p className="text-[11px] text-surface-400 mt-1">No statistical outliers detected.</p>
                      )}
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        </div>

        {/* Footer Controls */}
        <div className="flex items-center justify-between px-6 py-3.5 border-t border-surface-800 bg-surface-950/60 shrink-0">
          <button
            onClick={handlePreview}
            disabled={isPreviewing || isApplying}
            className="btn-secondary text-xs px-4 py-2 flex items-center gap-1.5"
          >
            {isPreviewing ? <Loader2 size={13} className="animate-spin" /> : <Eye size={13} />}
            <span>Preview Transformation</span>
          </button>

          <div className="flex items-center gap-2">
            <button onClick={onClose} className="btn-ghost text-xs px-4 py-2 text-surface-400 hover:text-gray-200">
              Cancel
            </button>
            {activeOp !== "detect_outliers" && (
              <button
                onClick={handleApply}
                disabled={isApplying || isPreviewing}
                className="btn-primary text-xs px-5 py-2 flex items-center gap-1.5 bg-brand-600 hover:bg-brand-500"
              >
                {isApplying ? (
                  <>
                    <Loader2 size={13} className="animate-spin" /> Applying...
                  </>
                ) : (
                  <>
                    <Check size={13} /> Apply to Sheet
                  </>
                )}
              </button>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
