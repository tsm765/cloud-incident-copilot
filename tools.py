import json

from database import (
    list_resources,
    get_instance_status,
    get_recent_metrics,
    get_active_alarms,
    get_recent_events,
    create_incident,
)
list_resources_function = {
    "name": "list_resources",
    "description": "List all infrastructure resources in the simulated AWS environment, including their type, status and health.",
    "parameters": {
        "type": "object",
        "properties": {},
        "required": [],
        "additionalProperties": False
    }
}

get_instance_status_function = {
    "name": "get_instance_status",
    "description": "Get the current status and health of a specific EC2 instance.",
    "parameters": {
        "type": "object",
        "properties": {
            "instance_id": {
                "type": "string",
                "description": "The EC2 instance ID, for example i-demo002"
            }
        },
        "required": ["instance_id"],
        "additionalProperties": False
    }
}

get_recent_metrics_function = {
    "name": "get_recent_metrics",
    "description": "Get recent monitoring metrics for a resource. A specific metric can optionally be requested.",
    "parameters": {
        "type": "object",
        "properties": {
            "resource_id": {
                "type": "string",
                "description": "The resource ID to retrieve metrics for"
            },
            "metric_name": {
                "type": "string",
                "description": "Optional specific metric such as CPUUtilization or TargetResponseTime"
            }
        },
        "required": ["resource_id"],
        "additionalProperties": False
    }
}
get_active_alarms_function = {
    "name": "get_active_alarms",
    "description": "Get all CloudWatch-style alarms currently in the ALARM state.",
    "parameters": {
        "type": "object",
        "properties": {},
        "required": [],
        "additionalProperties": False
    }
}

get_recent_events_function = {
    "name": "get_recent_events",
    "description": "Get recent operational events such as deployments, health check failures and infrastructure events. Optionally filter by resource.",
    "parameters": {
        "type": "object",
        "properties": {
            "resource_id": {
                "type": "string",
                "description": "Optional resource ID to filter events by"
            }
        },
        "required": [],
        "additionalProperties": False
    }
}

create_incident_function = {
    "name": "create_incident",
    "description": "Create a new incident after a significant infrastructure or application problem has been identified.",
    "parameters": {
        "type": "object",
        "properties": {
            "title": {
                "type": "string",
                "description": "A concise title describing the incident"
            },
            "severity": {
                "type": "string",
                "enum": ["LOW", "MEDIUM", "HIGH", "CRITICAL"],
                "description": "The severity of the incident"
            },
            "related_resource_id": {
                "type": "string",
                "description": "The resource most closely related to the incident"
            },
            "summary": {
                "type": "string",
                "description": "A short evidence-based summary of the incident"
            }
        },
        "required": [
            "title",
            "severity",
            "related_resource_id",
            "summary"
        ],
        "additionalProperties": False
    }
}

tools = [
    {"type": "function", "function": list_resources_function},
    {"type": "function", "function": get_instance_status_function},
    {"type": "function", "function": get_recent_metrics_function},
    {"type": "function", "function": get_active_alarms_function},
    {"type": "function", "function": get_recent_events_function},
    {"type": "function", "function": create_incident_function}
]

def handle_tool_calls(message):
    responses = []

    for tool_call in message.tool_calls:

        arguments = json.loads(tool_call.function.arguments)
        function_name = tool_call.function.name

        print(f"\nTOOL CALLED: {function_name}")
        print(f"ARGUMENTS: {arguments}")

        if function_name == "list_resources":
            result = list_resources()

        elif function_name == "get_instance_status":
            result = get_instance_status(
                arguments["instance_id"]
            )

        elif function_name == "get_recent_metrics":
            result = get_recent_metrics(
                arguments["resource_id"],
                arguments.get("metric_name")
            )

        elif function_name == "get_active_alarms":
            result = get_active_alarms()

        elif function_name == "get_recent_events":
            result = get_recent_events(
                arguments.get("resource_id")
            )

        elif function_name == "create_incident":
            result = create_incident(
                arguments["title"],
                arguments["severity"],
                arguments["related_resource_id"],
                arguments["summary"]
            )

        else:
            result = {
                "error": f"Unknown tool: {function_name}"
            }

        print(f"RESULT: {result}")

        responses.append({
            "role": "tool",
            "content": json.dumps(result),
            "tool_call_id": tool_call.id
        })

    return responses

