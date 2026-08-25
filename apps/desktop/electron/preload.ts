/**
 * AI Excel Studio — Electron Preload Script
 *
 * Exposes a secure IPC bridge to the renderer process via contextBridge.
 * Only whitelisted APIs are exposed — no direct Node.js access.
 */

import { contextBridge, ipcRenderer } from "electron";

/**
 * The API exposed to the renderer process.
 * Accessible via `window.electronAPI`.
 */
const electronAPI = {
  // --- File Dialogs ---
  openFileDialog: (options: {
    title?: string;
    filters?: Array<{ name: string; extensions: string[] }>;
    properties?: Array<"openFile" | "openDirectory" | "multiSelections">;
  }) => ipcRenderer.invoke("dialog:openFile", options),

  saveFileDialog: (options: {
    title?: string;
    defaultPath?: string;
    filters?: Array<{ name: string; extensions: string[] }>;
  }) => ipcRenderer.invoke("dialog:saveFile", options),

  // --- Shell ---
  showItemInFolder: (filePath: string) =>
    ipcRenderer.invoke("shell:showItemInFolder", filePath),

  openPath: (filePath: string) =>
    ipcRenderer.invoke("shell:openPath", filePath),

  // --- App Info ---
  getAppPath: (name: string) => ipcRenderer.invoke("app:getPath", name),
  getVersion: () => ipcRenderer.invoke("app:getVersion"),

  // --- Platform ---
  platform: process.platform,
};

// Expose to renderer
contextBridge.exposeInMainWorld("electronAPI", electronAPI);

// TypeScript type for the renderer
export type ElectronAPI = typeof electronAPI;
