"""
STEP 5 — Long-term memory with a Store (remembered ACROSS conversations).

Run:   python -m learning.lessons.phase7_langgraph_advanced.step5_long_term_memory

Simple idea:
    Short-term memory (checkpointer) = ONE conversation's messages (one thread).
    Long-term memory (store)         = facts about a USER, shared by ALL their conversations.

    Like a doctor: the visit notes are short-term; your medical file (allergies...) is long-term.

    The store saves items in "namespaces" (like folders): ("users", "ravi") -> {"currency": "INR"}
"""

import uuid

from langchain_core.messages import SystemMessage
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import START, MessagesState, StateGraph
from langgraph.runtime import Runtime
from langgraph.store.memory import InMemoryStore

from app.llm import get_llm

llm = get_llm()


def chatbot(state: MessagesState, runtime: Runtime) -> dict:
    user_id = runtime.context["user_id"]
    namespace = ("users", user_id)

    # 1. Save new facts: if the user says "remember ...", store it (a real app would let the LLM decide)
    last = state["messages"][-1].text
    if last.lower().startswith("remember"):
        fact = last[len("remember"):].strip(" :,")
        runtime.store.put(namespace, f"fact-{uuid.uuid4().hex[:8]}", {"fact": fact})  # unique key per fact

    # 2. Load ALL facts about this user and give them to the LLM
    facts = [item.value["fact"] for item in runtime.store.search(namespace)]
    system = SystemMessage(f"You are DocuMind. Facts you know about this user: {facts}. Answer in one line.")
    return {"messages": [llm.invoke([system, *state["messages"]])]}


builder = StateGraph(MessagesState, context_schema=dict)
builder.add_node("chatbot", chatbot)
builder.add_edge(START, "chatbot")
store = InMemoryStore()
graph = builder.compile(checkpointer=InMemorySaver(), store=store)


def chat(text: str, thread: str, user: str) -> None:
    config = {"configurable": {"thread_id": thread}}
    result = graph.invoke({"messages": [("user", text)]}, config, context={"user_id": user})
    print(f"[{user} / {thread}] 🙋 {text}\n   🤖 {result['messages'][-1].text}\n")


chat("Remember: I prefer amounts in lakhs, and I work on the XYZ Logistics account.", thread="monday", user="ravi")
chat("Which account do I work on, and how should you show amounts?", thread="friday", user="ravi")  # NEW thread!
# Meera gets her OWN thread. ⚠️ Never reuse a thread_id across users: the checkpointer would load
# the other person's messages (DocuMind prefixes thread ids with the username for this reason).
chat("Which account do I work on?", thread="meera-chat", user="meera")  # different user -> knows nothing

print("What the store holds for ravi:", [i.value for i in store.search(("users", "ravi"))])

# 👉 Thread "friday" is a brand-new conversation, but the bot still knows Ravi's preferences.
#    In production you'd use a database-backed store (e.g. PostgresStore) and let the LLM
#    decide which facts are worth remembering.
