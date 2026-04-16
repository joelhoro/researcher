import axios from "axios";
import type { Finding, FindingsMeta } from "../types/findings";

/** Dev: proxied via Vite (`/api` → backend). Prod/preview: set `VITE_API_BASE_URL` or default to localhost API. */
function apiBaseURL(): string {
  const fromEnv = import.meta.env.VITE_API_BASE_URL as string | undefined;
  if (typeof fromEnv === "string" && fromEnv.trim()) {
    return fromEnv.trim().replace(/\/$/, "");
  }
  if (import.meta.env.DEV) {
    return "/api";
  }
  return "http://localhost:8000/api";
}

export interface DocsManualSection {
  id: string;
  category: "manual" | "agent_spec";
  title: string;
  content: string;
}

export interface DocsManualResponse {
  sections: DocsManualSection[];
  content: string;
}

const client = axios.create({
  baseURL: apiBaseURL(),
  withCredentials: true,
});

export interface SupportChatMessage {
  id: string;
  user_id: string;
  role: string;
  content: string;
  created_at: string;
}

export interface SupportTicket {
  id: string;
  user_id: string;
  title: string;
  description: string;
  status: string;
  source: string;
  chat_message_id: string | null;
  created_at: string;
  updated_at: string;
}

export interface LlmUsageBreakdownRow {
  key: string;
  calls: number;
  input_tokens: number;
  output_tokens: number;
  errors?: number;
}

export interface LlmUsageAgentTaskRow {
  agent_role: string;
  task: string;
  calls: number;
  input_tokens: number;
  output_tokens: number;
}

export interface LlmUsageSummaryResponse {
  totals: { calls: number; input_tokens: number; output_tokens: number; errors: number };
  by_agent_role: LlmUsageBreakdownRow[];
  by_task: LlmUsageBreakdownRow[];
  by_actor_type: LlmUsageBreakdownRow[];
  by_principal: LlmUsageBreakdownRow[];
  by_day: LlmUsageBreakdownRow[];
  by_agent_role_and_task: LlmUsageAgentTaskRow[];
}

export interface LlmUsageEventRow {
  id: string;
  created_at: string;
  provider: string;
  actor_type: string;
  principal_id: string;
  acting_agent_role: string;
  task: string;
  turn_index: number;
  model: string | null;
  input_tokens: number | null;
  output_tokens: number | null;
  stop_reason: string | null;
  api_message_id: string | null;
  error: string | null;
}

export const api = {
  async getFindings(params?: { type?: string; ticker?: string; min_confidence?: number }) {
    const { data } = await client.get<Finding[]>("/findings", { params });
    return data;
  },
  async getFinding(id: string) {
    const { data } = await client.get<Finding>(`/findings/${id}`);
    return data;
  },
  async getChartData(id: string) {
    const { data } = await client.get<{ plotly_figure: Record<string, unknown> }>(`/findings/${id}/chartdata`);
    return data;
  },
  async getFindingsMeta() {
    const { data } = await client.get<FindingsMeta>("/findings/meta");
    return data;
  },
  async dismissFinding(id: string) {
    const { data } = await client.post<Finding>(`/findings/${id}/dismiss`);
    return data;
  },
  async runAgent(payload?: Record<string, unknown>) {
    const { data } = await client.post<{ run_id: string; status: string }>("/agent/run", payload ?? {});
    return data;
  },
  async getAgentRunStatus(runId: string) {
    const { data } = await client.get<{
      status: string;
      progress?: { done: number; total: number };
      started_at?: string;
      input?: Record<string, unknown>;
    }>(`/agent/status/${runId}`);
    return data;
  },
  async getDocsManual() {
    const { data } = await client.get<DocsManualResponse>("/docs/manual");
    return data;
  },
  async getSupportChatHistory() {
    const { data } = await client.get<{
      messages: SupportChatMessage[];
      session_context_hours: number;
    }>("/support/chat/history");
    return data;
  },
  async sendSupportMessage(content: string) {
    const { data } = await client.post<{
      assistant_message: SupportChatMessage;
      tickets_created: { id: string; title: string }[];
    }>("/support/chat/message", { content });
    return data;
  },
  async createSupportTicket(title: string, description: string) {
    const { data } = await client.post<{ ticket: SupportTicket }>("/support/tickets", { title, description });
    return data;
  },
  async getAdminLlmUsageSummary(adminKey: string) {
    const { data } = await client.get<LlmUsageSummaryResponse>("/admin/llm-usage/summary", {
      headers: { "X-Admin-Key": adminKey },
    });
    return data;
  },
  async getAdminLlmUsageEvents(adminKey: string, limit = 200) {
    const { data } = await client.get<{ events: LlmUsageEventRow[] }>("/admin/llm-usage/events", {
      headers: { "X-Admin-Key": adminKey },
      params: { limit },
    });
    return data;
  },
  async getAdminSupportTickets(adminKey: string) {
    const { data } = await client.get<{ tickets: SupportTicket[] }>("/admin/support/tickets", {
      headers: { "X-Admin-Key": adminKey },
    });
    return data;
  },
  async patchAdminSupportTicket(adminKey: string, ticketId: string, status: string) {
    const { data } = await client.patch<{ ticket: SupportTicket }>(`/admin/support/tickets/${ticketId}`, { status }, {
      headers: { "X-Admin-Key": adminKey },
    });
    return data;
  },
};
