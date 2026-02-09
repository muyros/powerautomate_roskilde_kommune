import { useState, useEffect, useMemo } from "react";
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  Legend,
  ResponsiveContainer,
  CartesianGrid,
} from "recharts";
import { api } from "../api/client";
import type { FlowHealthResponse, FlowHealthEntry } from "../types/workflow";
import LastRunInfo from "../components/LastRunInfo";
import Loading from "../components/Loading";

function FlowHealth() {
  const [data, setData] = useState<FlowHealthResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [search, setSearch] = useState("");
  const [minFailures, setMinFailures] = useState(0);
  const [selectedFlow, setSelectedFlow] = useState<string | null>(null);

  useEffect(() => {
    api
      .getFlowHealth()
      .then(setData)
      .catch((err) => setError(err.message || "Failed to load data"))
      .finally(() => setLoading(false));
  }, []);

  const filtered = useMemo(() => {
    if (!data) return [];
    let flows = data.flows;

    if (search) {
      const q = search.toLowerCase();
      flows = flows.filter((f) => f.name.toLowerCase().includes(q));
    }

    if (minFailures > 0) {
      flows = flows.filter((f) => f.failed_runs >= minFailures);
    }

    return flows;
  }, [data, search, minFailures]);

  // Build aggregated chart data for top 10 most-failing flows
  const chartData = useMemo(() => {
    if (!data || filtered.length === 0) return [];

    const topFlows = filtered.slice(0, 10);
    const flowForChart = selectedFlow
      ? filtered.find((f) => f.id === selectedFlow)
      : null;

    const targetFlows = flowForChart ? [flowForChart] : topFlows;

    // Build per-day aggregation
    const dayMap: Record<string, { date: string; failed: number; succeeded: number }> = {};

    for (const flow of targetFlows) {
      for (const day of flow.daily_stats) {
        if (!dayMap[day.date]) {
          dayMap[day.date] = { date: day.date, failed: 0, succeeded: 0 };
        }
        dayMap[day.date].failed += day.failed;
        dayMap[day.date].succeeded += day.succeeded;
      }
    }

    return Object.values(dayMap).sort((a, b) => a.date.localeCompare(b.date));
  }, [data, filtered, selectedFlow]);

  if (loading) return <Loading message="Loading flow health data..." />;
  if (error) return <div className="error-container">{error}</div>;
  if (!data) return null;

  const overallFailureRate =
    data.total_sessions > 0
      ? ((data.total_failures / data.total_sessions) * 100).toFixed(1)
      : "0.0";

  return (
    <div>
      <h1 className="page-title">Flow Health</h1>
      <p style={{ color: "var(--text-muted)", marginBottom: 24, fontSize: 14 }}>
        Desktop flow failure analysis &middot; {data.period_start} to{" "}
        {data.period_end} (28 days)
      </p>

      <div className="summary-cards">
        <div className="summary-card">
          <div className="summary-card-label">Total Sessions (28d)</div>
          <div className="summary-card-value blue">{data.total_sessions}</div>
        </div>
        <div className="summary-card">
          <div className="summary-card-label">Total Failures</div>
          <div className="summary-card-value red">{data.total_failures}</div>
        </div>
        <div className="summary-card">
          <div className="summary-card-label">Overall Failure Rate</div>
          <div className="summary-card-value orange">{overallFailureRate}%</div>
        </div>
        <div className="summary-card">
          <div className="summary-card-label">Flows with Failures</div>
          <div className="summary-card-value yellow">
            {data.flows.filter((f) => f.failed_runs > 0).length}
          </div>
        </div>
      </div>

      <div className="filters-bar">
        <input
          className="filter-input"
          type="text"
          placeholder="Search desktop flows..."
          value={search}
          onChange={(e) => setSearch(e.target.value)}
        />
        <input
          className="filter-input"
          type="number"
          placeholder="Min failures"
          min={0}
          style={{ minWidth: 140 }}
          value={minFailures || ""}
          onChange={(e) => setMinFailures(Number(e.target.value) || 0)}
        />
      </div>

      {filtered.length === 0 ? (
        <div className="no-data">No flows match the current filters.</div>
      ) : (
        <table className="data-table">
          <thead>
            <tr>
              <th>Desktop Flow</th>
              <th>Total Runs</th>
              <th>Failed</th>
              <th>Succeeded</th>
              <th>Failure Rate</th>
              <th>Last Failure</th>
            </tr>
          </thead>
          <tbody>
            {filtered.map((flow) => (
              <HealthRow
                key={flow.id}
                flow={flow}
                isSelected={selectedFlow === flow.id}
                onSelect={() =>
                  setSelectedFlow((s) => (s === flow.id ? null : flow.id))
                }
              />
            ))}
          </tbody>
        </table>
      )}

      {chartData.length > 0 && (
        <div className="chart-section">
          <h3>
            28-Day Timeline
            {selectedFlow && (
              <span
                style={{
                  fontSize: 13,
                  color: "var(--text-muted)",
                  fontWeight: 400,
                  marginLeft: 8,
                }}
              >
                (showing selected flow &middot;{" "}
                <button
                  onClick={() => setSelectedFlow(null)}
                  style={{
                    background: "none",
                    border: "none",
                    color: "var(--accent-blue)",
                    cursor: "pointer",
                    fontSize: 13,
                    padding: 0,
                  }}
                >
                  show all
                </button>
                )
              </span>
            )}
            {!selectedFlow && (
              <span
                style={{
                  fontSize: 13,
                  color: "var(--text-muted)",
                  fontWeight: 400,
                  marginLeft: 8,
                }}
              >
                (top {Math.min(10, filtered.length)} flows aggregated &middot;
                click a row to isolate)
              </span>
            )}
          </h3>
          <div className="chart-container">
            <ResponsiveContainer width="100%" height={320}>
              <BarChart data={chartData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#2d3148" />
                <XAxis
                  dataKey="date"
                  tick={{ fill: "#9ca0b5", fontSize: 11 }}
                  tickFormatter={(d: string) => d.slice(5)}
                />
                <YAxis tick={{ fill: "#9ca0b5", fontSize: 11 }} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: "#1e2130",
                    border: "1px solid #2d3148",
                    borderRadius: 6,
                    color: "#e4e6f0",
                  }}
                />
                <Legend />
                <Bar
                  dataKey="succeeded"
                  stackId="a"
                  fill="#34d399"
                  name="Succeeded"
                />
                <Bar
                  dataKey="failed"
                  stackId="a"
                  fill="#f87171"
                  name="Failed"
                />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      )}
    </div>
  );
}

function HealthRow({
  flow,
  isSelected,
  onSelect,
}: {
  flow: FlowHealthEntry;
  isSelected: boolean;
  onSelect: () => void;
}) {
  const pct = (flow.failure_rate * 100).toFixed(1);
  return (
    <tr
      onClick={onSelect}
      style={{
        cursor: "pointer",
        backgroundColor: isSelected ? "var(--bg-hover)" : undefined,
      }}
    >
      <td style={{ fontWeight: isSelected ? 600 : 400 }}>{flow.name}</td>
      <td>{flow.total_runs}</td>
      <td style={{ color: flow.failed_runs > 0 ? "var(--accent-red)" : undefined }}>
        {flow.failed_runs}
      </td>
      <td style={{ color: "var(--accent-green)" }}>{flow.succeeded_runs}</td>
      <td>
        <div className="failure-rate-bar">
          <div className="failure-rate-track">
            <div
              className="failure-rate-fill"
              style={{ width: `${Math.min(flow.failure_rate * 100, 100)}%` }}
            />
          </div>
          <span className="failure-rate-text">{pct}%</span>
        </div>
      </td>
      <td>
        <LastRunInfo session={flow.last_failure} />
      </td>
    </tr>
  );
}

export default FlowHealth;
