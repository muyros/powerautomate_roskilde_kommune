export type FlowStatus = "Draft" | "Activated" | "Suspended" | "Unknown";

export interface FlowSessionSummary {
  session_id: string;
  started_on?: string;
  completed_on?: string;
  status_code: number;
}

export interface DesktopFlowInfo {
  id: string;
  name: string;
  status: FlowStatus;
}

export interface CloudFlowOverview {
  id: string;
  name: string;
  status: FlowStatus;
  desktop_flow_dependencies: DesktopFlowInfo[];
  has_script_dependency: boolean;
  last_run?: FlowSessionSummary;
  desktop_flow_last_runs: Record<string, FlowSessionSummary>;
  created_on?: string;
  modified_on?: string;
}

export interface ProcessOverviewResponse {
  cloud_flows: CloudFlowOverview[];
  total_cloud_flows: number;
  active_cloud_flows: number;
  total_desktop_flows: number;
  flows_with_desktop_deps: number;
  flows_with_script_deps: number;
}

// --- Flow Health types ---

export interface DailyFlowStats {
  date: string;
  total: number;
  failed: number;
  succeeded: number;
}

export interface FlowHealthEntry {
  id: string;
  name: string;
  total_runs: number;
  failed_runs: number;
  succeeded_runs: number;
  failure_rate: number;
  daily_stats: DailyFlowStats[];
  last_failure?: FlowSessionSummary;
}

export interface FlowHealthResponse {
  flows: FlowHealthEntry[];
  period_start: string;
  period_end: string;
  total_sessions: number;
  total_failures: number;
}

export const SESSION_STATUS_LABELS: Record<number, string> = {
  0: "NotSpecified",
  1: "Paused",
  2: "Running",
  3: "Waiting",
  4: "Succeeded",
  5: "Skipped",
  6: "Suspended",
  7: "Cancelled",
  8: "Failed",
  9: "Faulted",
  10: "TimedOut",
  11: "Aborted",
  12: "Ignored",
  13: "Deleted",
  14: "Terminated",
};
