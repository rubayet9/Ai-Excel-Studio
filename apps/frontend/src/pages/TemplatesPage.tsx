import { useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import {
  FileText,
  DollarSign,
  Receipt,
  Users,
  CheckSquare,
  Boxes,
  PieChart,
  Sparkles,
  ArrowRight,
  Loader2,
  Check,
  Search,
  SlidersHorizontal,
  FileSpreadsheet,
  Zap,
  Info,
} from "lucide-react";
import type { TemplateInfo } from "@shared-types";
import { apiClient } from "../services/api";

const CATEGORIES = ["All", "Finance", "Sales", "Project Management", "Operations"];

const ICON_MAP: Record<string, React.ComponentType<{ size?: number; className?: string }>> = {
  DollarSign,
  Receipt,
  Users,
  CheckSquare,
  Boxes,
  PieChart,
};

export function TemplatesPage() {
  const navigate = useNavigate();

  const [templates, setTemplates] = useState<TemplateInfo[]>([]);
  const [selectedCategory, setSelectedCategory] = useState("All");
  const [searchQuery, setSearchQuery] = useState("");
  const [isLoading, setIsLoading] = useState(true);

  // Instantiate Modal State
  const [activeTemplate, setActiveTemplate] = useState<TemplateInfo | null>(null);
  const [previewTemplate, setPreviewTemplate] = useState<TemplateInfo | null>(null);
  const [customWbName, setCustomWbName] = useState("");
  const [customSheetName, setCustomSheetName] = useState("");
  const [isInstantiating, setIsInstantiating] = useState(false);
  const [createdWbId, setCreatedWbId] = useState<number | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  useEffect(() => {
    const fetchTemplates = async () => {
      setIsLoading(true);
      try {
        const res = await apiClient.listTemplates();
        setTemplates(res.templates);
      } catch (err) {
        console.error("Failed to fetch templates", err);
      } finally {
        setIsLoading(false);
      }
    };
    fetchTemplates();
  }, []);

  const filteredTemplates = templates.filter((t) => {
    const matchesCat = selectedCategory === "All" || t.category === selectedCategory;
    const matchesSearch =
      t.name.toLowerCase().includes(searchQuery.toLowerCase()) ||
      t.description.toLowerCase().includes(searchQuery.toLowerCase());
    return matchesCat && matchesSearch;
  });

  const handleOpenInstantiate = (t: TemplateInfo) => {
    setActiveTemplate(t);
    setCustomWbName(t.name.replace(/[^a-zA-Z0-9_-]/g, "_"));
    setCustomSheetName(t.sheet_name);
    setCreatedWbId(null);
    setErrorMsg(null);
  };

  const handleInstantiate = async () => {
    if (!activeTemplate) return;
    setIsInstantiating(true);
    setErrorMsg(null);

    try {
      const res = await apiClient.instantiateTemplate(activeTemplate.id, {
        project_id: 1,
        workbook_name: customWbName,
        sheet_name: customSheetName,
      });
      setCreatedWbId(res.workbook_id);
    } catch (err: unknown) {
      setErrorMsg(err instanceof Error ? err.message : "Failed to instantiate template.");
    } finally {
      setIsInstantiating(false);
    }
  };

  return (
    <div className="flex-1 flex flex-col h-full bg-surface-950 text-gray-100 overflow-hidden">
      {/* Top Header */}
      <div className="px-6 py-4 border-b border-surface-800 bg-surface-900/60 backdrop-blur-md flex items-center justify-between shrink-0">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-2xl bg-gradient-to-br from-indigo-500/20 to-purple-500/10 border border-indigo-500/30 flex items-center justify-center shadow-glow text-indigo-400">
            <FileText size={20} />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <h1 className="text-base font-bold text-gray-100">Template Library & Presets</h1>
              <span className="px-2 py-0.5 rounded-full text-[10px] font-semibold bg-indigo-500/10 text-indigo-400 border border-indigo-500/20">
                Formula-Driven
              </span>
            </div>
            <p className="text-xs text-surface-400">
              Instantiate production-ready corporate spreadsheets with auto-calculating formulas and professional layouts
            </p>
          </div>
        </div>

        <div className="flex items-center gap-2 bg-surface-800/80 px-3 py-1.5 rounded-xl border border-surface-700/60 text-xs">
          <Zap size={14} className="text-amber-400" />
          <span className="text-[11px] text-surface-300 font-medium">
            <strong className="text-gray-100 font-mono">{templates.length}</strong> Built-in Models
          </span>
        </div>
      </div>

      {/* Main Content Area */}
      <div className="flex-1 overflow-y-auto p-6 space-y-6">
        {/* Controls Bar: Category Pills & Search */}
        <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4">
          {/* Category Tabs */}
          <div className="flex flex-wrap items-center gap-1.5 bg-surface-900/80 p-1.5 rounded-xl border border-surface-800">
            {CATEGORIES.map((cat) => {
              const count =
                cat === "All"
                  ? templates.length
                  : templates.filter((t) => t.category === cat).length;
              return (
                <button
                  key={cat}
                  onClick={() => setSelectedCategory(cat)}
                  className={`px-3 py-1.5 rounded-lg text-xs font-semibold transition-all flex items-center gap-1.5 ${
                    selectedCategory === cat
                      ? "bg-indigo-600 text-white shadow-md"
                      : "text-surface-400 hover:text-gray-200 hover:bg-surface-800"
                  }`}
                >
                  <span>{cat}</span>
                  <span
                    className={`px-1.5 py-0.2 rounded-full text-[10px] font-mono ${
                      selectedCategory === cat ? "bg-indigo-700 text-white" : "bg-surface-800 text-surface-400"
                    }`}
                  >
                    {count}
                  </span>
                </button>
              );
            })}
          </div>

          {/* Search Box */}
          <div className="relative w-full sm:w-64">
            <Search
              size={14}
              className="absolute left-3 top-1/2 -translate-y-1/2 text-surface-400 pointer-events-none"
            />
            <input
              type="text"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Search templates & formulas..."
              className="input-field pl-9 pr-3 py-1.5 w-full text-xs font-medium placeholder:text-surface-500"
            />
          </div>
        </div>

        {/* Templates Grid */}
        {isLoading ? (
          <div className="flex items-center justify-center py-20">
            <Loader2 size={32} className="animate-spin text-indigo-500" />
          </div>
        ) : filteredTemplates.length > 0 ? (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5 animate-fade-in">
            {filteredTemplates.map((template) => {
              const IconComp = ICON_MAP[template.icon] || FileSpreadsheet;
              return (
                <div
                  key={template.id}
                  className="glass-card bg-surface-900/40 border border-surface-800 hover:border-indigo-500/40 rounded-2xl p-5 flex flex-col justify-between space-y-4 hover:shadow-2xl transition-all group"
                >
                  <div className="space-y-3">
                    {/* Top Tag & Icon */}
                    <div className="flex items-center justify-between">
                      <div className="w-10 h-10 rounded-xl bg-indigo-500/10 border border-indigo-500/20 text-indigo-400 flex items-center justify-center group-hover:scale-105 group-hover:bg-indigo-500/20 transition-all shadow-glow">
                        <IconComp size={20} />
                      </div>
                      <span className="px-2.5 py-0.5 rounded-full text-[10px] font-semibold bg-surface-800 border border-surface-700 text-surface-300">
                        {template.category}
                      </span>
                    </div>

                    {/* Title & Description */}
                    <div>
                      <h3 className="text-sm font-bold text-gray-100 group-hover:text-indigo-300 transition-colors">
                        {template.name}
                      </h3>
                      <p className="text-xs text-surface-400 mt-1 leading-relaxed line-clamp-2">
                        {template.description}
                      </p>
                    </div>

                    {/* Formulas Highlights */}
                    <div className="space-y-1.5 pt-1">
                      <span className="text-[10px] font-semibold text-surface-500 uppercase tracking-wider block">
                        Embedded Formulas
                      </span>
                      <div className="flex flex-wrap gap-1">
                        {template.key_formulas.map((formula, idx) => (
                          <span
                            key={idx}
                            className="px-2 py-0.5 rounded-md bg-surface-800/80 border border-surface-700/60 text-[10px] font-mono text-emerald-400"
                          >
                            {formula}
                          </span>
                        ))}
                      </div>
                    </div>

                    {/* Features Tags */}
                    <div className="flex flex-wrap gap-1.5 pt-1">
                      {template.features.map((feat, idx) => (
                        <span
                          key={idx}
                          className="px-2 py-0.5 rounded-full bg-indigo-500/5 text-indigo-400 text-[10px] border border-indigo-500/15 font-medium"
                        >
                          ✓ {feat}
                        </span>
                      ))}
                    </div>
                  </div>

                  {/* Actions */}
                  <div className="pt-2 border-t border-surface-800/80 flex items-center justify-between gap-2">
                    <button
                      type="button"
                      onClick={() => setPreviewTemplate(template)}
                      className="btn-ghost text-xs px-3 py-1.5 text-surface-400 hover:text-gray-200 flex items-center gap-1.5"
                    >
                      <Info size={13} />
                      <span>Details</span>
                    </button>

                    <button
                      type="button"
                      onClick={() => handleOpenInstantiate(template)}
                      className="btn-primary text-xs px-4 py-1.5 flex items-center gap-1.5 bg-indigo-600 hover:bg-indigo-500 shadow-md group-hover:shadow-indigo-500/20"
                    >
                      <span>Use Template</span>
                      <ArrowRight size={13} className="group-hover:translate-x-0.5 transition-transform" />
                    </button>
                  </div>
                </div>
              );
            })}
          </div>
        ) : (
          <div className="p-12 text-center border border-surface-800/80 rounded-2xl bg-surface-900/20 max-w-md mx-auto">
            <SlidersHorizontal size={24} className="text-surface-500 mx-auto mb-2" />
            <p className="text-sm font-semibold text-gray-300">No matching templates</p>
            <p className="text-xs text-surface-400 mt-1">Try adjusting your search query or category filter.</p>
          </div>
        )}
      </div>

      {/* Details Preview Modal */}
      {previewTemplate && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 backdrop-blur-sm p-4 animate-fade-in">
          <div className="glass-card bg-surface-900 border border-surface-700 rounded-2xl w-full max-w-lg p-6 space-y-5 shadow-2xl">
            <div className="flex items-center justify-between border-b border-surface-800 pb-3">
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 rounded-xl bg-indigo-500/20 text-indigo-400 flex items-center justify-center">
                  <FileSpreadsheet size={20} />
                </div>
                <div>
                  <h3 className="text-sm font-bold text-gray-100">{previewTemplate.name}</h3>
                  <span className="text-[11px] text-indigo-400 font-semibold">{previewTemplate.category}</span>
                </div>
              </div>
              <button
                onClick={() => setPreviewTemplate(null)}
                className="p-1 rounded-lg text-surface-400 hover:text-gray-200"
              >
                ✕
              </button>
            </div>

            <div className="space-y-4 text-xs">
              <div>
                <h4 className="font-semibold text-gray-200 mb-1">Description</h4>
                <p className="text-surface-400 leading-relaxed">{previewTemplate.description}</p>
              </div>

              <div>
                <h4 className="font-semibold text-gray-200 mb-1.5">Key Formulas & Automation</h4>
                <ul className="space-y-1">
                  {previewTemplate.key_formulas.map((f, i) => (
                    <li key={i} className="font-mono text-emerald-400 bg-surface-800/80 px-2.5 py-1 rounded-md">
                      {f}
                    </li>
                  ))}
                </ul>
              </div>

              <div>
                <h4 className="font-semibold text-gray-200 mb-1.5">Built-in Features</h4>
                <div className="grid grid-cols-2 gap-2">
                  {previewTemplate.features.map((feat, i) => (
                    <div key={i} className="flex items-center gap-1.5 text-surface-300">
                      <Check size={13} className="text-indigo-400" />
                      <span>{feat}</span>
                    </div>
                  ))}
                </div>
              </div>
            </div>

            <div className="flex items-center justify-end gap-2 pt-3 border-t border-surface-800">
              <button
                onClick={() => setPreviewTemplate(null)}
                className="btn-ghost text-xs px-4 py-2 text-surface-400 hover:text-gray-200"
              >
                Close
              </button>
              <button
                onClick={() => {
                  const t = previewTemplate;
                  setPreviewTemplate(null);
                  handleOpenInstantiate(t);
                }}
                className="btn-primary text-xs px-5 py-2 flex items-center gap-2 bg-indigo-600 hover:bg-indigo-500"
              >
                <Sparkles size={14} />
                <span>Instantiate Workbook</span>
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Instantiate Modal */}
      {activeTemplate && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 backdrop-blur-sm p-4 animate-fade-in">
          <div className="glass-card bg-surface-900 border border-surface-700 rounded-2xl w-full max-w-md p-6 space-y-5 shadow-2xl">
            <div className="flex items-center justify-between border-b border-surface-800 pb-3">
              <div className="flex items-center gap-2.5">
                <div className="w-8 h-8 rounded-xl bg-indigo-500/20 text-indigo-400 flex items-center justify-center">
                  <FileSpreadsheet size={18} />
                </div>
                <div>
                  <h3 className="text-sm font-semibold text-gray-100">Create from Template</h3>
                  <p className="text-[11px] text-surface-400">{activeTemplate.name}</p>
                </div>
              </div>
              <button
                onClick={() => {
                  setActiveTemplate(null);
                  setCreatedWbId(null);
                }}
                className="p-1 rounded-lg text-surface-400 hover:text-gray-200"
              >
                ✕
              </button>
            </div>

            {createdWbId ? (
              <div className="space-y-4 text-center py-4 animate-fade-in">
                <div className="w-12 h-12 rounded-full bg-emerald-500/20 text-emerald-400 border border-emerald-500/30 flex items-center justify-center mx-auto shadow-glow">
                  <Check size={24} strokeWidth={3} />
                </div>
                <div>
                  <h4 className="text-sm font-bold text-gray-100">Workbook Ready!</h4>
                  <p className="text-xs text-surface-400 mt-1">
                    Created <strong className="text-gray-200 font-mono">{customWbName}.xlsx</strong> with formatted formulas and corporate styling.
                  </p>
                </div>
                <div className="flex items-center justify-center gap-2 pt-2">
                  <button
                    onClick={() => {
                      setActiveTemplate(null);
                      setCreatedWbId(null);
                    }}
                    className="btn-ghost text-xs px-4 py-2 text-surface-400 hover:text-gray-200"
                  >
                    Close
                  </button>
                  <button
                    onClick={() => navigate(`/spreadsheet/${createdWbId}`)}
                    className="btn-primary text-xs px-5 py-2 flex items-center gap-2 bg-indigo-600 hover:bg-indigo-500"
                  >
                    <FileSpreadsheet size={14} /> Open in Spreadsheet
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

                <div>
                  <label className="block text-[11px] font-medium text-surface-400 mb-1">
                    Workbook File Name
                  </label>
                  <input
                    type="text"
                    value={customWbName}
                    onChange={(e) => setCustomWbName(e.target.value)}
                    placeholder="e.g. Q3_Income_Statement"
                    className="input-field text-xs py-2 w-full font-mono"
                  />
                </div>

                <div>
                  <label className="block text-[11px] font-medium text-surface-400 mb-1">
                    Sheet Tab Name
                  </label>
                  <input
                    type="text"
                    value={customSheetName}
                    onChange={(e) => setCustomSheetName(e.target.value)}
                    placeholder="e.g. P&L Statement"
                    className="input-field text-xs py-2 w-full font-mono"
                  />
                </div>

                {/* Summary Info */}
                <div className="p-3 rounded-xl bg-surface-800/60 border border-surface-700/60 text-xs text-surface-400 flex items-center gap-2.5">
                  <Sparkles size={16} className="text-indigo-400 shrink-0" />
                  <span>
                    Will generate formulas, number formats, auto-fit columns, and corporate navy headers.
                  </span>
                </div>

                {/* Buttons */}
                <div className="flex items-center justify-end gap-2 pt-2">
                  <button
                    type="button"
                    onClick={() => setActiveTemplate(null)}
                    className="btn-ghost text-xs px-4 py-2 text-surface-400 hover:text-gray-200"
                  >
                    Cancel
                  </button>
                  <button
                    type="button"
                    onClick={handleInstantiate}
                    disabled={isInstantiating || !customWbName.trim()}
                    className="btn-primary text-xs px-5 py-2 flex items-center gap-2 bg-indigo-600 hover:bg-indigo-500 shadow-md"
                  >
                    {isInstantiating ? <Loader2 size={14} className="animate-spin" /> : <Sparkles size={14} />}
                    <span>Create Spreadsheet</span>
                  </button>
                </div>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
