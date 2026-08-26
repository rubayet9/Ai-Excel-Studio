import { useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import {
  MapPin,
  Search,
  Building2,
  Phone,
  Globe,
  ExternalLink,
  Star,
  Download,
  Loader2,
  Check,
  Sparkles,
  AlertCircle,
  FileSpreadsheet,
  Plus,
  SlidersHorizontal,
} from "lucide-react";
import type { PlaceItem, WorkbookInfo } from "@shared-types";
import { apiClient } from "../services/api";

const QUICK_CATEGORIES = [
  { label: "☕ Cafes & Bakeries", type: "cafe", query: "Coffee shops" },
  { label: "🏥 Dentists & Clinics", type: "dentist", query: "Dentists" },
  { label: "🍕 Restaurants", type: "restaurant", query: "Restaurants" },
  { label: "⚖️ Legal & Law Firms", type: "lawyer", query: "Law firms" },
  { label: "🔧 Home Contractors", type: "plumber", query: "Plumbers and contractors" },
  { label: "💻 Tech Companies", type: "software_company", query: "Software companies" },
  { label: "🏋️ Gyms & Fitness", type: "gym", query: "Gyms and fitness centers" },
];

export function PlacesPage() {
  const navigate = useNavigate();

  // Search Form State
  const [query, setQuery] = useState("Dentists in Austin, TX");
  const [selectedType, setSelectedType] = useState<string | null>(null);
  const [maxResults, setMaxResults] = useState(20);
  const [showFilters, setShowFilters] = useState(false);

  // Search Results
  const [places, setPlaces] = useState<PlaceItem[]>([]);
  const [selectedIndices, setSelectedIndices] = useState<number[]>([]);
  const [isSearching, setIsSearching] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [isConfigured, setIsConfigured] = useState(true);

  // Export Modal State
  const [exportModalOpen, setExportModalOpen] = useState(false);
  const [exportMode, setExportMode] = useState<"new" | "existing">("new");
  const [newWbName, setNewWbName] = useState("Google_Places_Leads");
  const [targetSheetName, setTargetSheetName] = useState("Leads");
  const [selectedWbId, setSelectedWbId] = useState<number | null>(null);
  const [projectWorkbooks, setProjectWorkbooks] = useState<WorkbookInfo[]>([]);
  const [isExporting, setIsExporting] = useState(false);
  const [exportSuccessWbId, setExportSuccessWbId] = useState<number | null>(null);

  // Check config and load project workbooks on mount
  useEffect(() => {
    const init = async () => {
      try {
        const config = await apiClient.getPlacesConfig();
        setIsConfigured(config.is_configured);
        const wbs = await apiClient.listProjectWorkbooks(1);
        setProjectWorkbooks(wbs);
        if (wbs.length > 0) {
          setSelectedWbId(wbs[0].id);
        }
      } catch (err) {
        console.error("Failed to load places config", err);
      }
    };
    init();
  }, []);

  const handleSearch = async (e?: React.FormEvent) => {
    if (e) e.preventDefault();
    if (!query.trim()) return;

    setIsSearching(true);
    setErrorMsg(null);
    setSelectedIndices([]);

    try {
      const res = await apiClient.searchPlaces({
        query: query.trim(),
        max_results: maxResults,
        included_type: selectedType || undefined,
      });

      setPlaces(res.places);
      // Select all by default
      setSelectedIndices(res.places.map((_, i) => i));
    } catch (err: unknown) {
      setErrorMsg(err instanceof Error ? err.message : "Places search failed.");
    } finally {
      setIsSearching(false);
    }
  };

  const handleQuickCategory = (cat: (typeof QUICK_CATEGORIES)[0]) => {
    setSelectedType(cat.type);
    setQuery(`${cat.query} in Austin, TX`);
  };

  const toggleSelectAll = () => {
    if (selectedIndices.length === places.length) {
      setSelectedIndices([]);
    } else {
      setSelectedIndices(places.map((_, i) => i));
    }
  };

  const togglePlace = (idx: number) => {
    if (selectedIndices.includes(idx)) {
      setSelectedIndices(selectedIndices.filter((i) => i !== idx));
    } else {
      setSelectedIndices([...selectedIndices, idx]);
    }
  };

  const handleExport = async () => {
    const selectedPlaces = selectedIndices.map((i) => places[i]);
    if (selectedPlaces.length === 0) return;

    setIsExporting(true);
    setErrorMsg(null);

    try {
      const res = await apiClient.exportPlacesToWorkbook({
        project_id: 1,
        workbook_id: exportMode === "existing" ? selectedWbId || undefined : undefined,
        workbook_name: newWbName,
        sheet_name: targetSheetName,
        places: selectedPlaces,
      });

      setExportSuccessWbId(res.workbook_id);
    } catch (err: unknown) {
      setErrorMsg(err instanceof Error ? err.message : "Export to workbook failed.");
    } finally {
      setIsExporting(false);
    }
  };

  return (
    <div className="flex-1 flex flex-col h-full bg-surface-950 text-gray-100 overflow-hidden">
      {/* Top Header */}
      <div className="px-6 py-4 border-b border-surface-800 bg-surface-900/60 backdrop-blur-md flex items-center justify-between shrink-0">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-2xl bg-gradient-to-br from-emerald-500/20 to-teal-500/10 border border-emerald-500/30 flex items-center justify-center shadow-glow text-emerald-400">
            <MapPin size={20} />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <h1 className="text-base font-bold text-gray-100">Google Places Lead Discovery</h1>
              <span className="px-2 py-0.5 rounded-full text-[10px] font-semibold bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">
                Live Places (New) API
              </span>
            </div>
            <p className="text-xs text-surface-400">
              Discover verified businesses, enrichment leads, and export directly to styled Excel sheets
            </p>
          </div>
        </div>

        {/* Google Attribution Badge */}
        <div className="flex items-center gap-2 bg-surface-800/80 px-3 py-1.5 rounded-xl border border-surface-700/60 text-xs">
          <span className="text-[11px] text-surface-400 font-medium">Powered by</span>
          <span className="font-semibold text-gray-200 tracking-wide font-sans flex items-center gap-1">
            <span className="text-[#4285F4]">G</span>
            <span className="text-[#EA4335]">o</span>
            <span className="text-[#FBBC05]">o</span>
            <span className="text-[#4285F4]">g</span>
            <span className="text-[#34A853]">l</span>
            <span className="text-[#EA4335]">e</span>
          </span>
        </div>
      </div>

      {/* Main Container */}
      <div className="flex-1 overflow-y-auto p-6 space-y-6">
        {!isConfigured && (
          <div className="p-4 rounded-xl bg-amber-500/10 border border-amber-500/30 text-amber-300 text-xs flex items-start gap-3">
            <AlertCircle size={18} className="shrink-0 mt-0.5" />
            <div>
              <p className="font-semibold">Google Places API Key Required</p>
              <p className="text-surface-400 mt-0.5">
                Please add your Google Maps / Gemini API Key in Settings or environment variables to enable live Google Places searching.
              </p>
            </div>
          </div>
        )}

        {/* Search Bar Card */}
        <div className="glass-card p-5 rounded-2xl border border-surface-800 bg-surface-900/40 shadow-xl space-y-4">
          <form onSubmit={handleSearch} className="flex gap-2">
            <div className="relative flex-1">
              <Search
                size={16}
                className="absolute left-3.5 top-1/2 -translate-y-1/2 text-surface-400 pointer-events-none"
              />
              <input
                type="text"
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder="e.g. Dentists in Austin TX, Cafes near Brooklyn NY, Plumbers in Miami..."
                className="input-field pl-10 pr-4 py-2.5 w-full text-xs font-medium placeholder:text-surface-500"
              />
            </div>

            <button
              type="button"
              onClick={() => setShowFilters(!showFilters)}
              className={`btn-secondary text-xs px-3 py-2.5 flex items-center gap-1.5 ${
                showFilters ? "bg-surface-700 text-gray-100" : ""
              }`}
              title="Search Filters"
            >
              <SlidersHorizontal size={14} />
              <span className="hidden sm:inline">Filters</span>
            </button>

            <button
              type="submit"
              disabled={isSearching || !query.trim()}
              className="btn-primary text-xs px-5 py-2.5 flex items-center gap-2 bg-emerald-600 hover:bg-emerald-500 shadow-md"
            >
              {isSearching ? <Loader2 size={15} className="animate-spin" /> : <Search size={15} />}
              <span>Find Leads</span>
            </button>
          </form>

          {/* Quick Filter Chips */}
          <div className="flex flex-wrap items-center gap-1.5 pt-1">
            <span className="text-[11px] font-semibold text-surface-500 mr-1">Quick Discovery:</span>
            {QUICK_CATEGORIES.map((cat) => (
              <button
                key={cat.type}
                type="button"
                onClick={() => handleQuickCategory(cat)}
                className="px-2.5 py-1 rounded-lg text-xs bg-surface-800/80 hover:bg-surface-700/80 border border-surface-700 text-surface-300 hover:text-gray-100 transition-all font-medium"
              >
                {cat.label}
              </button>
            ))}
          </div>

          {/* Advanced Filter Drawer */}
          {showFilters && (
            <div className="pt-3 border-t border-surface-800 grid grid-cols-1 sm:grid-cols-2 gap-4 animate-fade-in">
              <div>
                <label className="block text-[11px] font-medium text-surface-400 mb-1">
                  Place Type Category Filter
                </label>
                <input
                  type="text"
                  value={selectedType || ""}
                  onChange={(e) => setSelectedType(e.target.value || null)}
                  placeholder="e.g. restaurant, hospital, dentist, law_firm"
                  className="input-field text-xs py-1.5 w-full font-mono"
                />
              </div>
              <div>
                <div className="flex justify-between text-[11px] mb-1">
                  <span className="text-surface-400">Max Results Limit</span>
                  <span className="text-emerald-400 font-mono font-semibold">{maxResults} places</span>
                </div>
                <input
                  type="range"
                  min={1}
                  max={20}
                  value={maxResults}
                  onChange={(e) => setMaxResults(Number(e.target.value))}
                  className="w-full accent-emerald-500 cursor-pointer"
                />
              </div>
            </div>
          )}
        </div>

        {/* Results Area */}
        {errorMsg && (
          <div className="p-3.5 rounded-xl bg-red-500/10 border border-red-500/30 text-red-400 text-xs flex items-center gap-2 animate-fade-in">
            <AlertCircle size={15} className="shrink-0" />
            <span>{errorMsg}</span>
          </div>
        )}

        {places.length > 0 ? (
          <div className="space-y-3 animate-fade-in">
            {/* Table Header Bar */}
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-3">
                <button
                  onClick={toggleSelectAll}
                  className="btn-ghost text-xs px-2 py-1 text-surface-400 hover:text-gray-200 flex items-center gap-1.5"
                >
                  <div
                    className={`w-4 h-4 rounded border flex items-center justify-center transition-colors ${
                      selectedIndices.length === places.length
                        ? "bg-emerald-500 border-emerald-500 text-black"
                        : "border-surface-600 bg-surface-800"
                    }`}
                  >
                    {selectedIndices.length === places.length && <Check size={11} strokeWidth={3} />}
                  </div>
                  <span>Select All ({places.length})</span>
                </button>
                <span className="text-xs text-surface-400">
                  <strong className="text-emerald-400 font-mono">{selectedIndices.length}</strong> of{" "}
                  <strong className="text-gray-200 font-mono">{places.length}</strong> leads selected
                </span>
              </div>

              <button
                onClick={() => setExportModalOpen(true)}
                disabled={selectedIndices.length === 0}
                className="btn-primary text-xs px-4 py-2 flex items-center gap-2 bg-emerald-600 hover:bg-emerald-500 shadow-md disabled:opacity-50"
              >
                <Download size={14} />
                <span>Export ({selectedIndices.length}) to Excel</span>
              </button>
            </div>

            {/* Results Table */}
            <div className="glass-card rounded-2xl border border-surface-800 overflow-hidden shadow-2xl bg-surface-900/50">
              <div className="overflow-x-auto max-h-[550px]">
                <table className="w-full text-xs text-left border-collapse">
                  <thead className="sticky top-0 bg-surface-900 border-b border-surface-800 z-10">
                    <tr className="text-surface-400 font-semibold uppercase text-[10px] tracking-wider">
                      <th className="py-3 px-4 w-10 text-center">#</th>
                      <th className="py-3 px-4 min-w-[200px]">Business Name</th>
                      <th className="py-3 px-4 min-w-[120px]">Category</th>
                      <th className="py-3 px-4 min-w-[100px]">Rating</th>
                      <th className="py-3 px-4 min-w-[130px]">Phone</th>
                      <th className="py-3 px-4 min-w-[220px]">Address</th>
                      <th className="py-3 px-4 min-w-[100px] text-right">Links</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-surface-800/80">
                    {places.map((place, idx) => {
                      const isSelected = selectedIndices.includes(idx);
                      return (
                        <tr
                          key={place.place_id || idx}
                          onClick={() => togglePlace(idx)}
                          className={`cursor-pointer transition-colors ${
                            isSelected ? "bg-emerald-500/5 hover:bg-emerald-500/10" : "hover:bg-surface-800/30"
                          }`}
                        >
                          <td className="py-3 px-4 text-center">
                            <div
                              className={`w-4 h-4 rounded border mx-auto flex items-center justify-center transition-colors ${
                                isSelected
                                  ? "bg-emerald-500 border-emerald-500 text-black"
                                  : "border-surface-600 bg-surface-800"
                              }`}
                            >
                              {isSelected && <Check size={11} strokeWidth={3} />}
                            </div>
                          </td>
                          <td className="py-3 px-4 font-semibold text-gray-100">
                            <div className="flex items-center gap-2">
                              <Building2 size={14} className="text-emerald-400 shrink-0" />
                              <span className="truncate">{place.name}</span>
                            </div>
                          </td>
                          <td className="py-3 px-4 text-surface-300">
                            <span className="px-2 py-0.5 rounded-full bg-surface-800 border border-surface-700 text-[11px] text-surface-300">
                              {place.category || "Business"}
                            </span>
                          </td>
                          <td className="py-3 px-4">
                            {place.rating ? (
                              <div className="flex items-center gap-1.5">
                                <span className="font-bold text-amber-400 font-mono">{place.rating}</span>
                                <Star size={12} className="fill-amber-400 text-amber-400" />
                                <span className="text-[10px] text-surface-500 font-mono">
                                  ({place.review_count})
                                </span>
                              </div>
                            ) : (
                              <span className="text-surface-500 text-[11px]">N/A</span>
                            )}
                          </td>
                          <td className="py-3 px-4 font-mono text-surface-300">
                            {place.phone ? (
                              <a
                                href={`tel:${place.phone}`}
                                onClick={(e) => e.stopPropagation()}
                                className="hover:text-emerald-400 flex items-center gap-1.5"
                              >
                                <Phone size={12} className="text-surface-400" />
                                <span>{place.phone}</span>
                              </a>
                            ) : (
                              <span className="text-surface-500">—</span>
                            )}
                          </td>
                          <td className="py-3 px-4 text-surface-400 truncate max-w-xs" title={place.address}>
                            {place.address || "—"}
                          </td>
                          <td className="py-3 px-4 text-right">
                            <div className="flex items-center justify-end gap-2" onClick={(e) => e.stopPropagation()}>
                              {place.website && (
                                <a
                                  href={place.website}
                                  target="_blank"
                                  rel="noopener noreferrer"
                                  className="p-1 rounded-lg hover:bg-surface-700 text-surface-400 hover:text-emerald-400"
                                  title="Visit Website"
                                >
                                  <Globe size={14} />
                                </a>
                              )}
                              {place.maps_url && (
                                <a
                                  href={place.maps_url}
                                  target="_blank"
                                  rel="noopener noreferrer"
                                  className="p-1 rounded-lg hover:bg-surface-700 text-surface-400 hover:text-blue-400"
                                  title="Open in Google Maps"
                                >
                                  <ExternalLink size={14} />
                                </a>
                              )}
                            </div>
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>

              {/* Attribution Footer */}
              <div className="p-3 bg-surface-950/70 border-t border-surface-800 text-[11px] text-surface-500 text-center flex items-center justify-center gap-2">
                <span>Data provided by Google Maps Platform.</span>
                <span>•</span>
                <span>Strict terms & licensing compliant.</span>
              </div>
            </div>
          </div>
        ) : (
          !isSearching && (
            <div className="p-12 text-center border border-surface-800/80 rounded-2xl bg-surface-900/20 max-w-lg mx-auto">
              <div className="w-14 h-14 rounded-2xl bg-emerald-500/10 border border-emerald-500/20 text-emerald-400 flex items-center justify-center mx-auto mb-3 shadow-glow">
                <Building2 size={26} />
              </div>
              <h3 className="text-sm font-semibold text-gray-200 mb-1">Search & Extract Business Leads</h3>
              <p className="text-xs text-surface-400 max-w-sm mx-auto mb-4">
                Enter a business query or location to discover local companies, phone numbers, and addresses.
              </p>
              <button
                type="button"
                onClick={() => handleSearch()}
                className="btn-secondary text-xs px-4 py-2 inline-flex items-center gap-2"
              >
                <Sparkles size={14} className="text-emerald-400" />
                <span>Search Sample Austin Dentists</span>
              </button>
            </div>
          )
        )}
      </div>

      {/* Export to Excel Modal */}
      {exportModalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 backdrop-blur-sm p-4 animate-fade-in">
          <div className="glass-card bg-surface-900 border border-surface-700 rounded-2xl w-full max-w-md p-6 space-y-5 shadow-2xl">
            <div className="flex items-center justify-between border-b border-surface-800 pb-3">
              <div className="flex items-center gap-2.5">
                <div className="w-8 h-8 rounded-xl bg-emerald-500/20 text-emerald-400 flex items-center justify-center">
                  <FileSpreadsheet size={18} />
                </div>
                <div>
                  <h3 className="text-sm font-semibold text-gray-100">Export Leads to Excel</h3>
                  <p className="text-[11px] text-surface-400">{selectedIndices.length} leads selected</p>
                </div>
              </div>
              <button
                onClick={() => {
                  setExportModalOpen(false);
                  setExportSuccessWbId(null);
                }}
                className="p-1 rounded-lg text-surface-400 hover:text-gray-200"
              >
                ✕
              </button>
            </div>

            {exportSuccessWbId ? (
              <div className="space-y-4 text-center py-4 animate-fade-in">
                <div className="w-12 h-12 rounded-full bg-emerald-500/20 text-emerald-400 border border-emerald-500/30 flex items-center justify-center mx-auto shadow-glow">
                  <Check size={24} strokeWidth={3} />
                </div>
                <div>
                  <h4 className="text-sm font-bold text-gray-100">Export Completed!</h4>
                  <p className="text-xs text-surface-400 mt-1">
                    Your {selectedIndices.length} leads have been exported to Excel with styled headers.
                  </p>
                </div>
                <div className="flex items-center justify-center gap-2 pt-2">
                  <button
                    onClick={() => {
                      setExportModalOpen(false);
                      setExportSuccessWbId(null);
                    }}
                    className="btn-ghost text-xs px-4 py-2 text-surface-400 hover:text-gray-200"
                  >
                    Close
                  </button>
                  <button
                    onClick={() => navigate(`/spreadsheet/${exportSuccessWbId}`)}
                    className="btn-primary text-xs px-5 py-2 flex items-center gap-2 bg-emerald-600 hover:bg-emerald-500"
                  >
                    <FileSpreadsheet size={14} /> Open in Spreadsheet
                  </button>
                </div>
              </div>
            ) : (
              <div className="space-y-4">
                {/* Destination Mode */}
                <div>
                  <label className="block text-xs font-semibold text-gray-300 mb-1.5">Destination</label>
                  <div className="grid grid-cols-2 gap-2">
                    <button
                      type="button"
                      onClick={() => setExportMode("new")}
                      className={`px-3 py-2 rounded-xl text-xs border font-medium flex items-center justify-center gap-1.5 transition-all ${
                        exportMode === "new"
                          ? "bg-emerald-500/20 text-emerald-400 border-emerald-500/40"
                          : "bg-surface-800 text-surface-400 border-surface-700 hover:text-gray-200"
                      }`}
                    >
                      <Plus size={13} /> New Workbook
                    </button>
                    <button
                      type="button"
                      onClick={() => setExportMode("existing")}
                      disabled={projectWorkbooks.length === 0}
                      className={`px-3 py-2 rounded-xl text-xs border font-medium flex items-center justify-center gap-1.5 transition-all ${
                        exportMode === "existing"
                          ? "bg-emerald-500/20 text-emerald-400 border-emerald-500/40"
                          : "bg-surface-800 text-surface-400 border-surface-700 hover:text-gray-200 disabled:opacity-40"
                      }`}
                    >
                      <FileSpreadsheet size={13} /> Existing Workbook
                    </button>
                  </div>
                </div>

                {exportMode === "new" ? (
                  <div>
                    <label className="block text-[11px] text-surface-400 mb-1">New Workbook Name</label>
                    <input
                      type="text"
                      value={newWbName}
                      onChange={(e) => setNewWbName(e.target.value)}
                      placeholder="e.g. Austin_Dentists_Leads"
                      className="input-field text-xs py-2 w-full font-mono"
                    />
                  </div>
                ) : (
                  <div>
                    <label className="block text-[11px] text-surface-400 mb-1">Select Workbook</label>
                    <select
                      value={selectedWbId || ""}
                      onChange={(e) => setSelectedWbId(Number(e.target.value))}
                      className="input-field text-xs py-2 w-full font-medium"
                    >
                      {projectWorkbooks.map((wb) => (
                        <option key={wb.id} value={wb.id}>
                          {wb.name} ({wb.sheet_count} sheet{wb.sheet_count > 1 ? "s" : ""})
                        </option>
                      ))}
                    </select>
                  </div>
                )}

                <div>
                  <label className="block text-[11px] text-surface-400 mb-1">Sheet Tab Name</label>
                  <input
                    type="text"
                    value={targetSheetName}
                    onChange={(e) => setTargetSheetName(e.target.value)}
                    placeholder="Leads"
                    className="input-field text-xs py-2 w-full font-mono"
                  />
                </div>

                {/* Footer Buttons */}
                <div className="flex items-center justify-end gap-2 pt-2">
                  <button
                    type="button"
                    onClick={() => setExportModalOpen(false)}
                    className="btn-ghost text-xs px-4 py-2 text-surface-400 hover:text-gray-200"
                  >
                    Cancel
                  </button>
                  <button
                    type="button"
                    onClick={handleExport}
                    disabled={isExporting || selectedIndices.length === 0}
                    className="btn-primary text-xs px-5 py-2 flex items-center gap-2 bg-emerald-600 hover:bg-emerald-500"
                  >
                    {isExporting ? <Loader2 size={14} className="animate-spin" /> : <Download size={14} />}
                    <span>Export Leads</span>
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
