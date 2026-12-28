"""
STEP 4 — Tools (function calling): let the LLM ask YOUR code to do things.

Run:   python -m learning.lessons.phase2_langchain_core.step4_tools

Simple idea:
    The LLM can't calculate reliably or look at the calendar. But it can SAY:
        "please call calculate_gst(amount=50000, rate=18)"
    WE run the function, give it the result, and the LLM writes the final answer.

    Like a manager who can't use the computer: "Ravi, run this report for me."
"""

from datetime import date

from langchain_core.messages import HumanMessage, ToolMessage
from langchain_core.tools import tool

from app.llm import get_llm


# The docstring + type hints are what the LLM reads to decide WHEN and HOW to call a tool.
@tool
def calculate_gst(amount: float, rate: float = 18) -> float:
    """Calculate the GST (tax) on an amount. rate is a percentage, default 18."""
    return round(amount * rate / 100, 2)


@tool
def days_until(due_date: str) -> int:
    """Number of days from today until a date given as YYYY-MM-DD (negative = overdue)."""
    return (date.fromisoformat(due_date) - date.today()).days


tools = {"calculate_gst": calculate_gst, "days_until": days_until}

# bind_tools = tell the LLM "these tools exist" (it sees their names, docstrings, arguments)
llm = get_llm().bind_tools(list(tools.values()))

question = "An invoice of INR 50,000 is due on 2027-03-31. What is the GST at 18%, and how many days until it's due?"
messages = [HumanMessage(question)]

# ---------------------------------------------------------------
# The loop: ask the LLM -> if it wants tools, run them and send the results back -> repeat
# ---------------------------------------------------------------
round_number = 1
while True:
    reply = llm.invoke(messages)
    messages.append(reply)

    if not reply.tool_calls:  # no more tools wanted -> this is the final answer
        break

    print(f"=== Round {round_number}: the LLM asks for tools (it does NOT run them itself) ===")
    for call in reply.tool_calls:  # e.g. {'name': 'calculate_gst', 'args': {'amount': 50000}, 'id': '...'}
        result = tools[call["name"]].invoke(call["args"])  # WE run the function
        print(f"  🔧 {call['name']}({call['args']}) -> {result}")
        # Send the result back. tool_call_id links this result to the request it answers.
        messages.append(ToolMessage(content=str(result), tool_call_id=call["id"]))
    round_number += 1

print("\n=== Final answer ===")
print("🤖", reply.text)

# 👉 Some models ask for all tools at once, others one by one — the loop handles both.
#    This "LLM asks -> code runs -> LLM answers" loop is the heart of EVERY agent.
#    Next step: create_agent does this loop for us automatically.
