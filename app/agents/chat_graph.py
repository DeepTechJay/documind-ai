"""
chat_graph.py — WORKFLOW 2: the multi-agent chat (the "brain" of DocuMind).

    START
      │
      ▼
    guard ──(attack?)──► END  (politely refuses)
      │ safe
      ▼
    supervisor  ── decides who should answer ──┬──► rag_agent        ──► END
    (the manager)                              ├──► sql_agent        ──► END
                                               ├──► summarizer_agent ──► END
                                               └──► general          ──► END

This is the SUPERVISOR pattern of multi-agent systems:
    one manager LLM reads the question and routes it to the right specialist.
    Like a hospital reception sending you to the right department.

Memory: the graph is compiled with a checkpointer. Every conversation has a thread_id.
Call it again with the same thread_id -> it sees all earlier messages.
"""

from functools import lru_cache
from typing import Literal

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, trim_messages
from langgraph.graph import END, START, MessagesState, StateGraph
from pydantic import BaseModel, Field

from app.guardrails import detect_prompt_injection
from app.llm import resilient

from .memory import get_checkpointer
from .specialists import build_rag_agent, build_sql_agent, build_summarizer_agent

AgentName = Literal["rag_agent", "sql_agent", "summarizer_agent", "general"]


class ChatState(MessagesState):
    """MessagesState already has `messages` (a list that new messages get ADDED to).
    We add 2 more fields to the shared notebook:"""

    route: str  # who the supervisor picked
    agent: str  # who actually answered (shown in the UI)


def recent(messages: list, n: int = 10) -> list:
    """Context management: only the last n messages are sent to the LLM."""
    return trim_messages(messages, max_tokens=n, token_counter=len, strategy="last", start_on="human")


# ---------------------------------------------------------------
# Node 1: guard (safety first)
# ---------------------------------------------------------------


def guard_node(state: ChatState) -> dict:
    question = state["messages"][-1].content
    check = detect_prompt_injection(question)
    if check["is_injection"]:
        reply = ("⚠️ I can't help with that request. It looks like an attempt to change my instructions. "
                 "Please ask a normal question about your documents.")
        return {"messages": [AIMessage(reply, name="guardrail")], "route": "blocked", "agent": "guardrail"}
    return {"route": ""}


# ---------------------------------------------------------------
# Node 2: supervisor (the manager)
# ---------------------------------------------------------------

SUPERVISOR_PROMPT = """You are the supervisor of DocuMind, an assistant for a company's business documents
(invoices, contracts, resumes, policies). Pick the ONE best team member for the user's LATEST message:

- rag_agent: questions about what documents SAY (clauses, rules, terms, policies, skills, conditions).
  e.g. "What is the termination notice in the XYZ contract?", "How many sick leaves do we get?"
- sql_agent: questions needing NUMBERS, TOTALS, COUNTS or LISTS from invoice/contract records.
  e.g. "Total unpaid amount?", "Which invoices are due in February?", "How many contracts do we have?"
- summarizer_agent: requests to SUMMARIZE / SUMMARISE, give an OVERVIEW, or "key points / bullet points"
  of a whole document (any type: contract, policy, resume, invoice). The verb decides, not the document type.
  e.g. "Summarize the CloudNet contract", "Give me an overview of Priya's resume",
       "Summarise the leave policy in 5 bullet points"
- general: greetings, thanks, "what can you do?", or general questions not about the documents."""


class Route(BaseModel):
    """The supervisor's decision."""

    next: AgentName = Field(description="Who should answer")
    reason: str = Field(description="One short sentence explaining the choice")


def supervisor_node(state: ChatState) -> dict:
    llm = resilient(lambda m: m.with_structured_output(Route))
    decision = llm.invoke([SystemMessage(SUPERVISOR_PROMPT), *recent(state["messages"], 6)])
    return {"route": decision.next}


# ---------------------------------------------------------------
# Nodes 3-6: the team members
# ---------------------------------------------------------------


def run_specialist(build_agent, name: str):
    """Create a node that runs a specialist agent and keeps ONLY its final answer
    (the agent's internal tool calls stay inside it, so the chat history stays clean)."""

    def node(state: ChatState) -> dict:
        result = build_agent().invoke({"messages": recent(state["messages"])})
        answer = result["messages"][-1].text
        return {"messages": [AIMessage(answer, name=name)], "agent": name}

    return node


GENERAL_PROMPT = """You are DocuMind, a friendly assistant for business documents (invoices, contracts,
resumes, policies). You can: answer questions about uploaded documents with sources, calculate totals
from invoices, and summarize documents. Users upload documents in the Documents tab.
Keep answers short and simple."""


def general_node(state: ChatState) -> dict:
    reply = resilient(temperature=0.3).invoke([SystemMessage(GENERAL_PROMPT), *recent(state["messages"])])
    return {"messages": [AIMessage(reply.text, name="general")], "agent": "general"}


# ---------------------------------------------------------------
# Build the graph
# ---------------------------------------------------------------


@lru_cache
def get_chat_graph():
    builder = StateGraph(ChatState)

    builder.add_node("guard", guard_node)
    builder.add_node("supervisor", supervisor_node)
    builder.add_node("rag_agent", run_specialist(build_rag_agent, "rag_agent"))
    builder.add_node("sql_agent", run_specialist(build_sql_agent, "sql_agent"))
    builder.add_node("summarizer_agent", run_specialist(build_summarizer_agent, "summarizer_agent"))
    builder.add_node("general", general_node)

    builder.add_edge(START, "guard")
    builder.add_conditional_edges("guard", lambda s: END if s["route"] == "blocked" else "supervisor",
                                  ["supervisor", END])
    builder.add_conditional_edges("supervisor", lambda s: s["route"],
                                  ["rag_agent", "sql_agent", "summarizer_agent", "general"])
    for worker in ["rag_agent", "sql_agent", "summarizer_agent", "general"]:
        builder.add_edge(worker, END)

    return builder.compile(checkpointer=get_checkpointer())


def route_question(question: str) -> dict:
    """Only the "reception desk": guard + supervisor. Says WHO would answer, without answering.
    Cheap (1-2 LLM calls), so we use it to TEST routing accuracy (Agent Lab tab, scripts/eval_routing.py)."""
    if detect_prompt_injection(question)["is_injection"]:
        return {"agent": "guardrail", "reason": "Blocked: it looks like an attempt to change my instructions."}
    llm = resilient(lambda m: m.with_structured_output(Route))
    decision = llm.invoke([SystemMessage(SUPERVISOR_PROMPT), HumanMessage(question)])
    return {"agent": decision.next, "reason": decision.reason}


def ask(question: str, thread_id: str = "default") -> dict:
    """Ask DocuMind a question. Same thread_id = same conversation (memory)."""
    config = {"configurable": {"thread_id": thread_id}}
    result = get_chat_graph().invoke({"messages": [{"role": "user", "content": question}]}, config)
    return {"answer": result["messages"][-1].content, "agent": result.get("agent", "")}
