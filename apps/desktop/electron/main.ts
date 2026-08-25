/**
 * AI Excel Studio — Electron Main Process
 *
 * Manages the application window, Python backend process, and secure IPC.
 * Security: contextIsolation=true, nodeIntegration=false, strict CSP.
 */

import { app, BrowserWindow, ipcMain, dialog, shell } from "electron";
import { spawn, ChildProcess } from "child_process";
import * as path from "path";
import * as fs from "fs";

// --- Configuration ---
const isDev = !app.isPackaged;
const FRONTEND_DEV_URL = "http://localhost:5173";
const BACKEND_HOST = "127.0.0.1";
const BACKEND_PORT = 8000;

let mainWindow: BrowserWindow | null = null;
let backendProcess: ChildProcess | null = null;

// --- Window Creation ---
function createMainWindow(): void {
  mainWindow = new BrowserWindow({
    width: 1280,
    height: 800,
    minWidth: 1024,
    minHeight: 600,
    title: "AI Excel Studio",
    backgroundColor: "#0d1117",
    show: false,
    webPreferences: {
      preload: path.join(__dirname, "preload.js"),
      contextIsolation: true,
      nodeIntegration: false,
      sandbox: true,
      webSecurity: true,
    },
  });

  // Content Security Policy
  mainWindow.webContents.session.webRequest.onHeadersReceived(
    (details, callback) => {
      callback({
        responseHeaders: {
          ...details.responseHeaders,
          "Content-Security-Policy": [
            isDev
              ? "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; font-src 'self' https://fonts.gstatic.com; connect-src 'self' http://localhost:* http://127.0.0.1:* ws://localhost:*; img-src 'self' data: blob:"
              : "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; font-src 'self' https://fonts.gstatic.com; connect-src 'self' http://127.0.0.1:*; img-src 'self' data: blob:",
          ],
        },
      });
    }
  );

  // Load content
  if (isDev) {
    mainWindow.loadURL(FRONTEND_DEV_URL);
    mainWindow.webContents.openDevTools({ mode: "detach" });
  } else {
    const indexPath = path.join(__dirname, "../frontend-dist/index.html");
    mainWindow.loadFile(indexPath);
  }

  // Show when ready
  mainWindow.once("ready-to-show", () => {
    mainWindow?.show();
  });

  mainWindow.on("closed", () => {
    mainWindow = null;
  });
}

// --- Python Backend Process Manager ---
function startBackend(): void {
  if (backendProcess) return;

  const venvPython = isDev
    ? path.join(__dirname, "../../backend/.venv/Scripts/python.exe")
    : path.join(process.resourcesPath, "backend/python/python.exe");

  const backendDir = isDev
    ? path.join(__dirname, "../../backend")
    : path.join(process.resourcesPath, "backend");

  // Check if Python exists
  if (!fs.existsSync(venvPython)) {
    console.error(`Python not found at: ${venvPython}`);
    return;
  }

  console.log(`Starting backend: ${venvPython} -m uvicorn app.main:app`);

  backendProcess = spawn(
    venvPython,
    [
      "-m",
      "uvicorn",
      "app.main:app",
      "--host",
      BACKEND_HOST,
      "--port",
      String(BACKEND_PORT),
      ...(isDev ? ["--reload"] : []),
    ],
    {
      cwd: backendDir,
      stdio: ["pipe", "pipe", "pipe"],
      env: {
        ...process.env,
        PYTHONUNBUFFERED: "1",
      },
    }
  );

  backendProcess.stdout?.on("data", (data: Buffer) => {
    console.log(`[Backend] ${data.toString().trim()}`);
  });

  backendProcess.stderr?.on("data", (data: Buffer) => {
    console.error(`[Backend] ${data.toString().trim()}`);
  });

  backendProcess.on("exit", (code) => {
    console.log(`Backend process exited with code ${code}`);
    backendProcess = null;
  });
}

function stopBackend(): void {
  if (backendProcess) {
    console.log("Stopping backend...");
    backendProcess.kill("SIGTERM");
    backendProcess = null;
  }
}

// --- IPC Handlers ---
function setupIPC(): void {
  // Open file dialog
  ipcMain.handle(
    "dialog:openFile",
    async (_event, options: Electron.OpenDialogOptions) => {
      if (!mainWindow) return null;
      const result = await dialog.showOpenDialog(mainWindow, options);
      return result;
    }
  );

  // Save file dialog
  ipcMain.handle(
    "dialog:saveFile",
    async (_event, options: Electron.SaveDialogOptions) => {
      if (!mainWindow) return null;
      const result = await dialog.showSaveDialog(mainWindow, options);
      return result;
    }
  );

  // Open in file explorer
  ipcMain.handle("shell:showItemInFolder", async (_event, filePath: string) => {
    shell.showItemInFolder(filePath);
  });

  // Open file with default application
  ipcMain.handle("shell:openPath", async (_event, filePath: string) => {
    return shell.openPath(filePath);
  });

  // Get app paths
  ipcMain.handle("app:getPath", (_event, name: string) => {
    return app.getPath(name as Parameters<typeof app.getPath>[0]);
  });

  // Get app version
  ipcMain.handle("app:getVersion", () => {
    return app.getVersion();
  });
}

// --- App Lifecycle ---
app.whenReady().then(() => {
  setupIPC();
  startBackend();
  createMainWindow();

  app.on("activate", () => {
    if (BrowserWindow.getAllWindows().length === 0) {
      createMainWindow();
    }
  });
});

app.on("window-all-closed", () => {
  stopBackend();
  if (process.platform !== "darwin") {
    app.quit();
  }
});

app.on("before-quit", () => {
  stopBackend();
});
