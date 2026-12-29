"""
STEP 2 — Human-in-the-loop: PAUSE the graph and wait for a person.

Run:   python -m learning.lessons.phase7_langgraph_advanced.step2_human_in_the_loop
(It will ask you to type y / n / a new amount.)

Simple idea:
    Some actions are too important for AI alone: paying money, deleting data, emailing clients.
    interrupt(...) STOPS the graph, saves its state (needs a checkpointer), and hands
    a question to the human. Later, Command(resume=answer) continues from that exact point.

    Like a bank: a big transfer waits until the manager signs.

    Three common human decisions:
      approve -> continue    reject -> stop    EDIT -> continue with corrected data
"""

import math
from typing import TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt


class PaymentState(TypedDict):
    vendor: str
    amount: float
    status: str


def prepare_payment(state: PaymentState) -> dict:
    print(f"🤖 Prepared payment: INR {state['amount']:,.0f} to {state['vendor']}")
    return {"status": "prepared"}


def human_approval(state: PaymentState) -> dict:
    # ⏸️ The graph STOPS here. The dict is shown to the human. The return value of interrupt()
    #    is whatever the human sends back with Command(resume=...).
    answer = interrupt({"question": "Approve this payment?", "vendor": state["vendor"], "amount": state["amount"]})
    if answer in ("y", "yes"):
        return {"status": "approved"}
    try:  # did the human type a corrected amount (a real, positive number)?
        amount = float(answer)
        if math.isfinite(amount) and amount > 0:  # "nan", "inf" and "-5" are not valid amounts
            return {"status": "approved", "amount": amount}
    except ValueError:
        pass
    return {"status": "rejected"}


def send_payment(state: PaymentState) -> dict:
    print(f"✅ PAID INR {state['amount']:,.0f} to {state['vendor']}")
    return {"status": "paid"}


builder = StateGraph(PaymentState)
builder.add_node("prepare_payment", prepare_payment)
builder.add_node("human_approval", human_approval)
builder.add_node("send_payment", send_payment)
builder.add_edge(START, "prepare_payment")
builder.add_edge("prepare_payment", "human_approval")
builder.add_conditional_edges("human_approval", lambda s: "send_payment" if s["status"] == "approved" else END,
                              ["send_payment", END])
builder.add_edge("send_payment", END)
graph = builder.compile(checkpointer=InMemorySaver())  # a checkpointer is REQUIRED for interrupts

config = {"configurable": {"thread_id": "payment-1"}}

# --- Run until the pause ---
result = graph.invoke({"vendor": "XYZ Logistics", "amount": 185000}, config)
question = result["__interrupt__"][0].value
print(f"\n⏸️  PAUSED. The graph is waiting. It asks: {question}")
print("   Where is it paused? next node =", graph.get_state(config).next)

# (In a web app the server would stop here, and resume hours later when the manager clicks.
#  The state is saved, so nothing is lost — that's what DocuMind's Documents tab does.)

answer = input("\nType y = approve, n = reject, or a number = approve with a corrected amount: ").strip().lower() or "n"

# --- Resume with the human's answer ---
result = graph.invoke(Command(resume=answer), config)
print(f"\nFinal status: {result['status']}  |  amount: INR {result['amount']:,.0f}")

# 👉 DocuMind's Workflow 1 pauses like this for invoices above INR 1,00,000
#    (app/agents/ingest_graph.py -> human_review_node).
