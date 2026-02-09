import type { FlowSessionSummary } from "../types/workflow";
import { SESSION_STATUS_LABELS } from "../types/workflow";

interface Props {
  session?: FlowSessionSummary;
}

function formatDate(iso?: string): string {
  if (!iso) return "";
  const d = new Date(iso);
  return d.toLocaleString("da-DK", {
    day: "2-digit",
    month: "2-digit",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

function getStatusClass(code: number): string {
  if (code === 4) return "succeeded";
  if (code === 8) return "failed";
  if (code === 2) return "running";
  return "other";
}

function LastRunInfo({ session }: Props) {
  if (!session) {
    return <span className="last-run" style={{ color: "var(--text-muted)" }}>No runs</span>;
  }

  const label = SESSION_STATUS_LABELS[session.status_code] ?? "Unknown";
  const statusClass = getStatusClass(session.status_code);

  return (
    <span className="last-run">
      <span className="last-run-time">{formatDate(session.started_on)}</span>
      <span className={`last-run-status ${statusClass}`}>{label}</span>
    </span>
  );
}

export default LastRunInfo;
