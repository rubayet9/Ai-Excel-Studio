import { useState, useEffect, useRef } from "react";
import {
  Sparkles,
  Send,
  Loader2,
  Bot,
  User,
  History,
} from "lucide-react";
import { useAIStore } from "../stores/aiStore";
import { PlanPreviewCard } from "../components/ai/PlanPreviewCard";
import { StepProgressTimeline } from "../components/ai/StepProgressTimeline";

export function AIWorkspacePage() {
  const [prompt, setPrompt] = useState("");
  const messagesEndRef = useRef<HTMLDivElement>(null);

  const messages = useAIStore((s) => s.messages);
  const isThinking = useAIStore((s) => s.isThinking);
  const isGeneratingPlan = useAIStore((s) => s.isGeneratingPlan);
  const isExecutingJob = useAIStore((s) => s.isExecutingJob);
  const activePlan = useAIStore((s) => s.activePlan);
  const activeJob = useAIStore((s) => s.activeJob);
  const recentJobs = useAIStore((s) => s.recentJobs);
  const errorMessage = useAIStore((s) => s.errorMessage);

  const loadConversation = useAIStore((s) => s.loadConversation);
  const sendMessage = useAIStore((s) => s.sendMessage);
  const generatePlan = useAIStore((s) => s.generatePlan);
  const executeJob = useAIStore((s) => s.executeJob);
  const confirmJob = useAIStore((s) => s.confirmJob);
  const cancelJob = useAIStore((s) => s.cancelJob);
  const clearActivePlan = useAIStore((s) => s.clearActivePlan);
  const loadRecentJobs = useAIStore((s) => s.loadRecentJobs);

  useEffect(() => {
    loadConversation(1);
    loadRecentJobs(1);
  }, []);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, isThinking]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!prompt.trim()) return;

    const userText = prompt.trim();
    setPrompt("");

    // Send chat message and execute job
    await sendMessage(1, userText);
    await executeJob(1, userText, {}, true);
  };

  const handlePlanOnly = async () => {
    if (!prompt.trim()) return;
    const userText = prompt.trim();
    await generatePlan(1, userText);
  };

  const handleExecutePlanned = async () => {
    if (!activePlan) return;
    await executeJob(1, activePlan.summary, {}, true);
  };

  const promptChips = [
    "Create 2026 Marketing Budget table with formulas",
    "Clean duplicate rows and format headers",
    "Add Sum and Average calculations",
    "Apply Blue Fill header and auto-fit columns",
  ];

  return (
    <div className="flex h-full bg-surface-950 overflow-hidden">
      {/* Left / Center: Chat & Command Stream */}
      <div className="flex-1 flex flex-col min-w-0 border-r border-surface-800">
        {/* Header */}
        <div className="flex items-center justify-between h-12 px-5 bg-surface-900/80 border-b border-surface-800 shrink-0">
          <div className="flex items-center gap-2.5">
            <div className="w-7 h-7 rounded-lg bg-gradient-to-br from-brand-500 to-blue-500 flex items-center justify-center shadow-glow">
              <Sparkles size={16} className="text-white" />
            </div>
            <div>
              <h2 className="text-sm font-semibold text-gray-100">AI Command Center</h2>
              <p className="text-[10px] text-surface-400">Natural language to deterministic Excel tools</p>
            </div>
          </div>
        </div>

        {/* Error Banner */}
        {errorMessage && (
          <div className="m-3 p-3 rounded-lg bg-red-500/10 border border-red-500/30 text-red-400 text-xs">
            {errorMessage}
          </div>
        )}

        {/* Messages Stream */}
        <div className="flex-1 overflow-y-auto p-5 space-y-4">
          {messages.length === 0 && (
            <div className="max-w-md mx-auto my-12 text-center space-y-3 animate-fade-in">
              <div className="w-12 h-12 rounded-2xl bg-brand-500/15 border border-brand-500/30 flex items-center justify-center mx-auto text-brand-400 shadow-glow">
                <Bot size={24} />
              </div>
              <h3 className="text-base font-bold text-gray-100">How can I help with your spreadsheets?</h3>
              <p className="text-xs text-surface-400">
                Tell me what spreadsheet, table, or calculation you need. I will plan the steps and execute them safely.
              </p>
            </div>
          )}

          {messages.map((msg) => {
            const isUser = msg.role === "user";
            return (
              <div
                key={msg.id}
                className={`flex gap-3 text-xs leading-relaxed ${
                  isUser ? "justify-end" : "justify-start"
                }`}
              >
                {!isUser && (
                  <div className="w-7 h-7 rounded-lg bg-brand-500/20 text-brand-400 flex items-center justify-center shrink-0 border border-brand-500/30">
                    <Bot size={15} />
                  </div>
                )}

                <div
                  className={`p-3.5 rounded-xl max-w-[80%] ${
                    isUser
                      ? "bg-brand-600 text-white rounded-br-none shadow-md"
                      : "glass-card bg-surface-900/80 text-gray-200 border border-surface-800 rounded-bl-none"
                  }`}
                >
                  <p className="whitespace-pre-wrap">{msg.content}</p>
                </div>

                {isUser && (
                  <div className="w-7 h-7 rounded-lg bg-surface-800 text-surface-300 flex items-center justify-center shrink-0 border border-surface-700">
                    <User size={15} />
                  </div>
                )}
              </div>
            );
          })}

          {isThinking && (
            <div className="flex gap-3 text-xs justify-start animate-fade-in">
              <div className="w-7 h-7 rounded-lg bg-brand-500/20 text-brand-400 flex items-center justify-center shrink-0 border border-brand-500/30">
                <Bot size={15} />
              </div>
              <div className="glass-card p-3 rounded-xl bg-surface-900/80 text-surface-400 border border-surface-800 flex items-center gap-2">
                <Loader2 size={14} className="animate-spin text-brand-400" />
                <span>Thinking...</span>
              </div>
            </div>
          )}

          <div ref={messagesEndRef} />
        </div>

        {/* Prompt Chips */}
        <div className="px-5 py-2 flex flex-wrap gap-1.5 border-t border-surface-800/60 bg-surface-900/30">
          {promptChips.map((chip) => (
            <button
              key={chip}
              onClick={() => setPrompt(chip)}
              className="text-[11px] px-2.5 py-1 rounded-full bg-surface-800/60 text-surface-400 hover:text-gray-200 hover:bg-surface-700/60 border border-surface-700/40 transition-colors truncate max-w-xs"
            >
              {chip}
            </button>
          ))}
        </div>

        {/* Input Bar */}
        <form onSubmit={handleSubmit} className="p-4 bg-surface-900/80 border-t border-surface-800">
          <div className="relative flex items-center">
            <input
              type="text"
              value={prompt}
              onChange={(e) => setPrompt(e.target.value)}
              placeholder="e.g. Create a monthly expense tracker with categories and total sum..."
              className="prompt-input pr-28 text-xs py-3"
            />
            <div className="absolute right-2 flex items-center gap-1">
              <button
                type="button"
                onClick={handlePlanOnly}
                disabled={!prompt.trim() || isGeneratingPlan}
                className="btn-secondary text-[11px] px-2.5 py-1.5"
                title="Preview plan without executing"
              >
                {isGeneratingPlan ? <Loader2 size={12} className="animate-spin" /> : "Plan"}
              </button>
              <button
                type="submit"
                disabled={!prompt.trim() || isExecutingJob}
                className="btn-primary text-[11px] px-3 py-1.5 flex items-center gap-1"
              >
                {isExecutingJob ? (
                  <Loader2 size={12} className="animate-spin" />
                ) : (
                  <>
                    <Send size={12} /> Run
                  </>
                )}
              </button>
            </div>
          </div>
        </form>
      </div>

      {/* Right Side Panel: Plan & Step Timeline */}
      <div className="w-80 lg:w-96 flex flex-col p-4 space-y-4 overflow-y-auto shrink-0 bg-surface-900/40">
        {/* Active Plan Preview */}
        {activePlan && (
          <PlanPreviewCard
            plan={activePlan}
            onExecute={handleExecutePlanned}
            onDiscard={clearActivePlan}
            isExecuting={isExecutingJob}
          />
        )}

        {/* Active Job Progress */}
        {activeJob && (
          <StepProgressTimeline
            job={activeJob}
            onCancel={() => cancelJob(activeJob.id)}
            onConfirm={() => confirmJob(activeJob.id)}
          />
        )}

        {/* Recent Activity */}
        <div className="glass-card p-4 bg-surface-900/60 border border-surface-800 space-y-3">
          <div className="flex items-center gap-2 text-xs font-semibold text-gray-200">
            <History size={14} className="text-surface-400" />
            <span>Recent AI Jobs</span>
          </div>

          <div className="space-y-2">
            {recentJobs.slice(0, 5).map((job) => (
              <div
                key={job.id}
                className="p-2 rounded-lg bg-surface-950/60 border border-surface-800/80 text-xs flex items-center justify-between"
              >
                <div className="min-w-0 pr-2">
                  <p className="text-gray-200 font-medium truncate text-[11px]">
                    {job.user_prompt || `Job #${job.id}`}
                  </p>
                  <p className="text-surface-500 text-[10px]">
                    {new Date(job.created_at).toLocaleTimeString()}
                  </p>
                </div>
                <span
                  className={`text-[9px] px-1.5 py-0.5 rounded font-mono ${
                    job.status === "completed"
                      ? "text-emerald-400 bg-emerald-500/10"
                      : job.status === "failed"
                      ? "text-red-400 bg-red-500/10"
                      : "text-brand-400 bg-brand-500/10"
                  }`}
                >
                  {job.status}
                </span>
              </div>
            ))}

            {recentJobs.length === 0 && (
              <p className="text-xs text-surface-500 text-center py-2">
                No recent jobs
              </p>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
