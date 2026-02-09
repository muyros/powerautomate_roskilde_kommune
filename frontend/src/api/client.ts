import axios from "axios";
import type {
  ProcessOverviewResponse,
  FlowHealthResponse,
} from "../types/workflow";

const API_BASE = import.meta.env.VITE_API_URL ?? "http://localhost:8000";

const client = axios.create({
  baseURL: `${API_BASE}/api`,
  timeout: 120000,
});

export const api = {
  async getProcessOverview(): Promise<ProcessOverviewResponse> {
    const response = await client.get<ProcessOverviewResponse>(
      "/process-overview"
    );
    return response.data;
  },

  async getFlowHealth(): Promise<FlowHealthResponse> {
    const response = await client.get<FlowHealthResponse>("/flow-health");
    return response.data;
  },

  async healthCheck(): Promise<{ status: string }> {
    const response = await client.get<{ status: string }>("/health");
    return response.data;
  },
};
