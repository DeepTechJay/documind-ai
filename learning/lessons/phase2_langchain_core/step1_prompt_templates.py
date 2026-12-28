"""
STEP 1 — Prompt templates: reusable prompts with blanks to fill.

Run:   python -m learning.lessons.phase2_langchain_core.step1_prompt_templates

Simple idea:
    Like a form letter: "Dear {name}, your invoice {number} is due on {date}."
    Write the prompt ONCE, fill the blanks many times.
"""

from langchain_core.messages import AIMessage, HumanMessage
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder

from app.llm import get_llm

# ---------------------------------------------------------------
# Part A: a template with blanks {like_this}
# ---------------------------------------------------------------
prompt = ChatPromptTemplate.from_messages([
    ("system", "You are an expert {role}. Answer in at most {max_sentences} short sentences."),
    ("human", "{question}"),
])

# Fill the blanks -> we get real messages (nothing is sent to the LLM yet)
filled = prompt.invoke({"role": "accountant", "max_sentences": 2, "question": "What is a credit note?"})
print("=== Part A: the filled template ===")
for message in filled.to_messages():
    print(f"  {type(message).__name__}: {message.content}")

# Send it to the LLM
answer = get_llm().invoke(filled)
print("\n🤖", answer.text)

# Same template, different blanks -> totally different expert
filled = prompt.invoke({"role": "HR manager", "max_sentences": 1, "question": "What is a notice period?"})
print("\n🤖 (HR manager)", get_llm().invoke(filled).text)

# ---------------------------------------------------------------
# Part B: MessagesPlaceholder = a slot for a whole conversation history
# ---------------------------------------------------------------
chat_prompt = ChatPromptTemplate.from_messages([
    ("system", "You are DocuMind, a helpful document assistant."),
    MessagesPlaceholder("history"),  # 👈 the old messages go here
    ("human", "{question}"),
])
history = [
    HumanMessage("I work at Sunrise Retail in the finance team."),
    AIMessage("Nice to meet you! How can I help the finance team?"),
]
filled = chat_prompt.invoke({"history": history, "question": "Which team am I in?"})
print("\n=== Part B: with history ===")
print("🤖", get_llm().invoke(filled).text)

# 👉 In real apps, prompts live in templates like this, not in scattered f-strings.
#    Easier to read, test, reuse — and LangSmith shows exactly which values were filled in.
