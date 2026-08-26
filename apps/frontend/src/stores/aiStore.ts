/**
 * AI Excel Studio — AI Command State Store
 *
 * Zustand store managing AI conversations, prompt plans, active job execution,
 * real-time polling, and step-by-step progress tracking.
 */

import { create } from "zustand";
import type { AIConversation, AIMessage, ExecutionPlan, Job } from "@shared-types";
import { apiClient } from "../services/api";

interface AIState {
  conversation: AIConversation | null;
  messages: AIMessage[];
  isThinking: boolean;
  isGeneratingPlan: boolean;
  isExecutingJob: boolean;

  activePlan: ExecutionPlan | null;
  activeJob: Job | null;
  recentJobs: Job[];
  errorMessage: string | null;

  // Actions
  loadConversation: (projectId: number) => Promise<void>;
  sendMessage: (
    projectId: number,
    text: string,
    context?: Record<string, unknown>
  ) => Promise<void>;
  generatePlan: (
    projectId: number,
    prompt: string,
    context?: Record<string, unknown>
  ) => Promise<ExecutionPlan | null>;
  executeJob: (
    projectId: number,
    prompt: string,
    context?: Record<string, unknown>,
    autoRun?: boolean
  ) => Promise<Job | null>;
  confirmJob: (jobId: number) => Promise<void>;
  cancelJob: (jobId: number) => Promise<void>;
  pollJobStatus: (jobId: number) => Promise<Job | null>;
  loadRecentJobs: (projectId: number) => Promise<void>;
  clearActivePlan: () => void;
  clearError: () => void;
}

export const useAIStore = create<AIState>((set, get) => ({
  conversation: null,
  messages: [],
  isThinking: false,
  isGeneratingPlan: false,
  isExecutingJob: false,

  activePlan: null,
  activeJob: null,
  recentJobs: [],
  errorMessage: null,

  loadConversation: async (projectId: number) => {
    try {
      const conv = await apiClient.getAIConversation(projectId);
      set({ conversation: conv, messages: conv.messages || [] });
    } catch (err: unknown) {
      console.error("Failed to load conversation", err);
    }
  },

  sendMessage: async (
    projectId: number,
    text: string,
    context?: Record<string, unknown>
  ) => {
    const { conversation, messages } = get();
    // Optimistically add user message
    const tempUserMsg: AIMessage = {
      id: Date.now(),
      uuid: `temp-${Date.now()}`,
      conversation_id: conversation?.id || 1,
      role: "user",
      content: text,
      created_at: new Date().toISOString(),
    };

    set({
      messages: [...messages, tempUserMsg],
      isThinking: true,
      errorMessage: null,
    });

    try {
      const assistantMsg = await apiClient.sendAIChat({
        project_id: projectId,
        conversation_id: conversation?.id,
        message: text,
        context,
      });

      set((state) => ({
        messages: [...state.messages, assistantMsg],
        isThinking: false,
      }));
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : "Failed to send message";
      set({ isThinking: false, errorMessage: msg });
    }
  },

  generatePlan: async (
    projectId: number,
    prompt: string,
    context?: Record<string, unknown>
  ) => {
    set({ isGeneratingPlan: true, errorMessage: null });
    try {
      const plan = await apiClient.generateAIPlan({
        project_id: projectId,
        prompt,
        context,
      });
      set({ activePlan: plan, isGeneratingPlan: false });
      return plan;
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : "Failed to generate plan";
      set({ isGeneratingPlan: false, errorMessage: msg });
      return null;
    }
  },

  executeJob: async (
    projectId: number,
    prompt: string,
    context?: Record<string, unknown>,
    autoRun: boolean = true
  ) => {
    set({ isExecutingJob: true, errorMessage: null });
    try {
      const job = await apiClient.submitJob({
        project_id: projectId,
        user_prompt: prompt,
        context,
        auto_run: autoRun,
      });

      set({ activeJob: job, activePlan: job.plan_json || null });

      // If job is running or queued, start polling
      if (job.status === "running" || job.status === "queued") {
        await get().pollJobStatus(job.id);
      } else {
        set({ isExecutingJob: false });
      }

      await get().loadRecentJobs(projectId);
      return job;
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : "Failed to submit job";
      set({ isExecutingJob: false, errorMessage: msg });
      return null;
    }
  },

  confirmJob: async (jobId: number) => {
    set({ isExecutingJob: true, errorMessage: null });
    try {
      const job = await apiClient.confirmJob(jobId);
      set({ activeJob: job });

      if (job.status === "running" || job.status === "queued") {
        await get().pollJobStatus(job.id);
      } else {
        set({ isExecutingJob: false });
      }
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : "Failed to confirm job";
      set({ isExecutingJob: false, errorMessage: msg });
    }
  },

  cancelJob: async (jobId: number) => {
    try {
      const job = await apiClient.cancelJob(jobId);
      set({ activeJob: job, isExecutingJob: false });
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : "Failed to cancel job";
      set({ errorMessage: msg });
    }
  },

  pollJobStatus: async (jobId: number) => {
    let currentJob: Job | null = null;
    const maxPolls = 60; // 60 * 500ms = 30 seconds max
    for (let i = 0; i < maxPolls; i++) {
      try {
        currentJob = await apiClient.getJob(jobId);
        set({ activeJob: currentJob });

        if (
          currentJob.status === "completed" ||
          currentJob.status === "failed" ||
          currentJob.status === "cancelled" ||
          currentJob.status === "awaiting_confirmation"
        ) {
          break;
        }
      } catch (err) {
        console.error("Poll error", err);
        break;
      }
      await new Promise((resolve) => setTimeout(resolve, 500));
    }
    set({ isExecutingJob: false });
    return currentJob;
  },

  loadRecentJobs: async (projectId: number) => {
    try {
      const jobs = await apiClient.listProjectJobs(projectId);
      set({ recentJobs: jobs });
    } catch (err) {
      console.error("Failed to load recent jobs", err);
    }
  },

  clearActivePlan: () => set({ activePlan: null }),
  clearError: () => set({ errorMessage: null }),
}));
