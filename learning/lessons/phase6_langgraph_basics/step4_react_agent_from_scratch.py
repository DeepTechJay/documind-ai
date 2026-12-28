"""
STEP 4 — Build a ReAct agent BY HAND with LangGraph (a graph with a LOOP).

Run:   python -m learning.lessons.phase6_langgraph_basics.step4_react_agent_from_scratch

Simple idea:
    In Phase 2 we used create_agent(). Now we build the same thing ourselves, to see inside:

        START -> agent ──(wants a tool?)──yes──> tools ──┐
                   ▲              │ no                     │
                   │              ▼                        │
                   │             END                       │
                   └───────────────────────────────────────┘   <- the LOOP

    agent node: the LLM decides (answer, or call tools)
    tools node: runs the requested tools (LangGraph's prebuilt ToolNode)
    tools_condition: if the last message has tool_calls -> "tools", else -> END

    A chain (A -> B -> C) can't loop. A graph can. That's why agents are built on graphs.
"""

from langchain_core.messages import SystemMessage
from langchain_core.tools import tool
from langgraph.graph import START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode, tools_condition

from app.llm import get_llm

INVOICES = {
    "INV-2026-001": {"vendor": "ABC Traders", "amount": 53100, "status": "unpaid"},
    "CN-2026-077": {"vendor": "CloudNet Solutions", "amount": 12500, "status": "paid"},
    "GL-5521": {"vendor": "GreenLeaf Stationery", "amount": 8400, "status": "unpaid"},
}


@tool
def get_invoice(invoice_number: str) -> str:
    """Get the vendor, amount and payment status of an invoice by its number."""
    return str(INVOICES.get(invoice_number, "Invoice not found"))


@tool
def add_numbers(numbers: list[float]) -> float:
    """Add a list of numbers together."""
    return sum(numbers)


tools = [get_invoice, add_numbers]
llm = get_llm().bind_tools(tools)


def agent(state: MessagesState) -> dict:
    system = SystemMessage("You are an accounts assistant. Use tools for lookups and maths.")
    return {"messages": [llm.invoke([system, *state["messages"]])]}


builder = StateGraph(MessagesState)
builder.add_node("agent", agent)
builder.add_node("tools", ToolNode(tools))         # runs whatever tools the LLM asked for
builder.add_edge(START, "agent")
builder.add_conditional_edges("agent", tools_condition)  # -> "tools" or END
builder.add_edge("tools", "agent")                 # 👈 THE LOOP: after tools, think again
graph = builder.compile()

question = "What is the total of the unpaid invoices among INV-2026-001, CN-2026-077 and GL-5521?"
print(f"🙋 {question}\n")

# .stream() shows each step as it happens: which node ran, and what it produced
for step in graph.stream({"messages": [{"role": "user", "content": question}]}, stream_mode="updates"):
    for node_name, update in step.items():
        message = update["messages"][-1]
        if getattr(message, "tool_calls", None):
            print(f"[{node_name}] 🤖 calls: {[(c['name'], c['args']) for c in message.tool_calls]}")
        elif node_name == "tools":
            for m in update["messages"]:
                print(f"[{node_name}] 🔧 result: {m.content}")
        else:
            print(f"[{node_name}] 🤖 FINAL: {message.text}")

print("\n" + graph.get_graph().draw_mermaid())

# 👉 Expected: 53,100 + 8,400 = 61,500 (CloudNet is paid, so it's excluded).
#    This is exactly what create_agent() builds for you. Now you know what's inside!
