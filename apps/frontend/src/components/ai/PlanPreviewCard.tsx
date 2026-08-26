import {
  Sparkles,
  AlertTriangle,
  Play,
  X,
  Layers,
} from "lucide-react";
import type { ExecutionPlan } from "@shared-types";

interface PlanPreviewCardProps {
  plan: ExecutionPlan;
  onExecute: () => void;
  onDiscard: () => void;
  isExecuting: boolean;
}

export function PlanPreviewCard({
  plan,
  onExecute,
  onDiscard,
  isExecuting,
}: PlanPreviewCardProps) {
  return (
    <div className="glass-card p-4 bg-surface-900/90 border border-surface-700/80 shadow-xl space-y-4 animate-fade-in">
      {/* Header */}
      <div className="flex items-start justify-between gap-3">
        <div className="flex items-center gap-2">
          <div className="w-8 h-8 rounded-lg bg-brand-500/20 text-brand-400 flex items-center justify-center border border-brand-500/30">
            <Sparkles size={18} />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <h3 className="text-sm font-semibold text-gray-100">AI Execution Plan</h3>
              <span className="px-2 py-0.5 rounded-full text-[10px] font-mono font-medium bg-surface-800 text-brand-400 border border-surface-700">
                {plan.intent}
              </span>
            </div>
            <p className="text-xs text-surface-400 mt-0.5">{plan.summary}</p>
          </div>
        </div>

        <button
          onClick={onDiscard}
          className="text-surface-400 hover:text-gray-200 p-1 rounded transition-colors"
          title="Discard plan"
        >
          <X size={16} />
        </button>
      </div>

      {/* Destructive Warning */}
      {plan.requires_confirmation && (
        <div className="p-3 rounded-lg bg-amber-500/10 border border-amber-500/30 text-amber-300 text-xs flex items-start gap-2">
          <AlertTriangle size={16} className="shrink-0 mt-0.5" />
          <div>
            <p className="font-semibold">User Confirmation Required</p>
            <p className="text-[11px] text-amber-400/80 mt-0.5">
              This plan includes destructive operations (e.g. deleting rows or sheets). Please review the steps below before confirming.
            </p>
          </div>
        </div>
      )}

      {/* Ordered Steps List */}
      <div className="space-y-2">
        <div className="flex items-center gap-1.5 text-xs font-medium text-surface-400">
          <Layers size={14} />
          <span>Planned Steps ({plan.steps.length})</span>
        </div>

        <div className="space-y-1.5 max-h-60 overflow-y-auto pr-1">
          {plan.steps.map((step, idx) => (
            <div
              key={step.id || idx}
              className="p-2.5 rounded-lg bg-surface-950/70 border border-surface-800 text-xs flex items-start gap-2.5"
            >
              <div className="w-5 h-5 rounded-full bg-surface-800 text-surface-300 font-mono text-[10px] flex items-center justify-center shrink-0 mt-0.5">
                {idx + 1}
              </div>
              <div className="flex-1 min-w-0">
                <div className="flex items-center gap-2 mb-0.5">
                  <span className="font-mono font-semibold text-brand-400 text-[11px]">
                    {step.tool}
                  </span>
                </div>
                <p className="text-surface-300 text-[11px] truncate">
                  {step.description || "Execute tool operation"}
                </p>

                {/* Parameters Preview */}
                {Object.keys(step.arguments || {}).length > 0 && (
                  <div className="mt-1 flex flex-wrap gap-1">
                    {Object.entries(step.arguments).map(([k, v]) => (
                      <span
                        key={k}
                        className="inline-flex items-center gap-1 px-1.5 py-0.5 rounded bg-surface-900 border border-surface-800 font-mono text-[10px] text-surface-400"
                      >
                        <span className="text-surface-500">{k}:</span>
                        <span className="text-gray-300 truncate max-w-[120px]">
                          {typeof v === "object" ? JSON.stringify(v) : String(v)}
                        </span>
                      </span>
                    ))}
                  </div>
                )}
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Action Buttons */}
      <div className="flex items-center justify-end gap-2 pt-2 border-t border-surface-800">
        <button
          onClick={onDiscard}
          className="btn-secondary text-xs px-3 py-1.5"
          disabled={isExecuting}
        >
          Discard
        </button>
        <button
          onClick={onExecute}
          disabled={isExecuting}
          className={`btn-primary text-xs px-4 py-1.5 flex items-center gap-1.5 ${
            plan.requires_confirmation
              ? "bg-amber-600 hover:bg-amber-500 shadow-amber-500/20"
              : ""
          }`}
        >
          {plan.requires_confirmation ? (
            <>
              <AlertTriangle size={14} /> Confirm & Run
            </>
          ) : (
            <>
              <Play size={14} /> Run Plan
            </>
          )}
        </button>
      </div>
    </div>
  );
}
