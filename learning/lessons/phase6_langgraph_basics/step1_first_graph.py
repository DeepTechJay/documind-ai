"""
STEP 1 — Your first LangGraph graph (no LLM yet — just the idea).

Run:   python -m learning.lessons.phase6_langgraph_basics.step1_first_graph

Simple idea — a hospital:
    STATE = the patient's file. Every doctor reads it and adds notes.
    NODE  = one doctor (a Python function).
    EDGE  = an arrow: "after reception, go to the nurse".

    Each node receives the CURRENT state and returns ONLY the fields it changed.
    LangGraph merges those changes into the state and moves to the next node.
"""

from typing import TypedDict

from langgraph.graph import END, START, StateGraph


# 1. STATE: the shared notebook (a TypedDict = a dict with fixed keys and types)
class InvoiceState(TypedDict):
    text: str
    amount: float
    gst: float
    total: float


# 2. NODES: plain functions. Input = state. Output = a dict with only the changed fields.
def read_amount(state: InvoiceState) -> dict:
    amount = float(state["text"].split("INR")[1].split()[0].replace(",", ""))
    print(f"  📖 read_amount  -> amount = {amount}")
    return {"amount": amount}


def add_gst(state: InvoiceState) -> dict:
    gst = state["amount"] * 0.18
    print(f"  🧮 add_gst      -> gst = {gst}")
    return {"gst": gst}


def compute_total(state: InvoiceState) -> dict:
    total = state["amount"] + state["gst"]
    print(f"  ➕ compute_total -> total = {total}")
    return {"total": total}


# 3. GRAPH: add nodes, connect them with edges, compile
builder = StateGraph(InvoiceState)
builder.add_node("read_amount", read_amount)
builder.add_node("add_gst", add_gst)
builder.add_node("compute_total", compute_total)

builder.add_edge(START, "read_amount")      # where to begin
builder.add_edge("read_amount", "add_gst")
builder.add_edge("add_gst", "compute_total")
builder.add_edge("compute_total", END)      # where to stop

graph = builder.compile()  # checks the graph and makes it runnable (.invoke, .stream, ...)

# 4. RUN it with a starting state
print("Running the graph:")
final_state = graph.invoke({"text": "Invoice from ABC Traders: INR 45,000 for office chairs"})
print("\nFinal state:", final_state)

# 5. SEE it: LangGraph can draw itself as a Mermaid diagram
print("\nMermaid diagram (paste at https://mermaid.live to see the picture):")
print(graph.get_graph().draw_mermaid())

# 👉 So far this is just a straight line — a chain could do this too.
#    LangGraph's power comes next: DECISIONS (step 2), LOOPS (step 4), MEMORY & PAUSES (Phase 7).
