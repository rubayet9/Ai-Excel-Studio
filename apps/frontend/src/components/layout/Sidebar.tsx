import { NavLink } from "react-router-dom";
import { clsx } from "clsx";
import {
  LayoutDashboard,
  Sparkles,
  Table2,
  Upload,
  MapPin,
  FileText,
  History,
  Settings,
} from "lucide-react";

interface NavItem {
  path: string;
  label: string;
  icon: React.ComponentType<{ size?: number; className?: string }>;
}

const navItems: NavItem[] = [
  { path: "/", label: "Dashboard", icon: LayoutDashboard },
  { path: "/ai-workspace", label: "AI Command", icon: Sparkles },
  { path: "/spreadsheet", label: "Spreadsheet", icon: Table2 },
  { path: "/import", label: "Import", icon: Upload },
  { path: "/places", label: "Places", icon: MapPin },
  { path: "/templates", label: "Templates", icon: FileText },
  { path: "/history", label: "History", icon: History },
];

const bottomItems: NavItem[] = [
  { path: "/settings", label: "Settings", icon: Settings },
];

/**
 * Sidebar navigation with icons and labels.
 */
export function Sidebar() {
  return (
    <aside className="flex flex-col w-48 bg-surface-900/40 border-r border-surface-800/60 shrink-0">
      {/* Main Navigation */}
      <nav className="flex-1 py-3 px-2 space-y-0.5 overflow-y-auto">
        {navItems.map((item) => (
          <SidebarLink key={item.path} item={item} />
        ))}
      </nav>

      {/* Bottom Navigation */}
      <div className="py-3 px-2 border-t border-surface-800/40 space-y-0.5">
        {bottomItems.map((item) => (
          <SidebarLink key={item.path} item={item} />
        ))}
      </div>
    </aside>
  );
}

function SidebarLink({ item }: { item: NavItem }) {
  const Icon = item.icon;
  return (
    <NavLink
      to={item.path}
      end={item.path === "/"}
      className={({ isActive }) =>
        clsx(
          "flex items-center gap-2.5 px-3 py-2 rounded-lg text-sm transition-all duration-200 group",
          isActive
            ? "bg-brand-600/15 text-brand-400 border border-brand-500/20"
            : "text-surface-400 hover:text-gray-200 hover:bg-surface-800/50 border border-transparent"
        )
      }
    >
      <Icon
        size={18}
        className="shrink-0 transition-colors group-hover:text-brand-400"
      />
      <span className="truncate">{item.label}</span>
    </NavLink>
  );
}
