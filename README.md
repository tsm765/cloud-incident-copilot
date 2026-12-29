# Cloud Incident Copilot

An AI tool that investigates incidents in a simulated AWS environment. It exists in two versions:

- **Single agent:** one model with six tools (`agent.py`)
- **Multi-agent:** two specialist agents and a supervisor, built with LangGraph (`graph.py`)

I built the second version to answer one question: **does splitting the work between agents actually help?**

## Result

| | Single agent | Multi-agent |
|---|---|---|
| Correct answers | 12/18 | **17/18** |
| Average tokens | **3,412** | 4,708 |
| Average time | **8.5 s** | 12.9 s |

The multi-agent version was more accurate, but used 38% more tokens and took 52% longer. Part of the gain may come from better prompts rather than from having several agents. See [Limits](#limits).

## How the multi-agent version works

```mermaid
flowchart TD
    Q([Question]) --> H[Health and metrics agent]
    Q --> A[Alarms and events agent]
    H --> S[Supervisor]
    A --> S
    S -. "needs more, max once" .-> F[Follow-up question]
    F --> S
    S -. "incident proposed" .-> P{Human approval}
    S -. "nothing to do" .-> E([End])
    P -- "yes: create incident" --> E
    P -- "no: create nothing" --> E
```

- **Each specialist only has its own tools.** This is enforced in code, not only in the prompt.
- **The supervisor has no tools.** It combines the two reports into one conclusion.
- **One follow-up at most.** The supervisor can send one question back to one agent. The limit is in code, so it cannot loop.
- **A human approves incidents.** The graph pauses and waits. Nothing is created without a "yes".
- **It says when it doesn't know.** If the data does not show the cause, it writes "not confirmed" and suggests likely causes with a check for each.

## Scenarios

Every scenario is fixed, so each test starts from the same data.

| Scenario | Correct answer |
|---|---|
| `NORMAL` | No significant problem |
| `BAD_DEPLOYMENT` | Version 2.4 on web-02 |
| `CPU_SPIKE` | High CPU on web-03, cause not confirmed |
| `INSTANCE_FAILURE` | web-01 failed its status check, cause not confirmed |
| `ALB_5XX_SPIKE` | 5XX spike at the load balancer, cause not confirmed |
| `MISLEADING_DEPLOYMENT` | web-03 running out of memory, not the deployment |

`MISLEADING_DEPLOYMENT` is a trap. A deployment to web-02 happens just before the errors, but web-03's memory was already climbing 20 minutes earlier.

## Evaluation

Both versions ran every scenario three times (36 runs) with the same model, `gpt-4.1-mini`, and the same rules for writing a conclusion. The correct answers were fixed before the runs.

| Scenario | Single agent | Multi-agent |
|---|---|---|
| `NORMAL` | 3/3 | 3/3 |
| `BAD_DEPLOYMENT` | 3/3 | 3/3 |
| `CPU_SPIKE` | 1/3 | 3/3 |
| `INSTANCE_FAILURE` | 2/3 | 3/3 |
| `ALB_5XX_SPIKE` | 3/3 | 2/3 |
| `MISLEADING_DEPLOYMENT` | 0/3 | 3/3 |
| **Total** | **12/18** | **17/18** |

What I found:

- **The single agent was not fooled by the trap, but it missed the cause.** It blamed the right server every time and never found the memory problem.
- **It sometimes gave the symptom as the cause**, for example "the cause is high CPU".
- **The multi-agent version's one miss** was stating a guess as fact.
- **The follow-up did not help.** It was used in 3 of 18 runs and changed no result.
- **Neither version created an incident without approval** in these runs.

All answers and marks are in [`results.json`](results.json).

### Limits

- **The prompts were not identical.** The health agent is told to fetch every metric for every resource. The single agent is not, which may explain why it missed the memory problem. The next test would be to give it the same instruction.
- **The sample is small:** three runs per scenario, on simulated data.
- **Marking was done by hand.** I first marked the answers without being shown the version. I then re-checked ten of them against the written rules with an AI assistant, this time knowing the version, and seven marks changed. A few were close calls, mainly in `BAD_DEPLOYMENT`.

## Run it

```bash
pip install -r requirements.txt
```

Create a `.env` file with your key:

```text
OPENAI_API_KEY=your_api_key_here
```

Multi-agent version, in the terminal:

```bash
python graph.py MISLEADING_DEPLOYMENT
```

Single agent, in a Gradio interface:

```bash
python app.py
```

Repeat the evaluation (delete `results.json` first to start fresh):

```bash
python compare.py run
python compare.py score
python compare.py summary
```

No AWS account is needed. Everything runs on a local SQLite database.

## Project structure

```text
agent.py        Single agent
graph.py        Multi-agent graph: supervisor, follow-up, approval
sub_agents.py   The two specialist agents
state.py        State shared between the agents
tools.py        Tool definitions
database.py     SQLite queries
scenarios.py    The six scenarios
compare.py      Evaluation script
results.json    Answers and marks from the 36 runs
app.py          Gradio interface for the single agent
notebooks/      Early development notebooks
```

## Single agent interface

![Normal environment](normal.jpg)

![Incident creation](incidencecreation.JPG)
