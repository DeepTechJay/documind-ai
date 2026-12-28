"""
STEP 2 — Messages, roles, and the BIG secret: LLMs have NO memory.

Run:   python -m learning.lessons.phase1_llm_basics.step2_messages

You will learn:
    - the 3 main message types: System, Human, AI
    - an LLM forgets everything between calls
    - "memory" = WE send the old conversation again every time
"""

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage

from app.llm import get_llm

llm = get_llm()

# ---------------------------------------------------------------
# Part A: System message = the rules / the role
# ---------------------------------------------------------------
messages = [
    SystemMessage("You are a friendly accountant. Answer in at most 2 short sentences."),
    HumanMessage("What is GST?"),
]
reply = llm.invoke(messages)
print("=== Part A: with a System message ===")
print("🤖", reply.text)

# ---------------------------------------------------------------
# Part B: Two separate calls. Does it remember?
# ---------------------------------------------------------------
print("\n=== Part B: two separate calls (no history) ===")
first = llm.invoke("Hi! My name is Ravi and I work in accounts.")
print("🙋 Hi! My name is Ravi and I work in accounts.")
print("🤖", first.text)

second = llm.invoke("What is my name?")
print("🙋 What is my name?")
print("🤖", second.text)   # 👉 it does NOT know! Each call is a fresh start.

# ---------------------------------------------------------------
# Part C: Give it "memory" by sending the whole conversation again
# ---------------------------------------------------------------
print("\n=== Part C: sending the history ===")
history = [
    HumanMessage("Hi! My name is Ravi and I work in accounts."),
    AIMessage(first.text),            # the LLM's earlier answer
    HumanMessage("What is my name?"), # the new question
]
third = llm.invoke(history)
print("🙋 What is my name?   (sent together with the earlier messages)")
print("🤖", third.text)   # 👉 now it knows, because WE reminded it
