from pydantic import BaseModel
from typing import Optional
from enum import Enum


class FlowStatus(str, Enum):
    DRAFT = "Draft"
    ACTIVATED = "Activated"
    SUSPENDED = "Suspended"
    UNKNOWN = "Unknown"


class FlowSessionSummary(BaseModel):
    session_id: str
    started_on: Optional[str] = None
    completed_on: Optional[str] = None
    status_code: int = 0

    @property
    def status_label(self) -> str:
        labels = {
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
        }
        return labels.get(self.status_code, "Unknown")


class DesktopFlowInfo(BaseModel):
    id: str
    name: str
    status: FlowStatus = FlowStatus.UNKNOWN


class CloudFlowOverview(BaseModel):
    id: str
    name: str
    status: FlowStatus
    desktop_flow_dependencies: list[DesktopFlowInfo] = []
    has_script_dependency: bool = False
    last_run: Optional[FlowSessionSummary] = None
    desktop_flow_last_runs: dict[str, FlowSessionSummary] = {}
    created_on: Optional[str] = None
    modified_on: Optional[str] = None


class ProcessOverviewResponse(BaseModel):
    cloud_flows: list[CloudFlowOverview]
    total_cloud_flows: int
    active_cloud_flows: int
    total_desktop_flows: int
    flows_with_desktop_deps: int
    flows_with_script_deps: int


# --- Flow Health models ---


class DailyFlowStats(BaseModel):
    date: str  # YYYY-MM-DD
    total: int = 0
    failed: int = 0
    succeeded: int = 0


class FlowHealthEntry(BaseModel):
    id: str
    name: str
    total_runs: int = 0
    failed_runs: int = 0
    succeeded_runs: int = 0
    failure_rate: float = 0.0
    daily_stats: list[DailyFlowStats] = []
    last_failure: Optional[FlowSessionSummary] = None


class FlowHealthResponse(BaseModel):
    flows: list[FlowHealthEntry]
    period_start: str
    period_end: str
    total_sessions: int
    total_failures: int
