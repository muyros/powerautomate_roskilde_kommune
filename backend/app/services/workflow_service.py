from datetime import datetime, timedelta, timezone
from collections import defaultdict
from typing import Optional

from app.services.dataverse_client import DataverseClient
from app.services.flow_parser import parse_cloud_flow_definition
from app.models.workflows import (
    CloudFlowOverview,
    DesktopFlowInfo,
    FlowStatus,
    FlowSessionSummary,
    ProcessOverviewResponse,
    FlowHealthEntry,
    FlowHealthResponse,
    DailyFlowStats,
)


def _map_flow_status(statecode: Optional[int]) -> FlowStatus:
    mapping = {
        0: FlowStatus.DRAFT,
        1: FlowStatus.ACTIVATED,
        2: FlowStatus.SUSPENDED,
    }
    return mapping.get(statecode, FlowStatus.UNKNOWN)


class WorkflowService:
    def __init__(self):
        self.client = DataverseClient()

    async def get_process_overview(self) -> ProcessOverviewResponse:
        """Build the complete process overview with dependencies and run history."""

        # 1. Fetch all cloud flows (category=5)
        cloud_flows = await self.client.query_table(
            table_name="workflows",
            select="workflowid,name,statecode,statuscode,category,clientdata,createdon,modifiedon",
            filter="category eq 5",
        )

        # 2. Fetch all desktop flows (category=6) for name lookup
        desktop_flows = await self.client.query_table(
            table_name="workflows",
            select="workflowid,name,statecode,createdon,modifiedon",
            filter="category eq 6",
        )
        desktop_flow_map = {df["workflowid"]: df for df in desktop_flows}

        # 3. Fetch latest flow sessions for each workflow (last 28 days)
        cutoff = (datetime.now(timezone.utc) - timedelta(days=28)).strftime(
            "%Y-%m-%dT%H:%M:%SZ"
        )
        flow_sessions = await self.client.query_table(
            table_name="flowsessions",
            select="flowsessionid,_regardingobjectid_value,startedon,completedon,statuscode,statecode",
            filter=f"createdon ge {cutoff}",
            orderby="startedon desc",
        )

        # Build map: workflow_id -> latest session
        latest_sessions: dict[str, dict] = {}
        for session in flow_sessions:
            wf_id = session.get("_regardingobjectid_value")
            if wf_id and wf_id not in latest_sessions:
                latest_sessions[wf_id] = session

        # 4. Parse each cloud flow and build the overview
        overviews = []
        flows_with_desktop_deps = 0
        flows_with_script_deps = 0

        for cf in cloud_flows:
            wf_id = cf["workflowid"]

            deps = parse_cloud_flow_definition(cf.get("clientdata"))

            # Resolve desktop flow names
            desktop_deps = []
            for df_id in deps["desktop_flow_ids"]:
                df_info = desktop_flow_map.get(df_id)
                desktop_deps.append(
                    DesktopFlowInfo(
                        id=df_id,
                        name=df_info["name"] if df_info else f"Unknown ({df_id[:8]}...)",
                        status=_map_flow_status(df_info["statecode"]) if df_info else FlowStatus.UNKNOWN,
                    )
                )

            if desktop_deps:
                flows_with_desktop_deps += 1
            if deps["has_script_dependency"]:
                flows_with_script_deps += 1

            # Get last run info for cloud flow
            cloud_session = latest_sessions.get(wf_id)
            cloud_last_run = None
            if cloud_session:
                cloud_last_run = FlowSessionSummary(
                    session_id=cloud_session["flowsessionid"],
                    started_on=cloud_session.get("startedon"),
                    completed_on=cloud_session.get("completedon"),
                    status_code=cloud_session.get("statuscode", 0),
                )

            # Get last run info for each desktop flow dependency
            desktop_last_runs = {}
            for df_dep in desktop_deps:
                df_session = latest_sessions.get(df_dep.id)
                if df_session:
                    desktop_last_runs[df_dep.id] = FlowSessionSummary(
                        session_id=df_session["flowsessionid"],
                        started_on=df_session.get("startedon"),
                        completed_on=df_session.get("completedon"),
                        status_code=df_session.get("statuscode", 0),
                    )

            overviews.append(
                CloudFlowOverview(
                    id=wf_id,
                    name=cf.get("name", "Unnamed"),
                    status=_map_flow_status(cf.get("statecode")),
                    desktop_flow_dependencies=desktop_deps,
                    has_script_dependency=deps["has_script_dependency"],
                    last_run=cloud_last_run,
                    desktop_flow_last_runs=desktop_last_runs,
                    created_on=cf.get("createdon"),
                    modified_on=cf.get("modifiedon"),
                )
            )

        active_count = sum(1 for o in overviews if o.status == FlowStatus.ACTIVATED)

        return ProcessOverviewResponse(
            cloud_flows=overviews,
            total_cloud_flows=len(overviews),
            active_cloud_flows=active_count,
            total_desktop_flows=len(desktop_flows),
            flows_with_desktop_deps=flows_with_desktop_deps,
            flows_with_script_deps=flows_with_script_deps,
        )

    async def get_flow_health(self) -> FlowHealthResponse:
        """Build flow health report: failure analysis over last 28 days."""

        now = datetime.now(timezone.utc)
        period_start = now - timedelta(days=28)
        cutoff = period_start.strftime("%Y-%m-%dT%H:%M:%SZ")

        # 1. Fetch all desktop flows for name lookup
        desktop_flows = await self.client.query_table(
            table_name="workflows",
            select="workflowid,name,statecode",
            filter="category eq 6",
        )
        desktop_flow_map = {df["workflowid"]: df for df in desktop_flows}
        desktop_flow_ids = set(desktop_flow_map.keys())

        # 2. Fetch all flow sessions in the last 28 days
        flow_sessions = await self.client.query_table(
            table_name="flowsessions",
            select="flowsessionid,_regardingobjectid_value,startedon,completedon,statuscode",
            filter=f"createdon ge {cutoff}",
            orderby="startedon desc",
        )

        # 3. Filter to desktop flow sessions only and aggregate
        # Per-flow aggregation
        flow_stats: dict[str, dict] = defaultdict(
            lambda: {
                "total": 0,
                "failed": 0,
                "succeeded": 0,
                "daily": defaultdict(lambda: {"total": 0, "failed": 0, "succeeded": 0}),
                "last_failure": None,
            }
        )

        total_sessions = 0
        total_failures = 0

        for session in flow_sessions:
            wf_id = session.get("_regardingobjectid_value")
            if not wf_id or wf_id not in desktop_flow_ids:
                continue

            total_sessions += 1
            status_code = session.get("statuscode", 0)
            started_on = session.get("startedon", "")

            # Extract date for daily grouping
            date_str = started_on[:10] if started_on else "unknown"

            stats = flow_stats[wf_id]
            stats["total"] += 1
            stats["daily"][date_str]["total"] += 1

            if status_code == 8:  # Failed
                stats["failed"] += 1
                stats["daily"][date_str]["failed"] += 1
                total_failures += 1
                if stats["last_failure"] is None:
                    stats["last_failure"] = session
            elif status_code == 4:  # Succeeded
                stats["succeeded"] += 1
                stats["daily"][date_str]["succeeded"] += 1

        # 4. Build response entries
        # Generate all 28 dates for consistent timeline
        all_dates = []
        for i in range(28):
            d = period_start + timedelta(days=i)
            all_dates.append(d.strftime("%Y-%m-%d"))

        entries = []
        for wf_id, stats in flow_stats.items():
            df_info = desktop_flow_map.get(wf_id, {})
            failure_rate = stats["failed"] / stats["total"] if stats["total"] > 0 else 0.0

            daily_stats = []
            for date_str in all_dates:
                day = stats["daily"].get(date_str, {"total": 0, "failed": 0, "succeeded": 0})
                daily_stats.append(
                    DailyFlowStats(
                        date=date_str,
                        total=day["total"],
                        failed=day["failed"],
                        succeeded=day["succeeded"],
                    )
                )

            last_failure = None
            if stats["last_failure"]:
                s = stats["last_failure"]
                last_failure = FlowSessionSummary(
                    session_id=s["flowsessionid"],
                    started_on=s.get("startedon"),
                    completed_on=s.get("completedon"),
                    status_code=s.get("statuscode", 0),
                )

            entries.append(
                FlowHealthEntry(
                    id=wf_id,
                    name=df_info.get("name", f"Unknown ({wf_id[:8]}...)"),
                    total_runs=stats["total"],
                    failed_runs=stats["failed"],
                    succeeded_runs=stats["succeeded"],
                    failure_rate=round(failure_rate, 4),
                    daily_stats=daily_stats,
                    last_failure=last_failure,
                )
            )

        # Sort by failure count descending
        entries.sort(key=lambda e: e.failed_runs, reverse=True)

        return FlowHealthResponse(
            flows=entries,
            period_start=period_start.strftime("%Y-%m-%d"),
            period_end=now.strftime("%Y-%m-%d"),
            total_sessions=total_sessions,
            total_failures=total_failures,
        )
