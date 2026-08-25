import { useQuery } from "@tanstack/react-query";
import { apiClient } from "../../services/api";

/**
 * Status bar showing backend health, job status, and system info.
 */
export function StatusBar() {
  const { data: health, isError } = useQuery({
    queryKey: ["health"],
    queryFn: apiClient.getHealth,
    refetchInterval: 15_000,
  });

  const isHealthy = health?.status === "healthy";

  return (
    <footer className="flex items-center justify-between h-7 px-4 bg-surface-900/60 border-t border-surface-800/40 text-[11px] shrink-0">
      {/* Left: Backend status */}
      <div className="flex items-center gap-3">
        <div className="flex items-center gap-1.5">
          <span
            className={`status-dot ${
              isError
                ? "status-dot--error"
                : isHealthy
                  ? "status-dot--healthy"
                  : "status-dot--warning"
            }`}
          />
          <span className="text-surface-500">
            Backend:{" "}
            <span
              className={
                isError
                  ? "text-red-400"
                  : isHealthy
                    ? "text-emerald-400"
                    : "text-amber-400"
              }
            >
              {isError ? "disconnected" : isHealthy ? "connected" : "checking…"}
            </span>
          </span>
        </div>

        <div className="w-px h-3 bg-surface-800" />

        <span className="text-surface-600">No active jobs</span>
      </div>

      {/* Right: System info */}
      <div className="flex items-center gap-3">
        <span className="text-surface-600">
          AI:{" "}
          <span className="text-surface-500">
            {health?.services?.ai === "not_configured"
              ? "not configured"
              : health?.services?.ai ?? "—"}
          </span>
        </span>
        <div className="w-px h-3 bg-surface-800" />
        <span className="text-surface-600 font-mono">v{health?.version ?? "—"}</span>
      </div>
    </footer>
  );
}
