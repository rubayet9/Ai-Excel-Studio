/**
 * AI Excel Studio — Application State Store
 *
 * Zustand store for lightweight client-side state.
 */

import { create } from "zustand";
import type { NavigationPage } from "@shared-types";

interface AppState {
  // Current page
  currentPage: NavigationPage;
  setCurrentPage: (page: NavigationPage) => void;

  // Theme
  theme: "dark" | "light" | "system";
  setTheme: (theme: "dark" | "light" | "system") => void;

  // Sidebar
  sidebarCollapsed: boolean;
  toggleSidebar: () => void;

  // Current project
  currentProjectId: string | null;
  setCurrentProject: (id: string | null) => void;
}

export const useAppStore = create<AppState>((set) => ({
  // Current page
  currentPage: "dashboard",
  setCurrentPage: (page) => set({ currentPage: page }),

  // Theme
  theme: "dark",
  setTheme: (theme) => set({ theme }),

  // Sidebar
  sidebarCollapsed: false,
  toggleSidebar: () =>
    set((state) => ({ sidebarCollapsed: !state.sidebarCollapsed })),

  // Current project
  currentProjectId: null,
  setCurrentProject: (id) => set({ currentProjectId: id }),
}));
