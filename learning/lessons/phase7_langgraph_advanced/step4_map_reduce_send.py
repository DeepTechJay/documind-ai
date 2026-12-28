"""
STEP 4 — Parallel work with the Send API (map-reduce).

Run:   python -m learning.lessons.phase7_langgraph_advanced.step4_map_reduce_send

Simple idea:
    We have N documents and want a summary of each, then one combined report.
    Doing them one by one is slow. The Send API lets a node create N PARALLEL tasks
    — one per document — and collects all results when they're done.

        MAP:    split the work   -> summarize doc 1 | doc 2 | doc 3   (at the same time)
        REDUCE: combine results  -> one final report

    Like a manager handing one file to each team member, then merging their notes.
"""

import operator
import time
from typing import Annotated, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.types import Send

from app.config import DATA_DIR
from app.documents import full_text, load_document
from app.llm import get_llm

llm = get_llm()


class OverallState(TypedDict):
    documents: list[dict]                              # [{"name": ..., "text": ...}]
    summaries: Annotated[list[str], operator.add]      # reducer: parallel results are ADDED together
    report: str


class DocState(TypedDict):  # the small state each parallel worker receives
    name: str
    text: str


def fan_out(state: OverallState) -> list[Send]:
    """Return one Send per document: Send(node_name, that_worker's_input)."""
    return [Send("summarize_one", doc) for doc in state["documents"]]


def summarize_one(doc: DocState) -> dict:
    summary = llm.invoke(f"Summarize this document in ONE sentence:\n{doc['text'][:3000]}").text
    print(f"  ✔ summarized {doc['name']}")
    return {"summaries": [f"- {doc['name']}: {summary}"]}


def combine(state: OverallState) -> dict:
    report = llm.invoke("Write a 3-line overview for a manager, based on these summaries:\n"
                        + "\n".join(state["summaries"])).text
    return {"report": report}


builder = StateGraph(OverallState)
builder.add_node("summarize_one", summarize_one)
builder.add_node("combine", combine)
builder.add_conditional_edges(START, fan_out, ["summarize_one"])  # MAP (parallel)
builder.add_edge("summarize_one", "combine")                      # REDUCE (waits for all)
builder.add_edge("combine", END)
graph = builder.compile()

names = ["contract_xyz_logistics.pdf", "contract_cloudnet_saas.pdf", "policy_leave.pdf"]
docs = [{"name": n, "text": full_text(load_document(DATA_DIR / "samples" / n))} for n in names]

start = time.time()
result = graph.invoke({"documents": docs, "summaries": []})
print(f"\n=== Summaries (made in parallel, {time.time() - start:.1f}s total) ===")
print("\n".join(result["summaries"]))
print("\n=== Combined report ===")
print(result["report"])
