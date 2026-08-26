import { BrowserRouter, Routes, Route } from "react-router-dom";
import { AppLayout } from "./components/layout/AppLayout";
import { DashboardPage } from "./pages/DashboardPage";
import { SettingsPage } from "./pages/SettingsPage";
import { SpreadsheetPage } from "./pages/SpreadsheetPage";
import { AIWorkspacePage } from "./pages/AIWorkspacePage";
import { ImportPage } from "./pages/ImportPage";
import { PlacesPage } from "./pages/PlacesPage";
import { TemplatesPage } from "./pages/TemplatesPage";

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route element={<AppLayout />}>
          <Route path="/" element={<DashboardPage />} />
          <Route path="/ai-workspace" element={<AIWorkspacePage />} />
          <Route path="/ai" element={<AIWorkspacePage />} />
          <Route path="/import" element={<ImportPage />} />
          <Route path="/places" element={<PlacesPage />} />
          <Route path="/templates" element={<TemplatesPage />} />
          <Route path="/spreadsheet" element={<SpreadsheetPage />} />
          <Route path="/spreadsheet/:workbookId" element={<SpreadsheetPage />} />
          <Route path="/settings" element={<SettingsPage />} />
        </Route>
      </Routes>
    </BrowserRouter>
  );
}

