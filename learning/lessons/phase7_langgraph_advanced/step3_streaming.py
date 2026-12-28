"""
STEP 3 — Streaming a graph: watch it work in real time.

Run:   python -m learning.lessons.phase7_langgraph_advanced.step3_streaming

Simple idea:
    .invoke() waits for the WHOLE graph. .stream() reports progress as it happens.
    stream_mode decides WHAT you receive:
        "updates"  -> after each node: which node ran and what it changed   (progress bars, logs)
        "values"   -> after each node: the FULL state                        (debugging)
        "messages" -> LLM tokens one by one, from inside any node            (chat typing effect)
"""

from langgraph.graph import START, MessagesState, StateGraph

from app.llm import get_llm

llm = get_llm()


def draft(state: MessagesState) -> dict:
    return {"messages": [llm.invoke([*state["messages"], ("user", "Draft a 2-line reply.")])]}


def polish(state: MessagesState) -> dict:
    return {"messages": [llm.invoke([*state["messages"], ("user", "Make it more polite. Max 2 lines.")])]}


builder = StateGraph(MessagesState)
builder.add_node("draft", draft)
builder.add_node("polish", polish)
builder.add_edge(START, "draft")
builder.add_edge("draft", "polish")
graph = builder.compile()

start = {"messages": [("user", "A vendor asks why their invoice INV-2026-001 is not paid yet. It's due next week.")]}

print("=== stream_mode='updates' (one event per finished node) ===")
for event in graph.stream(start, stream_mode="updates"):
    for node, update in event.items():
        print(f"✔ node '{node}' finished -> {update['messages'][-1].text[:80]!r}...")

print("\n=== stream_mode='messages' (tokens as they are generated) ===")
current = None
for token, meta in graph.stream(start, stream_mode="messages"):
    if meta["langgraph_node"] != current:          # meta tells us WHICH node is talking
        current = meta["langgraph_node"]
        print(f"\n[{current}] ", end="")
    print(token.text, end="", flush=True)
print()

# 👉 Real chat apps use "messages" for the typing effect and "updates" to show
#    "🔎 searching documents..." style progress messages.
