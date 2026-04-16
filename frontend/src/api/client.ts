import axios from "axios";
import type { Finding, FindingsMeta } from "../types/findings";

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
  baseURL: "http://localhost:8000/api",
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
};
