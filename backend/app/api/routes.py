from fastapi import APIRouter, HTTPException

from app.models.workflows import ProcessOverviewResponse, FlowHealthResponse
from app.services.workflow_service import WorkflowService
from app.services.dataverse_client import DataverseClient

router = APIRouter(prefix="/api", tags=["overview"])


@router.get("/health")
async def health_check():
    return {"status": "healthy"}


# --- Process Overview ---


@router.get("/process-overview", response_model=ProcessOverviewResponse)
async def get_process_overview():
    """Cloud flows with desktop flow deps, script deps, status, and last run info."""
    service = WorkflowService()
    return await service.get_process_overview()


# --- Flow Health ---


@router.get("/flow-health", response_model=FlowHealthResponse)
async def get_flow_health():
    """Desktop flow failure analysis with 28-day timeline."""
    service = WorkflowService()
    return await service.get_flow_health()


# --- Debug Endpoints ---


@router.get("/debug/cloud-flows")
async def debug_cloud_flows():
    """List all cloud flows (id + name) for discovery."""
    client = DataverseClient()
    flows = await client.query_table(
        table_name="workflows",
        select="workflowid,name,statecode,category",
        filter="category eq 5",
    )
    return [
        {
            "id": f["workflowid"],
            "name": f.get("name", "Unnamed"),
            "statecode": f.get("statecode"),
        }
        for f in flows
    ]


@router.get("/debug/desktop-flows")
async def debug_desktop_flows():
    """List all desktop flows (id + name) for discovery."""
    client = DataverseClient()
    flows = await client.query_table(
        table_name="workflows",
        select="workflowid,name,statecode,category",
        filter="category eq 6",
    )
    return [
        {
            "id": f["workflowid"],
            "name": f.get("name", "Unnamed"),
            "statecode": f.get("statecode"),
        }
        for f in flows
    ]


@router.get("/debug/flow-definition/{workflow_id}")
async def debug_flow_definition(workflow_id: str):
    """Return raw clientdata JSON for a specific workflow (for parser debugging)."""
    client = DataverseClient()
    try:
        record = await client.get_single(
            table_name="workflows",
            record_id=workflow_id,
            select="workflowid,name,category,clientdata",
        )
    except Exception as e:
        raise HTTPException(status_code=404, detail=f"Workflow not found: {e}")

    import json

    clientdata_raw = record.get("clientdata")
    clientdata_parsed = None
    if clientdata_raw:
        try:
            clientdata_parsed = json.loads(clientdata_raw)
        except json.JSONDecodeError:
            pass

    from app.services.flow_parser import parse_cloud_flow_definition

    parsed_deps = parse_cloud_flow_definition(clientdata_raw)

    return {
        "workflow_id": record.get("workflowid"),
        "name": record.get("name"),
        "category": record.get("category"),
        "clientdata_parsed": clientdata_parsed,
        "extracted_dependencies": parsed_deps,
    }


# --- Future Placeholders ---


@router.get("/dependencies/desktop-flows")
async def get_desktop_flow_dependencies():
    raise HTTPException(status_code=501, detail="Not implemented yet")


@router.get("/dependencies/orphaned-desktop-flows")
async def get_orphaned_desktop_flows():
    raise HTTPException(status_code=501, detail="Not implemented yet")


@router.get("/connections/unused")
async def get_unused_connections():
    raise HTTPException(status_code=501, detail="Not implemented yet")


@router.get("/connections/references")
async def get_connection_references():
    raise HTTPException(status_code=501, detail="Not implemented yet")
