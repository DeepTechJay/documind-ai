"""
STEP 5 — create_agent: the tool loop, done for you.

Run:   python -m learning.lessons.phase2_langchain_core.step5_create_agent

Simple idea:
    In step 4 we ran the loop by hand: LLM -> tools -> LLM.
    An AGENT repeats that loop by itself until the job is done:

        think -> call tool -> read result -> think -> call another tool -> ... -> answer

    This is called ReAct (Reason + Act). LangChain v1's create_agent() builds it
    (internally it's a small LangGraph graph — we'll build one by hand in Phase 6).
"""

from datetime import date

from langchain.agents import create_agent
from langchain_core.tools import tool

from app.llm import get_llm


@tool
def calculate_gst(amount: float, rate: float = 18) -> float:
    """Calculate the GST (tax) on an amount. rate is a percentage, default 18."""
    return round(amount * rate / 100, 2)


@tool
def days_until(due_date: str) -> int:
    """Number of days from today until a date given as YYYY-MM-DD (negative = overdue)."""
    return (date.fromisoformat(due_date) - date.today()).days


@tool
def lookup_vendor(name: str) -> str:
    """Look up a vendor's payment terms by company name."""
    vendors = {"abc traders": "Net 30 days, 1.5% monthly late interest",
               "xyz logistics": "Payment within 30 days of delivery"}
    return vendors.get(name.lower(), "Vendor not found")


agent = create_agent(
    model=get_llm(),
    tools=[calculate_gst, days_until, lookup_vendor],
    system_prompt="You are a helpful accounts assistant. Use tools for every calculation or lookup.",
)

question = ("ABC Traders sent an invoice of INR 45,000 due on 2027-02-04. "
            "What are their payment terms, what is the 18% GST, and how many days are left?")

result = agent.invoke({"messages": [{"role": "user", "content": question}]})

# Print the whole conversation the agent had (including its tool calls)
print("=== What the agent did, step by step ===")
for msg in result["messages"]:
    kind = type(msg).__name__
    if kind == "HumanMessage":
        print(f"\n🙋 {msg.content}")
    elif kind == "AIMessage" and msg.tool_calls:
        for call in msg.tool_calls:
            print(f"🤖 wants to call -> {call['name']}({call['args']})")
    elif kind == "ToolMessage":
        print(f"🔧 tool result    -> {msg.content}")
    elif kind == "AIMessage":
        print(f"\n🤖 FINAL ANSWER:\n{msg.text}")

# 👉 DocuMind's 3 specialist agents (app/agents/specialists.py) are built exactly like this.
