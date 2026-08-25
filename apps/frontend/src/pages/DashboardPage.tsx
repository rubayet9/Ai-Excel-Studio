import {
  Sparkles,
  FileSpreadsheet,
  FileText,
  Image,
  MapPin,
  Clock,
  ArrowRight,
  Plus,
  FolderOpen,
} from "lucide-react";

/**
 * Dashboard — the main landing page with quick actions and hero prompt.
 */
export function DashboardPage() {
  return (
    <div className="max-w-5xl mx-auto space-y-8 animate-fade-in">
      {/* Hero Section */}
      <section className="text-center space-y-4 pt-8">
        <h1 className="text-3xl font-bold tracking-tight">
          <span className="text-gradient">AI Excel Studio</span>
        </h1>
        <p className="text-surface-400 text-lg max-w-xl mx-auto">
          Tell it what you need. It builds the spreadsheet.
        </p>

        {/* Hero Prompt */}
        <div className="max-w-2xl mx-auto mt-6">
          <div className="relative group">
            <Sparkles
              size={18}
              className="absolute left-4 top-1/2 -translate-y-1/2 text-brand-400 group-focus-within:text-brand-300 transition-colors"
            />
            <input
              type="text"
              placeholder="What do you want to do?"
              className="prompt-input pl-11 pr-24 py-4 text-base"
              id="hero-prompt"
            />
            <button className="btn-primary absolute right-2 top-1/2 -translate-y-1/2 text-sm px-4 py-1.5">
              <span className="flex items-center gap-1.5">
                Run AI <ArrowRight size={14} />
              </span>
            </button>
          </div>
        </div>

        {/* Quick Chips */}
        <div className="flex flex-wrap justify-center gap-2 mt-4">
          {[
            "Create Excel",
            "Clean Data",
            "PDF → Excel",
            "Image → Excel",
            "Professional Report",
            "Google Places Search",
          ].map((chip) => (
            <button
              key={chip}
              className="text-xs px-3 py-1.5 rounded-full bg-surface-800/60 text-surface-400
                         hover:bg-surface-700/60 hover:text-gray-200 border border-surface-700/30
                         transition-all duration-200"
            >
              {chip}
            </button>
          ))}
        </div>
      </section>

      {/* Quick Actions Grid */}
      <section className="grid grid-cols-2 md:grid-cols-3 gap-3">
        <QuickAction
          icon={Sparkles}
          label="Create with AI"
          description="Generate Excel from a prompt"
          color="brand"
        />
        <QuickAction
          icon={FolderOpen}
          label="Open Excel"
          description="Open existing workbook"
          color="emerald"
        />
        <QuickAction
          icon={FileText}
          label="Import PDF"
          description="Extract tables from PDF"
          color="violet"
        />
        <QuickAction
          icon={Image}
          label="Import Image"
          description="OCR table from image"
          color="amber"
        />
        <QuickAction
          icon={MapPin}
          label="Google Places"
          description="Search business data"
          color="rose"
        />
        <QuickAction
          icon={Plus}
          label="New Project"
          description="Start a new workspace"
          color="sky"
        />
      </section>

      {/* Recent Section */}
      <section className="space-y-3">
        <h2 className="text-sm font-medium text-surface-400 flex items-center gap-2">
          <Clock size={14} />
          Recent Activity
        </h2>
        <div className="glass-card p-8 text-center">
          <FileSpreadsheet size={32} className="mx-auto text-surface-600 mb-3" />
          <p className="text-surface-500 text-sm">No recent activity</p>
          <p className="text-surface-600 text-xs mt-1">
            Create a project or import a file to get started
          </p>
        </div>
      </section>
    </div>
  );
}

function QuickAction({
  icon: Icon,
  label,
  description,
  color,
}: {
  icon: React.ComponentType<{ size?: number; className?: string }>;
  label: string;
  description: string;
  color: string;
}) {
  const colorMap: Record<string, string> = {
    brand: "from-brand-500/10 to-brand-600/5 hover:border-brand-500/30 text-brand-400",
    emerald:
      "from-emerald-500/10 to-emerald-600/5 hover:border-emerald-500/30 text-emerald-400",
    violet:
      "from-violet-500/10 to-violet-600/5 hover:border-violet-500/30 text-violet-400",
    amber:
      "from-amber-500/10 to-amber-600/5 hover:border-amber-500/30 text-amber-400",
    rose: "from-rose-500/10 to-rose-600/5 hover:border-rose-500/30 text-rose-400",
    sky: "from-sky-500/10 to-sky-600/5 hover:border-sky-500/30 text-sky-400",
  };

  return (
    <button
      className={`glass-card glow-border p-4 text-left bg-gradient-to-br ${colorMap[color]}
                  border border-surface-800/40 transition-all duration-200 hover:scale-[1.02]
                  active:scale-[0.98] group`}
    >
      <Icon size={22} className="mb-2 transition-transform group-hover:scale-110" />
      <p className="text-sm font-medium text-gray-200">{label}</p>
      <p className="text-xs text-surface-500 mt-0.5">{description}</p>
    </button>
  );
}
