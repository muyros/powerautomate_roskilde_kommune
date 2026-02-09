import { useState, useEffect, useMemo } from "react";
import { api } from "../api/client";
import type {
  ProcessOverviewResponse,
  CloudFlowOverview,
  FlowStatus,
} from "../types/workflow";
import StatusBadge from "../components/StatusBadge";
import LastRunInfo from "../components/LastRunInfo";
import Loading from "../components/Loading";

type SortKey =
  | "name"
  | "status"
  | "desktop_deps"
  | "script_dep"
  | "last_run";
type SortDir = "asc" | "desc";

function ProcessOverview() {
  const [data, setData] = useState<ProcessOverviewResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState<FlowStatus | "All">("All");
  const [sortKey, setSortKey] = useState<SortKey>("name");
  const [sortDir, setSortDir] = useState<SortDir>("asc");

  useEffect(() => {
    api
      .getProcessOverview()
      .then(setData)
      .catch((err) => setError(err.message || "Failed to load data"))
      .finally(() => setLoading(false));
  }, []);

  const handleSort = (key: SortKey) => {
    if (sortKey === key) {
      setSortDir((d) => (d === "asc" ? "desc" : "asc"));
    } else {
      setSortKey(key);
      setSortDir("asc");
    }
  };

  const sortIndicator = (key: SortKey) => {
    if (sortKey !== key) return <span className="sort-indicator">&uarr;&darr;</span>;
    return (
      <span className="sort-indicator">
        {sortDir === "asc" ? "\u25B2" : "\u25BC"}
      </span>
    );
  };

  const filtered = useMemo(() => {
    if (!data) return [];
    let flows = data.cloud_flows;

    if (search) {
      const q = search.toLowerCase();
      flows = flows.filter(
        (f) =>
          f.name.toLowerCase().includes(q) ||
          f.desktop_flow_dependencies.some((d) =>
            d.name.toLowerCase().includes(q)
          )
      );
    }

    if (statusFilter !== "All") {
      flows = flows.filter((f) => f.status === statusFilter);
    }

    const sorted = [...flows];
    sorted.sort((a, b) => {
      let cmp = 0;
      switch (sortKey) {
        case "name":
          cmp = a.name.localeCompare(b.name);
          break;
        case "status":
          cmp = a.status.localeCompare(b.status);
          break;
        case "desktop_deps":
          cmp =
            a.desktop_flow_dependencies.length -
            b.desktop_flow_dependencies.length;
          break;
        case "script_dep":
          cmp = Number(a.has_script_dependency) - Number(b.has_script_dependency);
          break;
        case "last_run":
          cmp = (a.last_run?.started_on ?? "").localeCompare(
            b.last_run?.started_on ?? ""
          );
          break;
      }
      return sortDir === "asc" ? cmp : -cmp;
    });

    return sorted;
  }, [data, search, statusFilter, sortKey, sortDir]);

  if (loading) return <Loading message="Loading process overview..." />;
  if (error) return <div className="error-container">{error}</div>;
  if (!data) return null;

  return (
    <div>
      <h1 className="page-title">Process Overview</h1>

      <div className="summary-cards">
        <div className="summary-card">
          <div className="summary-card-label">Total Cloud Flows</div>
          <div className="summary-card-value blue">{data.total_cloud_flows}</div>
        </div>
        <div className="summary-card">
          <div className="summary-card-label">Active Flows</div>
          <div className="summary-card-value green">
            {data.active_cloud_flows}
          </div>
        </div>
        <div className="summary-card">
          <div className="summary-card-label">With Desktop Deps</div>
          <div className="summary-card-value purple">
            {data.flows_with_desktop_deps}
          </div>
        </div>
        <div className="summary-card">
          <div className="summary-card-label">With Script Deps</div>
          <div className="summary-card-value orange">
            {data.flows_with_script_deps}
          </div>
        </div>
        <div className="summary-card">
          <div className="summary-card-label">Total Desktop Flows</div>
          <div className="summary-card-value yellow">
            {data.total_desktop_flows}
          </div>
        </div>
      </div>

      <div className="filters-bar">
        <input
          className="filter-input"
          type="text"
          placeholder="Search flows..."
          value={search}
          onChange={(e) => setSearch(e.target.value)}
        />
        <select
          className="filter-select"
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value as FlowStatus | "All")}
        >
          <option value="All">All Statuses</option>
          <option value="Activated">Activated</option>
          <option value="Draft">Draft</option>
          <option value="Suspended">Suspended</option>
        </select>
      </div>

      {filtered.length === 0 ? (
        <div className="no-data">No flows match the current filters.</div>
      ) : (
        <table className="data-table">
          <thead>
            <tr>
              <th onClick={() => handleSort("name")}>
                Cloud Flow {sortIndicator("name")}
              </th>
              <th onClick={() => handleSort("status")}>
                Status {sortIndicator("status")}
              </th>
              <th onClick={() => handleSort("desktop_deps")}>
                Desktop Flow Dependencies {sortIndicator("desktop_deps")}
              </th>
              <th onClick={() => handleSort("script_dep")}>
                Script Dep {sortIndicator("script_dep")}
              </th>
              <th onClick={() => handleSort("last_run")}>
                Last Cloud Run {sortIndicator("last_run")}
              </th>
              <th>Last Desktop Run</th>
            </tr>
          </thead>
          <tbody>
            {filtered.map((flow) => (
              <FlowRow key={flow.id} flow={flow} />
            ))}
          </tbody>
        </table>
      )}
    </div>
  );
}

function FlowRow({ flow }: { flow: CloudFlowOverview }) {
  return (
    <tr>
      <td>{flow.name}</td>
      <td>
        <StatusBadge status={flow.status} />
      </td>
      <td>
        <div className="dep-chips">
          {flow.desktop_flow_dependencies.length === 0 ? (
            <span style={{ color: "var(--text-muted)" }}>&mdash;</span>
          ) : (
            flow.desktop_flow_dependencies.map((dep) => (
              <span key={dep.id} className="dep-chip">
                {dep.name}
              </span>
            ))
          )}
        </div>
      </td>
      <td>
        {flow.has_script_dependency ? (
          <span className="dep-chip script">Script</span>
        ) : (
          <span style={{ color: "var(--text-muted)" }}>&mdash;</span>
        )}
      </td>
      <td>
        <LastRunInfo session={flow.last_run} />
      </td>
      <td>
        {flow.desktop_flow_dependencies.length === 0 ? (
          <span style={{ color: "var(--text-muted)" }}>&mdash;</span>
        ) : (
          flow.desktop_flow_dependencies.map((dep) => (
            <div key={dep.id} style={{ marginBottom: 2 }}>
              <span
                style={{
                  fontSize: 11,
                  color: "var(--text-muted)",
                  marginRight: 4,
                }}
              >
                {dep.name}:
              </span>
              <LastRunInfo session={flow.desktop_flow_last_runs[dep.id]} />
            </div>
          ))
        )}
      </td>
    </tr>
  );
}

export default ProcessOverview;
