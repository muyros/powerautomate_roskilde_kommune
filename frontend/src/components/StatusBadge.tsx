import type { FlowStatus } from "../types/workflow";

interface Props {
  status: FlowStatus;
}

function StatusBadge({ status }: Props) {
  const className = status.toLowerCase();
  return <span className={`status-badge ${className}`}>{status}</span>;
}

export default StatusBadge;
