"""
STEP 6 — Your first chatbot! 🎉  (everything from steps 1-5 together)

Run:   python -m learning.lessons.phase1_llm_basics.step6_chatbot

Commands while chatting:
    quit   -> exit
    clear  -> forget the conversation and start fresh

You will learn:
    - a chat loop = ask -> answer -> remember -> repeat
    - memory = a growing list of messages we send every time   (step 2)
    - streaming answers                                         (step 4)
    - context management: keep only the LAST few messages,
      so the list never grows bigger than the LLM's context window
"""

from langchain_core.messages import HumanMessage, SystemMessage, trim_messages

from app.llm import get_llm

llm = get_llm(temperature=0.3)  # a little warmth, still mostly focused

SYSTEM = SystemMessage(
    "You are DocuMind, a friendly assistant that helps people with business documents "
    "like invoices, contracts, resumes and policies. Keep answers short and simple."
)
MAX_MESSAGES = 10  # how many recent messages to remember (plus the system message)

history = [SYSTEM]  # the conversation so far

print("💬 DocuMind chatbot. Type 'quit' to exit, 'clear' to start fresh.\n")

while True:
    user_text = input("🙋 You: ").strip()

    if not user_text:
        continue
    if user_text.lower() == "quit":
        print("👋 Bye!")
        break
    if user_text.lower() == "clear":
        history = [SYSTEM]
        print("🧹 Memory cleared.\n")
        continue

    # 1. Add the user's message to the history
    history.append(HumanMessage(user_text))

    # 2. Context management: keep the system message + only the last MAX_MESSAGES messages.
    #    token_counter=len means "count messages, not tokens" (simple, for learning).
    history = trim_messages(
        history,
        max_tokens=MAX_MESSAGES + 1,
        token_counter=len,
        strategy="last",      # keep the most recent ones
        include_system=True,  # never throw away the system message
        start_on="human",     # the kept part must start with a human message
    )

    # 3. Stream the answer, and collect the pieces into one full message
    print("🤖 DocuMind: ", end="", flush=True)
    full_reply = None
    for chunk in llm.stream(history):
        print(chunk.text, end="", flush=True)
        full_reply = chunk if full_reply is None else full_reply + chunk  # pieces add up!
    print("\n")

    # 4. Remember the AI's answer too, so the next question has full context
    history.append(full_reply)
