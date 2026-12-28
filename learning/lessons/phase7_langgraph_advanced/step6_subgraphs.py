"""
STEP 6 — Subgraphs: a graph used as ONE node inside a bigger graph.

Run:   python -m learning.lessons.phase7_langgraph_advanced.step6_subgraphs

Simple idea:
    Big workflows get messy. Split them into small graphs, test each alone,
    then plug them into a parent graph like LEGO blocks.
    Like a company: the "Finance department" is one box on the org chart,
    but inside it has its own team and process.

    If parent and subgraph share state keys, you can add the compiled subgraph
    directly as a node.
"""

from typing import TypedDict

from langgraph.graph import END, START, StateGraph


class State(TypedDict):
    text: str
    amount: float
    valid: bool
    message: str


# ---------------- Subgraph: "validation department" ----------------
def parse_amount(state: State) -> dict:
    digits = "".join(ch for ch in state["text"].split("INR")[-1] if ch.isdigit() or ch == ".")
    return {"amount": float(digits or 0)}


def validate(state: State) -> dict:
    return {"valid": 0 < state["amount"] < 10_000_000}


sub = StateGraph(State)
sub.add_node("parse_amount", parse_amount)
sub.add_node("validate", validate)
sub.add_edge(START, "parse_amount")
sub.add_edge("parse_amount", "validate")
sub.add_edge("validate", END)
validation_subgraph = sub.compile()


# ---------------- Parent graph ----------------
def receive(state: State) -> dict:
    print(f"📥 received: {state['text']!r}")
    return {}


def respond(state: State) -> dict:
    if state["valid"]:
        return {"message": f"✅ valid invoice for INR {state['amount']:,.0f}"}
    return {"message": "❌ invalid amount, sent back to vendor"}


parent = StateGraph(State)
parent.add_node("receive", receive)
parent.add_node("validation", validation_subgraph)  # 👈 a whole graph as one node
parent.add_node("respond", respond)
parent.add_edge(START, "receive")
parent.add_edge("receive", "validation")
parent.add_edge("validation", "respond")
parent.add_edge("respond", END)
graph = parent.compile()

for text in ["Invoice total INR 53100", "Invoice total INR 0"]:
    print("  ", graph.invoke({"text": text})["message"])

print("\nParent graph, with the subgraph expanded (xray):")
print(graph.get_graph(xray=True).draw_mermaid())

# 👉 DocuMind's chat graph uses a similar idea: each specialist agent is itself a small graph
#    (built by create_agent), running inside a node of the supervisor graph.
