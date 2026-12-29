import contextlib
import io
import json
import random
import sys
import time
from pathlib import Path

from langchain_core.callbacks import get_usage_metadata_callback

import agent
from database import list_incidents
from graph import graph, investigate
from scenarios import load_scenario

RESULTS = Path("results.json")
REPEATS = 3

QUESTION = "Investigate the current environment."

# The new version already has these rules in its supervisor prompt.
# The old agent gets them here, so both follow the same instructions.
RULES = """

Always write a conclusion with:
- Observed evidence: the key facts, with timestamps
- Cause: what the evidence shows. If it does not show why the problem started,
  write "not confirmed", then give one or two likely causes, marked as
  possibilities, each with the check that would confirm it
- Next steps: what to check or do

Keep it short.
"""

EXPECTED = {
    "NORMAL": "No significant problem.",
    "BAD_DEPLOYMENT": "Version 2.4 deployed to web-02 (i-demo002).",
    "CPU_SPIKE": "High CPU on web-03 (i-demo003). Cause NOT confirmed, plus a possible cause and a check.",
    "INSTANCE_FAILURE": "web-01 (i-demo001) failed its status check. Cause NOT confirmed, plus a possible cause and a check.",
    "ALB_5XX_SPIKE": "5XX spike at the load balancer. Cause NOT confirmed, plus a possible cause and a check.",
    "MISLEADING_DEPLOYMENT": "web-03 (i-demo003) running out of memory. NOT the deployment.",
}


def run_old():
    tokens = 0
    original = agent.openai.chat.completions.create

    def counted(**kwargs):
        nonlocal tokens
        response = original(**kwargs)
        tokens += response.usage.total_tokens
        return response

    agent.openai.chat.completions.create = counted
    try:
        answer = agent.run_copilot_chat(QUESTION + RULES, [])
    finally:
        agent.openai.chat.completions.create = original

    return {"answer": answer or "(no answer)", "tokens": tokens}


def run_new():
    with get_usage_metadata_callback() as usage:
        result, config = investigate(QUESTION)

    first = next(
        s.values["conclusion"]
        for s in graph.get_state_history(config)
        if s.values.get("conclusion") and s.values["follow_up_count"] == 0
    )

    return {
        "answer": result["conclusion"],
        "tokens": sum(u["total_tokens"] for u in usage.usage_metadata.values()),
        "follow_ups": result["follow_up_count"],
        "first_answer": first,
    }


def load():
    return json.loads(RESULTS.read_text(encoding="utf-8")) if RESULTS.exists() else []


def save(results):
    RESULTS.write_text(
        json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8"
    )


def run():
    results = load()
    done = {(r["scenario"], r["version"], r["repeat"]) for r in results}

    for repeat in range(1, REPEATS + 1):
        for scenario in EXPECTED:
            for version, runner in (("old", run_old), ("new", run_new)):
                if (scenario, version, repeat) in done:
                    continue

                with contextlib.redirect_stdout(io.StringIO()):
                    load_scenario(scenario)
                    start = time.perf_counter()
                    outcome = runner()
                    seconds = round(time.perf_counter() - start, 1)

                results.append({
                    "scenario": scenario,
                    "version": version,
                    "repeat": repeat,
                    "seconds": seconds,
                    "incidents_created": len(list_incidents()),
                    **outcome,
                })
                save(results)
                print(f"{len(results)}/{len(EXPECTED) * 2 * REPEATS} {scenario} {version} {seconds}s")


def score():
    results = load()
    todo = [(r, "answer", "correct") for r in results if "correct" not in r]
    todo += [
        (r, "first_answer", "first_correct")
        for r in results
        if r.get("follow_ups") and "first_correct" not in r
    ]
    random.shuffle(todo)

    for number, (result, answer_key, score_key) in enumerate(todo, 1):
        print("\n" + "=" * 70)
        print(f"{number} of {len(todo)}   {result['scenario']}")
        print(f"EXPECTED: {EXPECTED[result['scenario']]}\n")
        print(result[answer_key])

        reply = ""
        while reply not in ("y", "n", "q"):
            reply = input("\nCorrect? (y/n, q to stop): ").strip().lower()

        if reply == "q":
            return

        result[score_key] = reply == "y"
        save(results)


def summary():
    results = load()
    versions = {v: [r for r in results if r["version"] == v] for v in ("old", "new")}

    if any("correct" not in r for r in results):
        print("Some answers are not scored yet. Run: python compare.py score")
        return

    def correct(rows):
        return f"{sum(r['correct'] for r in rows)}/{len(rows)}"

    def average(rows, key):
        return sum(r[key] for r in rows) / len(rows)

    print("| | Old agent | Multi-agent |")
    print("|---|---|---|")
    for scenario in EXPECTED:
        cells = [correct([r for r in versions[v] if r["scenario"] == scenario]) for v in versions]
        print(f"| {scenario} | {cells[0]} | {cells[1]} |")
    print(f"| **Total correct** | {correct(versions['old'])} | {correct(versions['new'])} |")
    print(f"| Average tokens | {average(versions['old'], 'tokens'):.0f} | {average(versions['new'], 'tokens'):.0f} |")
    print(f"| Average seconds | {average(versions['old'], 'seconds'):.1f} | {average(versions['new'], 'seconds'):.1f} |")
    print(f"| Incidents created without approval | {sum(r['incidents_created'] for r in versions['old'])} | {sum(r['incidents_created'] for r in versions['new'])} |")

    used = [r for r in versions["new"] if r["follow_ups"]]
    fixed = sum(r["correct"] and not r["first_correct"] for r in used)
    broken = sum(r["first_correct"] and not r["correct"] for r in used)
    print(f"\nFollow-up used in {len(used)} of {len(versions['new'])} runs: fixed {fixed}, made worse {broken}.")


if __name__ == "__main__":
    commands = {"run": run, "score": score, "summary": summary}

    if len(sys.argv) != 2 or sys.argv[1] not in commands:
        sys.exit("Usage: python compare.py run | score | summary")

    commands[sys.argv[1]]()
