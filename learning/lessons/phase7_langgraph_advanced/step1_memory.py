"""
STEP 1 — Memory with a checkpointer (short-term memory).

Run:   python -m learning.lessons.phase7_langgraph_advanced.step1_memory

Simple idea:
    Phase 1 taught: LLMs forget everything. We resent (sent again) the history by hand.
    LangGraph does it for you with a CHECKPOINTER: after every step it SAVES the state
    under a `thread_id` (a conversation ID, like a save-slot in a game).
    Next call with the same thread_id -> the old messages are loaded automatically.

    InMemorySaver = saved in RAM (lost when the program stops) — fine for learning.
    DocuMind uses SqliteSaver (a file). Big production apps use PostgresSaver.
"""

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import START, MessagesState, StateGraph

from app.llm import get_llm

llm = get_llm()


def chatbot(state: MessagesState) -> dict:
    return {"messages": [llm.invoke(state["messages"])]}


builder = StateGraph(MessagesState)
builder.add_node("chatbot", chatbot)
builder.add_edge(START, "chatbot")
graph = builder.compile(checkpointer=InMemorySaver())  # 👈 the only change needed for memory


def chat(text: str, thread: str) -> None:
    config = {"configurable": {"thread_id": thread}}
    # We send ONLY the new message. The checkpointer adds the old ones.
    result = graph.invoke({"messages": [{"role": "user", "content": text}]}, config)
    print(f"[{thread}] 🙋 {text}\n[{thread}] 🤖 {result['messages'][-1].text}\n")


chat("Hi, I'm Ravi from the accounts team. Keep answers to one line.", thread="ravi")
chat("What's my name and team?", thread="ravi")        # remembers
chat("What's my name?", thread="meera")                  # different thread = fresh memory

# --- Look inside the saved state ---
config = {"configurable": {"thread_id": "ravi"}}
state = graph.get_state(config)
print("=== Saved state of thread 'ravi' ===")
print("number of messages saved:", len(state.values["messages"]))

# --- Time travel: every step was saved, so we can see the whole history ---
history = list(graph.get_state_history(config))
print("number of checkpoints (saved snapshots):", len(history))
# You could even re-run from an OLD checkpoint (e.g. to try a different answer) by passing
# its checkpoint_id in the config. That's called "time travel".

# 👉 DocuMind's chat (app/agents/chat_graph.py) works exactly like this. The web UI keeps the
#    thread_id, so each browser chat has its own memory.
