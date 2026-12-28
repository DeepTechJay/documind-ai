"""
STEP 3 — Put an LLM inside a graph: a mini router.

Run:   python -m learning.lessons.phase6_langgraph_basics.step3_llm_in_graph

Simple idea:
    Nodes can contain ANYTHING — including LLM calls.
    Here an LLM node classifies the user's question, and a conditional edge sends it
    to the right "department". This is a tiny version of DocuMind's supervisor.

    MessagesState = a ready-made state with a `messages` list whose reducer APPENDS
    new messages (instead of replacing the list).
"""

from typing import Literal

from langchain_core.messages import AIMessage, SystemMessage
from langgraph.graph import END, START, MessagesState, StateGraph
from pydantic import BaseModel

from app.llm import get_llm


class State(MessagesState):  # = {"messages": [...]} + our extra field
    department: str


class Route(BaseModel):
    department: Literal["finance", "hr", "legal"]


def classify(state: State) -> dict:
    llm = get_llm().with_structured_output(Route)
    decision = llm.invoke([SystemMessage("Which department should answer this? finance, hr or legal."),
                           *state["messages"]])
    return {"department": decision.department}


def finance(state: State) -> dict:
    return {"messages": [AIMessage("💰 Finance team: we'll check the invoice and payment status.")]}


def hr(state: State) -> dict:
    return {"messages": [AIMessage("👥 HR team: we'll help with leave and policies.")]}


def legal(state: State) -> dict:
    return {"messages": [AIMessage("⚖️ Legal team: we'll review the contract terms.")]}


builder = StateGraph(State)
builder.add_node("classify", classify)
builder.add_node("finance", finance)
builder.add_node("hr", hr)
builder.add_node("legal", legal)
builder.add_edge(START, "classify")
builder.add_conditional_edges("classify", lambda s: s["department"], ["finance", "hr", "legal"])
for node in ["finance", "hr", "legal"]:
    builder.add_edge(node, END)
graph = builder.compile()

for question in [
    "Has the XYZ Logistics invoice been paid yet?",
    "Can I carry forward my unused annual leave?",
    "What is the termination clause in our CloudNet agreement?",
]:
    result = graph.invoke({"messages": [{"role": "user", "content": question}]})
    print(f"🙋 {question}\n   -> routed to {result['department'].upper()}: {result['messages'][-1].content}\n")
