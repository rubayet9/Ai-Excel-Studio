import {
  CheckCircle,
  Clock,
  Loader2,
  XCircle,
  AlertTriangle,
  ExternalLink,
  Wrench,
} from "lucide-react";
import { Link } from "react-router-dom";
import type { Job } from "@shared-types";

interface StepProgressTimelineProps {
  job: Job;
  onCancel?: () => void;
  onConfirm?: () => void;
}

export function StepProgressTimeline({
  job,
  onCancel,
  onConfirm,
}: StepProgressTimelineProps) {
  const isCompleted = job.status === "completed";
  const isFailed = job.status === "failed";
  const isAwaiting = job.status === "awaiting_confirmation";
  const isRunning = job.status === "running" || job.status === "planning";

  return (
    <div className="glass-card p-4 bg-surface-900/90 border border-surface-700/80 shadow-xl space-y-4 animate-fade-in">
      {/* Header & Status */}
      <div className="flex items-center justify-between">
        <div>
          <div className="flex items-center gap-2">
            <h3 className="text-sm font-semibold text-gray-100">Job #{job.id} Execution</h3>
            <span
              className={`px-2 py-0.5 rounded-full text-[10px] font-medium ${
                isCompleted
                  ? "bg-emerald-500/20 text-emerald-400 border border-emerald-500/30"
                  : isFailed
                  ? "bg-red-500/20 text-red-400 border border-red-500/30"
                  : isAwaiting
                  ? "bg-amber-500/20 text-amber-400 border border-amber-500/30"
                  : "bg-brand-500/20 text-brand-400 border border-brand-500/30"
              }`}
            >
              {job.status.replace("_", " ").toUpperCase()}
            </span>
          </div>
          <p className="text-xs text-surface-400 mt-0.5 truncate max-w-sm">
            {job.user_prompt || "Spreadsheet Automation Task"}
          </p>
        </div>

        {isRunning && onCancel && (
          <button
            onClick={onCancel}
            className="text-xs text-surface-400 hover:text-red-400 transition-colors"
          >
            Cancel Job
          </button>
        )}
      </div>

      {/* Progress Bar */}
      <div className="space-y-1.5">
        <div className="flex justify-between text-[11px] text-surface-400">
          <span>Progress</span>
          <span className="font-mono font-medium text-gray-200">{Math.round(job.progress)}%</span>
        </div>
        <div className="w-full h-1.5 bg-surface-950 rounded-full overflow-hidden">
          <div
            className={`h-full transition-all duration-300 ${
              isCompleted
                ? "bg-emerald-500"
                : isFailed
                ? "bg-red-500"
                : "bg-gradient-to-r from-brand-500 to-blue-400 animate-pulse"
            }`}
            style={{ width: `${job.progress}%` }}
          />
        </div>
      </div>

      {/* Confirmation Banner */}
      {isAwaiting && onConfirm && (
        <div className="p-3 rounded-lg bg-amber-500/10 border border-amber-500/30 flex items-center justify-between gap-3">
          <div className="flex items-center gap-2 text-xs text-amber-300">
            <AlertTriangle size={16} className="shrink-0" />
            <span>Destructive steps require confirmation to proceed.</span>
          </div>
          <button
            onClick={onConfirm}
            className="btn-primary text-xs px-3 py-1 bg-amber-600 hover:bg-amber-500"
          >
            Confirm Execution
          </button>
        </div>
      )}

      {/* Steps Timeline */}
      <div className="space-y-2">
        <div className="text-xs font-medium text-surface-400">Step Timeline</div>

        <div className="space-y-1.5 max-h-56 overflow-y-auto pr-1">
          {job.steps.map((step) => {
            const isStepCompleted = step.status === "completed";
            const isStepRunning = step.status === "running";
            const isStepFailed = step.status === "failed";

            return (
              <div
                key={step.id || step.sequence}
                className="p-2.5 rounded-lg bg-surface-950/70 border border-surface-800 text-xs flex items-start gap-2.5"
              >
                <div className="mt-0.5 shrink-0">
                  {isStepCompleted ? (
                    <CheckCircle size={15} className="text-emerald-400" />
                  ) : isStepRunning ? (
                    <Loader2 size={15} className="text-brand-400 animate-spin" />
                  ) : isStepFailed ? (
                    <XCircle size={15} className="text-red-400" />
                  ) : (
                    <Clock size={15} className="text-surface-600" />
                  )}
                </div>

                <div className="flex-1 min-w-0">
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-mono font-medium text-gray-200">
                      {step.tool_name}
                    </span>
                    <span className="text-[10px] text-surface-500 uppercase">
                      {step.status}
                    </span>
                  </div>

                  <p className="text-surface-400 text-[11px] truncate mt-0.5">
                    {step.description || `Execute step ${step.sequence}`}
                  </p>

                  {step.output_json && (
                    <div className="mt-1 text-[10px] text-emerald-400/80 font-mono flex items-center gap-1">
                      <Wrench size={10} /> Executed successfully
                    </div>
                  )}

                  {step.error_json && (
                    <div className="mt-1 text-[10px] text-red-400 font-mono">
                      {String(step.error_json.error || "Step failed")}
                    </div>
                  )}
                </div>
              </div>
            );
          })}

          {job.steps.length === 0 && (
            <div className="text-xs text-surface-500 text-center py-3">
              {job.status === "planning" ? "Generating steps..." : "No steps recorded"}
            </div>
          )}
        </div>
      </div>

      {/* Completed CTA */}
      {isCompleted && (
        <div className="pt-2 border-t border-surface-800 flex justify-end">
          <Link
            to="/spreadsheet"
            className="btn-primary text-xs px-3.5 py-1.5 flex items-center gap-1.5 bg-emerald-600 hover:bg-emerald-500"
          >
            Open in Spreadsheet <ExternalLink size={13} />
          </Link>
        </div>
      )}
    </div>
  );
}
