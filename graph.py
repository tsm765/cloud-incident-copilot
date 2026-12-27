from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI
from langgraph.graph import END, START, StateGraph

from state import InvestigationState
from sub_agents import MODEL, alarms_events_agent, health_metrics_agent

SUPERVISOR_PROMPT = """
You are the supervisor of an incident investigation in a simulated AWS environment.

You have no tools. Two investigators have sent you their findings.
Combine them into one conclusion, using only the evidence they reported.

Answer with:
- Observed evidence: the key facts, with timestamps
- Probable cause: what best explains the evidence, or "unknown" if nothing does
- Next steps: what to check or do

Keep it short.
"""


def supervisor(state):
    findings = "\n\n".join(
        f"Findings from {f['agent']}:\n{f['report']}" for f in state["findings"]
    )

    reply = ChatOpenAI(model=MODEL).invoke([
        SystemMessage(SUPERVISOR_PROMPT),
        HumanMessage(f"Question: {state['question']}\n\n{findings}"),
    ])

    return {"conclusion": reply.content}


builder = StateGraph(InvestigationState)

builder.add_node("health_metrics", health_metrics_agent)
builder.add_node("alarms_events", alarms_events_agent)
builder.add_node("supervisor", supervisor)

builder.add_edge(START, "health_metrics")
builder.add_edge(START, "alarms_events")
builder.add_edge(["health_metrics", "alarms_events"], "supervisor")
builder.add_edge("supervisor", END)

graph = builder.compile()


def investigate(question):
    return graph.invoke({
        "question": question,
        "findings": [],
        "follow_up_count": 0,
        "conclusion": "",
    })


if __name__ == "__main__":
    from scenarios import load_scenario

    load_scenario("BAD_DEPLOYMENT")
    result = investigate("Investigate the current environment.")

    print("\n=== CONCLUSION ===")
    print(result["conclusion"])