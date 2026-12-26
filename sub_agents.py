import json

from dotenv import load_dotenv
from langchain_core.messages import HumanMessage, SystemMessage, ToolMessage
from langchain_openai import ChatOpenAI

import database
from tools import tools

load_dotenv(override=True)

MODEL = "gpt-4.1-mini"

HEALTH_TOOLS = ["list_resources", "get_instance_status", "get_recent_metrics"]

HEALTH_PROMPT = """
You are the Health & Metrics investigator for a simulated AWS environment.

Get metrics for every resource, without filtering by metric name.
If a resource has no metrics, say so instead of assuming it is normal.

Use your tools to check resource health and metrics.
Report only what the data shows: resource IDs, values and timestamps.
Say which resources look normal as well as which do not.
You cannot see alarms, events or deployments, so do not guess the cause.
Keep the report short.
"""


def run_sub_agent(system_prompt, tool_names, question, max_rounds=5):
    allowed = [t for t in tools if t["function"]["name"] in tool_names]
    llm = ChatOpenAI(model=MODEL).bind_tools(allowed)

    messages = [SystemMessage(system_prompt), HumanMessage(question)]

    for _ in range(max_rounds):
        reply = llm.invoke(messages)
        messages.append(reply)

        if not reply.tool_calls:
            return reply.content

        for call in reply.tool_calls:
            print(f"TOOL CALLED: {call['name']} {call['args']}")

            if call["name"] in tool_names:
                result = getattr(database, call["name"])(**call["args"])
            else:
                result = {"error": f"Tool not allowed: {call['name']}"}

            messages.append(
                ToolMessage(content=json.dumps(result), tool_call_id=call["id"])
            )

    return "Stopped early: tool limit reached before the report was finished."


def health_metrics_agent(state):
    report = run_sub_agent(HEALTH_PROMPT, HEALTH_TOOLS, state["question"])
    return {"findings": [{"agent": "health_metrics", "report": report}]}

EVENTS_TOOLS = ["get_active_alarms", "get_recent_events"]

EVENTS_PROMPT = """
You are the Alarms & Events investigator for a simulated AWS environment.

Use your tools to check active alarms and recent operational events.
Get events for all resources, without filtering by resource.
Report what happened in time order, with resource IDs and timestamps.
You cannot see metrics or resource health, so do not guess the cause.
If there are no alarms or events, say so.
Keep the report short.
"""


def alarms_events_agent(state):
    report = run_sub_agent(EVENTS_PROMPT, EVENTS_TOOLS, state["question"])
    return {"findings": [{"agent": "alarms_events", "report": report}]}

if __name__ == "__main__":
    from scenarios import load_scenario

    load_scenario("BAD_DEPLOYMENT")
    state = {"question": "Investigate the current environment."}

    for agent in (health_metrics_agent, alarms_events_agent):
        finding = agent(state)["findings"][0]
        print(f"\n=== {finding['agent']} ===\n{finding['report']}\n")