import json
import re
from typing import Optional


def parse_cloud_flow_definition(clientdata: Optional[str]) -> dict:
    """Parse cloud flow clientdata JSON to extract dependencies.

    Returns:
        {
            "desktop_flow_ids": ["guid1", "guid2", ...],
            "has_script_dependency": bool,
            "connection_references": {},
            "action_count": int
        }
    """
    result = {
        "desktop_flow_ids": [],
        "has_script_dependency": False,
        "connection_references": {},
        "action_count": 0,
    }

    if not clientdata:
        return result

    try:
        data = json.loads(clientdata)
    except (json.JSONDecodeError, TypeError):
        return result

    props = data.get("properties", data)
    result["connection_references"] = props.get("connectionReferences", {})

    definition = props.get("definition", {})
    actions = definition.get("actions", {})

    _walk_actions(actions, result)

    return result


# Parameter names known to hold desktop flow GUIDs
_DESKTOP_FLOW_PARAM_KEYS = {
    "uiflowid",
    "rundesktopflowrequest/desktopflowid",
    "desktopflowid",
    "workflowid",
}


def _walk_actions(actions: dict, result: dict) -> None:
    """Recursively walk the action tree to find dependencies."""
    if not isinstance(actions, dict):
        return

    for action_name, action_def in actions.items():
        if not isinstance(action_def, dict):
            continue

        result["action_count"] += 1
        action_type = action_def.get("type", "")
        inputs = action_def.get("inputs", {})
        if not isinstance(inputs, dict):
            inputs = {}

        # --- Desktop flow via OpenApiConnection (shared_uiflow connector) ---
        if action_type == "OpenApiConnection":
            host = inputs.get("host", {})
            if not isinstance(host, dict):
                host = {}

            api_id = str(host.get("apiId", ""))
            operation_id = str(host.get("operationId", ""))
            connection_name = str(host.get("connectionName", ""))

            if "shared_uiflow" in api_id or "uiflow" in connection_name.lower():
                params = inputs.get("parameters", {})
                if isinstance(params, dict):
                    for key, val in params.items():
                        if key.lower() in _DESKTOP_FLOW_PARAM_KEYS:
                            clean_id = _extract_guid(str(val))
                            if clean_id and clean_id not in result["desktop_flow_ids"]:
                                result["desktop_flow_ids"].append(clean_id)

            # Script dependency: Dataverse CreateRecord targeting workqueueitems
            if operation_id in ("CreateRecord", "AddRow", "CreateRecord_V2"):
                params = inputs.get("parameters", {})
                if isinstance(params, dict):
                    entity_name = str(params.get("entityName", ""))
                    if entity_name == "workqueueitems":
                        result["has_script_dependency"] = True

        # --- Desktop flow via HTTP action (RunDesktopFlow API call) ---
        if action_type == "Http":
            uri = str(inputs.get("uri", ""))
            if "RunDesktopFlow" in uri:
                # The desktop flow ID is in the URI as workflows({id})/RunDesktopFlow
                # Often dynamic: workflows(@{variables('flow_id')})/RunDesktopFlow
                guid = _extract_guid(uri)
                if guid and guid not in result["desktop_flow_ids"]:
                    result["desktop_flow_ids"].append(guid)
                # Mark as having dynamic desktop flow dependency even if no static GUID
                if not guid and "workflow" in uri.lower():
                    result["_has_dynamic_desktop_dep"] = True

        # --- OpenApiConnectionWebhook and other types ---
        if action_type in ("OpenApiConnectionWebhook", "ApiConnection"):
            host = inputs.get("host", {})
            if isinstance(host, dict):
                api_id = str(host.get("apiId", ""))
                if "shared_uiflow" in api_id:
                    params = inputs.get("parameters", {})
                    if isinstance(params, dict):
                        for key, val in params.items():
                            if key.lower() in _DESKTOP_FLOW_PARAM_KEYS:
                                clean_id = _extract_guid(str(val))
                                if clean_id and clean_id not in result["desktop_flow_ids"]:
                                    result["desktop_flow_ids"].append(clean_id)

        # Recurse into nested actions
        if "actions" in action_def and isinstance(action_def["actions"], dict):
            _walk_actions(action_def["actions"], result)
        if "else" in action_def and isinstance(action_def.get("else"), dict):
            else_actions = action_def["else"].get("actions", {})
            if isinstance(else_actions, dict):
                _walk_actions(else_actions, result)
        if "cases" in action_def and isinstance(action_def.get("cases"), dict):
            for case_def in action_def["cases"].values():
                if isinstance(case_def, dict) and "actions" in case_def:
                    _walk_actions(case_def["actions"], result)
        if action_type in ("Foreach", "Until"):
            if "actions" in action_def and isinstance(action_def["actions"], dict):
                _walk_actions(action_def["actions"], result)


def _extract_guid(value: str) -> Optional[str]:
    """Extract a GUID from a value that might contain OData expressions."""
    match = re.search(
        r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}",
        value.lower(),
    )
    return match.group(0) if match else None
