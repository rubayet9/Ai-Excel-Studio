import { Outlet } from "react-router-dom";
import { Sidebar } from "./Sidebar";
import { TopBar } from "./TopBar";
import { StatusBar } from "./StatusBar";

/**
 * Main application layout with sidebar, top bar, main workspace, and status bar.
 */
export function AppLayout() {
  return (
    <div className="flex flex-col h-screen overflow-hidden bg-surface-950">
      {/* Top Bar */}
      <TopBar />

      {/* Main Content Area */}
      <div className="flex flex-1 overflow-hidden">
        {/* Sidebar */}
        <Sidebar />

        {/* Main Workspace */}
        <main className="flex-1 overflow-auto p-6">
          <Outlet />
        </main>
      </div>

      {/* Status Bar */}
      <StatusBar />
    </div>
  );
}
