"""
STEP 2 — Conditional edges (decisions) and reducers.

Run:   python -m learning.lessons.phase6_langgraph_basics.step2_conditional_routing

Simple idea:
    A CONDITIONAL EDGE is an arrow with a decision: a function looks at the state
    and returns the NAME of the next node.  "If fever -> doctor A, else -> doctor B".

    A REDUCER decides HOW a node's update is merged into the state:
        default             -> REPLACE the old value
        Annotated[list, add] -> ADD to the list (keep a history)
"""

import operator
from typing import Annotated, TypedDict

from langgraph.graph import END, START, StateGraph


class State(TypedDict):
    vendor: str
    amount: float
    decision: str
    log: Annotated[list[str], operator.add]  # 👈 reducer: every node's log entries are APPENDED


def check_invoice(state: State) -> dict:
    return {"log": [f"checked invoice from {state['vendor']} for INR {state['amount']:,.0f}"]}


def auto_approve(state: State) -> dict:
    return {"decision": "auto-approved", "log": ["small amount -> approved automatically"]}


def manager_review(state: State) -> dict:
    return {"decision": "sent to manager", "log": ["big amount -> needs a manager"]}


def flag_vendor(state: State) -> dict:
    return {"decision": "blocked", "log": ["vendor is on the blocked list!"]}


# The decision function: looks at the state, returns the NAME of the next node.
def route(state: State) -> str:
    if state["vendor"] in {"Shady Supplies"}:
        return "flag_vendor"
    if state["amount"] > 100_000:
        return "manager_review"
    return "auto_approve"


builder = StateGraph(State)
builder.add_node("check_invoice", check_invoice)
builder.add_node("auto_approve", auto_approve)
builder.add_node("manager_review", manager_review)
builder.add_node("flag_vendor", flag_vendor)

builder.add_edge(START, "check_invoice")
# After check_invoice, call route() and go wherever it says (the list = all possible targets)
builder.add_conditional_edges("check_invoice", route, ["auto_approve", "manager_review", "flag_vendor"])
for node in ["auto_approve", "manager_review", "flag_vendor"]:
    builder.add_edge(node, END)
graph = builder.compile()

for invoice in [
    {"vendor": "ABC Traders", "amount": 53_100},
    {"vendor": "XYZ Logistics", "amount": 185_000},
    {"vendor": "Shady Supplies", "amount": 5_000},
]:
    result = graph.invoke({**invoice, "log": []})
    print(f"\n{invoice['vendor']:15} -> {result['decision'].upper()}")
    for line in result["log"]:
        print(f"   · {line}")

print("\n" + graph.get_graph().draw_mermaid())

# 👉 DocuMind's Workflow 1 (app/agents/ingest_graph.py) uses this exact pattern:
#    after extraction, needs_approval() sends big invoices to human_review, others to save.
