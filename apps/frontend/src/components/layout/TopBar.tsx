import {
  Undo2,
  Redo2,
  Save,
  Download,
  FileSpreadsheet,
} from "lucide-react";

/**
 * Top bar with logo, project info, and quick actions.
 */
export function TopBar() {
  return (
    <header className="flex items-center justify-between h-12 px-4 bg-surface-900/80 border-b border-surface-800/60 backdrop-blur-sm shrink-0">
      {/* Left: Logo & Project */}
      <div className="flex items-center gap-3">
        <div className="flex items-center gap-2">
          <div className="w-7 h-7 bg-gradient-to-br from-brand-500 to-blue-500 rounded-lg flex items-center justify-center shadow-glow">
            <FileSpreadsheet size={16} className="text-white" />
          </div>
          <span className="text-sm font-semibold tracking-tight text-gradient">
            AI Excel Studio
          </span>
        </div>
        <div className="w-px h-5 bg-surface-800" />
        <span className="text-xs text-surface-500">No project open</span>
      </div>

      {/* Center: Actions */}
      <div className="flex items-center gap-1">
        <button className="btn-ghost p-1.5" title="Undo (Ctrl+Z)">
          <Undo2 size={16} />
        </button>
        <button className="btn-ghost p-1.5" title="Redo (Ctrl+Y)">
          <Redo2 size={16} />
        </button>
        <div className="w-px h-4 bg-surface-800 mx-1" />
        <button className="btn-ghost p-1.5" title="Save (Ctrl+S)">
          <Save size={16} />
        </button>
        <button className="btn-ghost p-1.5" title="Export">
          <Download size={16} />
        </button>
      </div>

      {/* Right: Version */}
      <div className="flex items-center gap-2">
        <span className="text-[10px] text-surface-600 font-mono">v0.1.0</span>
      </div>
    </header>
  );
}
