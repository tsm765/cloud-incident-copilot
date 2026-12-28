from typing import Literal

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI
from langgraph.graph import END, START, StateGraph
from pydantic import BaseModel, Field

from state import InvestigationState
from sub_agents import MODEL, alarms_events_agent, health_metrics_agent

MAX_FOLLOW_UPS = 1

AGENTS = {
    "health_metrics": health_metrics_agent,
    "alarms_events": alarms_events_agent,
}

SUPERVISOR_PROMPT = """
You are the supervisor of an incident investigation in a simulated AWS environment.

You have no tools. Two investigators send you their findings:
- health_metrics can see resource status, health and metrics
- alarms_events can see active alarms and operational events

Combine the findings into one conclusion, using only the evidence they reported.

If the findings conflict, or a gap could change the conclusion, ask one
investigator one specific question that its data can answer.
If the evidence already agrees, choose "none".

Always write a conclusion with:
- Observed evidence: the key facts, with timestamps
- Probable cause: what best explains the evidence, or "unknown" if nothing does
- Next steps: what to check or do

Keep it short.
"""


class Decision(BaseModel):
    follow_up_agent: Literal["none", "health_metrics", "alarms_events"]
    follow_up_question: str = Field(description="Empty if no follow-up is needed")
    conclusion: str


def supervisor(state):
    findings = "\n\n".join(
        f"Findings from {f['agent']}:\n{f['report']}" for f in state["findings"]
    )

    llm = ChatOpenAI(model=MODEL).with_structured_output(Decision)
    decision = llm.invoke([
        SystemMessage(SUPERVISOR_PROMPT),
        HumanMessage(f"Question: {state['question']}\n\n{findings}"),
    ])

    return decision.model_dump()


def route(state):
    wants_follow_up = state["follow_up_agent"] != "none"

    if wants_follow_up and state["follow_up_count"] < MAX_FOLLOW_UPS:
        return "follow_up"

    return END


def follow_up(state):
    question = state["follow_up_question"]
    print(f"FOLLOW-UP to {state['follow_up_agent']}: {question}")

    finding = AGENTS[state["follow_up_agent"]]({"question": question})["findings"][0]
    finding["report"] = f"Follow-up question: {question}\n{finding['report']}"

    return {
        "findings": [finding],
        "follow_up_count": state["follow_up_count"] + 1,
    }


builder = StateGraph(InvestigationState)

builder.add_node("health_metrics", health_metrics_agent)
builder.add_node("alarms_events", alarms_events_agent)
builder.add_node("supervisor", supervisor)
builder.add_node("follow_up", follow_up)

builder.add_edge(START, "health_metrics")
builder.add_edge(START, "alarms_events")
builder.add_edge(["health_metrics", "alarms_events"], "supervisor")
builder.add_conditional_edges("supervisor", route, ["follow_up", END])
builder.add_edge("follow_up", "supervisor")

graph = builder.compile()


def investigate(question):
    return graph.invoke({
        "question": question,
        "findings": [],
        "follow_up_agent": "none",
        "follow_up_question": "",
        "follow_up_count": 0,
        "conclusion": "",
    })


if __name__ == "__main__":
    from scenarios import load_scenario

    load_scenario("MISLEADING_DEPLOYMENT")
    result = investigate("Investigate the current environment.")

    print(f"\nFollow-ups used: {result['follow_up_count']}")
    print("\n=== CONCLUSION ===")
    print(result["conclusion"])