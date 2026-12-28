"""
eval_routing.py — does the supervisor pick the RIGHT agent? Measures routing accuracy.

Run:   python -m scripts.eval_routing
(24 questions x ~2 LLM calls. Takes 1-3 minutes. No documents needed: only the ROUTING is tested.)
Same test in the web UI: 🎯 Agent Lab tab -> "Run the full routing test".

Simple idea:
    In a multi-agent app, a wrong route = a wrong answer, even if every agent is perfect.
    ("How much do we owe?" sent to the RAG agent -> it reads text instead of adding numbers.)
    So we test the "receptionist" on its own, with a labelled test set:

        data/eval/routing_dataset.json   ->  {"message": "...", "expected": "sql_agent"}

    For each message we run ONLY the "reception desk" of the chat graph (guard + supervisor,
    see route_question in app/agents/chat_graph.py) and compare the chosen route with the expected one. Then:
        accuracy = correct / total
    plus a per-agent score, so you can see WHICH kind of question gets confused.
"""

import json
import sys
import time
from collections import Counter

from app.agents.chat_graph import route_question
from app.config import DATA_DIR

sys.stdout.reconfigure(encoding="utf-8")  # emojis on Windows terminals

dataset = json.loads((DATA_DIR / "eval" / "routing_dataset.json").read_text(encoding="utf-8"))


correct, per_agent_total, per_agent_ok, mistakes = 0, Counter(), Counter(), []
start = time.time()
for item in dataset:
    try:
        got = route_question(item["message"])["agent"]
    except Exception as e:  # free-tier limits: count it as a miss but keep going
        got = f"error ({str(e).splitlines()[0][:40]})"
    ok = got == item["expected"]
    correct += ok
    per_agent_total[item["expected"]] += 1
    per_agent_ok[item["expected"]] += ok
    if not ok:
        mistakes.append((item["message"], item["expected"], got))
    print(f"{'✅' if ok else '❌'} {got:17} | expected {item['expected']:17} | {item['message']}")

print("\n=== Routing accuracy ===")
print(f"Overall: {correct}/{len(dataset)} = {correct / len(dataset):.0%}   ({time.time() - start:.0f}s)")
for agent in per_agent_total:
    print(f"  {agent:17} {per_agent_ok[agent]}/{per_agent_total[agent]}")
if mistakes:
    print("\nMistakes (read these: they show what to fix in SUPERVISOR_PROMPT):")
    for message, expected, got in mistakes:
        print(f"  - '{message}'  expected {expected}, got {got}")

# 👉 How to improve a low score:
#    - add an example of the confused question type to SUPERVISOR_PROMPT (app/agents/chat_graph.py)
#    - make the agent descriptions sharper ("NUMBERS/TOTALS -> sql_agent")
#    - re-run this script after every prompt change (regression test for routing)
#    ⚠️ If you add a FAILED test question as an example in the prompt, it will of course pass now.
#    That's a bit like giving a student the exam answer. Also write NEW similar questions to check.
#    Real result while building: 23/24 (96%) -> sharpened the summarizer description -> 24/24.
# 👉 Interview line: "I measured routing accuracy separately from answer quality, with a labelled
#    test set, so I could tell whether a bad answer came from a wrong route or a weak agent."
