import json
import pytest

from app.services.flow_parser import parse_cloud_flow_definition, _extract_guid


def test_extract_guid():
    assert _extract_guid("3c72e96e-7b4a-f011-877a-7ced8d155826") == "3c72e96e-7b4a-f011-877a-7ced8d155826"
    assert _extract_guid("some prefix 3c72e96e-7b4a-f011-877a-7ced8d155826 suffix") == "3c72e96e-7b4a-f011-877a-7ced8d155826"
    assert _extract_guid("no-guid-here") is None
    assert _extract_guid("") is None


def test_parse_empty():
    result = parse_cloud_flow_definition(None)
    assert result["desktop_flow_ids"] == []
    assert result["has_script_dependency"] is False

    result = parse_cloud_flow_definition("")
    assert result["desktop_flow_ids"] == []

    result = parse_cloud_flow_definition("not json")
    assert result["desktop_flow_ids"] == []


def test_parse_desktop_flow_dependency():
    clientdata = json.dumps({
        "properties": {
            "connectionReferences": {},
            "definition": {
                "actions": {
                    "Run_desktop_flow": {
                        "type": "OpenApiConnection",
                        "inputs": {
                            "host": {
                                "apiId": "/providers/Microsoft.PowerApps/apis/shared_uiflow",
                                "connectionName": "shared_uiflow_1",
                                "operationId": "CreateUIFlowRun",
                            },
                            "parameters": {
                                "runDesktopFlowRequest/desktopFlowId": "abcdef12-3456-7890-abcd-ef1234567890",
                            },
                        },
                    }
                }
            },
        }
    })
    result = parse_cloud_flow_definition(clientdata)
    assert "abcdef12-3456-7890-abcd-ef1234567890" in result["desktop_flow_ids"]
    assert result["has_script_dependency"] is False


def test_parse_script_dependency():
    clientdata = json.dumps({
        "properties": {
            "connectionReferences": {},
            "definition": {
                "actions": {
                    "Add_work_queue_item": {
                        "type": "OpenApiConnection",
                        "inputs": {
                            "host": {
                                "apiId": "/providers/Microsoft.PowerApps/apis/shared_commondataserviceforapps",
                                "operationId": "CreateRecord",
                            },
                            "parameters": {
                                "entityName": "workqueueitems",
                            },
                        },
                    }
                }
            },
        }
    })
    result = parse_cloud_flow_definition(clientdata)
    assert result["has_script_dependency"] is True
    assert result["desktop_flow_ids"] == []


def test_parse_nested_actions():
    clientdata = json.dumps({
        "properties": {
            "definition": {
                "actions": {
                    "Condition": {
                        "type": "If",
                        "actions": {
                            "Run_desktop_flow_if_true": {
                                "type": "OpenApiConnection",
                                "inputs": {
                                    "host": {
                                        "apiId": "/providers/Microsoft.PowerApps/apis/shared_uiflow",
                                        "operationId": "CreateUIFlowRun",
                                    },
                                    "parameters": {
                                        "runDesktopFlowRequest/desktopFlowId": "11111111-2222-3333-4444-555555555555",
                                    },
                                },
                            }
                        },
                        "else": {
                            "actions": {
                                "Run_desktop_flow_if_false": {
                                    "type": "OpenApiConnection",
                                    "inputs": {
                                        "host": {
                                            "apiId": "/providers/Microsoft.PowerApps/apis/shared_uiflow",
                                            "operationId": "CreateUIFlowRun",
                                        },
                                        "parameters": {
                                            "runDesktopFlowRequest/desktopFlowId": "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee",
                                        },
                                    },
                                }
                            }
                        },
                    }
                }
            },
        }
    })
    result = parse_cloud_flow_definition(clientdata)
    assert "11111111-2222-3333-4444-555555555555" in result["desktop_flow_ids"]
    assert "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee" in result["desktop_flow_ids"]


def test_no_duplicate_desktop_flow_ids():
    clientdata = json.dumps({
        "properties": {
            "definition": {
                "actions": {
                    "Run_1": {
                        "type": "OpenApiConnection",
                        "inputs": {
                            "host": {"apiId": "shared_uiflow", "operationId": "CreateUIFlowRun"},
                            "parameters": {"runDesktopFlowRequest/desktopFlowId": "abcdef12-3456-7890-abcd-ef1234567890"},
                        },
                    },
                    "Run_2": {
                        "type": "OpenApiConnection",
                        "inputs": {
                            "host": {"apiId": "shared_uiflow", "operationId": "CreateUIFlowRun"},
                            "parameters": {"runDesktopFlowRequest/desktopFlowId": "abcdef12-3456-7890-abcd-ef1234567890"},
                        },
                    },
                }
            },
        }
    })
    result = parse_cloud_flow_definition(clientdata)
    assert len(result["desktop_flow_ids"]) == 1
