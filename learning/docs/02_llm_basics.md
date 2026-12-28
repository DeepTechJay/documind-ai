# Phase 1 — LLM Fundamentals: talking to an AI 🤖

> **Goal:** understand what really happens when you "talk" to an LLM,
> and build your first chatbot.

**How to study this phase:** for each step, read its section below → run the script → look at the output → read the script's code (it's short and fully commented).

```
learning/lessons/phase1_llm_basics/
├── step1_first_call.py   → ask a question, look inside the answer
├── step2_messages.py     → roles + the "no memory" secret
├── step3_temperature.py  → the creativity knob
├── step4_streaming.py    → word-by-word answers
├── step5_prompting.py    → 4 ways to ask the same thing
└── step6_chatbot.py      → 🎉 your first chatbot
app/llm.py                → the ONE place DocuMind gets its LLM from
```

Run any step from the project folder (venv on):
```powershell
python -m learning.lessons.phase1_llm_basics.step1_first_call
```

---

## 🧱 `app/llm.py` — our LLM brick

```python
from app.llm import get_llm
llm = get_llm()            # Groq
llm = get_llm("gemini")    # Gemini
```
- Inside, it uses LangChain's **`init_chat_model("provider:model")`**, a **universal adapter**.
- **Analogy:** a universal phone charger. Different phones (OpenAI, Groq, Gemini, Claude), one charger.
- **Why it matters:** the rest of the app never cares *which* LLM is used. To switch to OpenAI one day, change one line.
- 🎤 *Interview:* "I made the app **provider-agnostic** with `init_chat_model`, so we can switch LLMs without touching business logic."

---

## Step 1 — Your first call (`.invoke`)

```python
response = llm.invoke("Explain what an invoice is in one simple sentence.")
```
- `.invoke()` = send the question, **wait**, get the full answer.
- The answer is an **`AIMessage`** object, not plain text. Inside it:
  - `response.text` → the answer text
  - `response.usage_metadata` → **tokens** used
  - `response.response_metadata` → extra info (model name, etc.)

### 🔢 Tokens: what you saw
```
Groq:   input_tokens 81, output_tokens 66, reasoning 30
Gemini: input_tokens 11, output_tokens 26
```
- The question was the same, yet Groq counted **81** input tokens and Gemini **11**. Why?
  Some models quietly add their own hidden instructions to every request. Those count as tokens too.
- **Reasoning tokens (30):** `gpt-oss` is a **reasoning model**. It "thinks" silently before answering, like doing rough work on scrap paper. That thinking costs tokens too.
- 💡 Tokens matter because **limits and prices are counted in tokens**, not words.

---

## Step 2 — Messages and the BIG secret 🤫

### The 3 main message types
| Type | Who | Analogy |
|---|---|---|
| `SystemMessage` | You (the developer), setting rules | Job description given to a new employee |
| `HumanMessage` | The user | A customer's question |
| `AIMessage` | The LLM's reply | The employee's answer |
| `ToolMessage` | Result of a tool (Phase 2) | A report the employee asked for |

### The secret: **LLMs have NO memory**
What you saw:
```
🙋 My name is Ravi...      🤖 Hello Ravi!
🙋 What is my name?        🤖 I don't have any information about your name.   ← forgot!
```
- Every `.invoke()` is a **brand-new conversation**. The LLM is **stateless**.
- **Analogy:** a call centre where each call goes to a different person who has never heard of you.

### So how does ChatGPT "remember"?
**The app sends the WHOLE conversation again, every single time.**
```python
history = [HumanMessage("My name is Ravi"), AIMessage("Hello Ravi!"), HumanMessage("What is my name?")]
llm.invoke(history)   # 🤖 "Your name is Ravi."
```
- **Analogy:** before each call, you hand the new person a printed copy of all earlier calls.
- 🎤 *Interview favourite:* "LLMs are stateless. 'Memory' means the app stores the conversation and resends it, or a summary of it. In LangGraph this is done by a **checkpointer** (Phase 7)."

---

## Step 3 — Temperature 🌡️

What you saw:
```
temperature 0   → DocuMind, DocuMind, DocuMind, DocuMind
temperature 1.5 → Vellum, LexiScan, PaperWhisper, DocuMind
```
### How it works (simple)
For every next word, the LLM has a list of choices with chances:
```
"Docu" 60%   "Page" 20%   "Lexi" 10%   "Vellum" 2% ...
```
- **Temperature 0:** always pick the top choice → same answer every time.
- **High temperature:** sometimes pick less likely choices → variety and creativity.

| Use case | Temperature |
|---|---|
| Extract invoice amount, classify, write SQL | **0** (facts, consistency) |
| Chatbot replies | ~0.3 (a little warmth) |
| Brainstorm names, marketing text | 0.8–1.5 |

⚠️ Two real-world surprises we hit:
- **Reasoning models** (like `gpt-oss`) vary less with temperature, because they think first.
- **Newer Gemini models ignore temperature** completely (fixed settings). So `get_llm` doesn't send it to Gemini.

---

## Step 4 — Streaming 🌊

```python
for chunk in llm.stream(prompt):
    print(chunk.text, end="", flush=True)
```
What you saw:
```
invoke: waited 1.6s before seeing ANY text
stream: first words after only 0.7s
```
- `.stream()` gives the answer in **small pieces (chunks)** as the LLM writes them.
- The **total time is about the same**, but the user sees words almost immediately, so the app **feels faster**.
- **Analogy:** a waiter bringing dishes as each is ready, instead of making you wait for the whole meal.
- Chunks can be **added together**: `chunk1 + chunk2 + ...` = the full message (used in step 6).
- 🎤 *Interview:* "Streaming improves **perceived latency**, which is important for chat UIs."

---

## Step 5 — Prompt engineering ✍️

Same task, asked 4 ways: *"Is this an invoice, contract, resume or policy?"*

| Technique | What you do | What you got |
|---|---|---|
| **1. Zero-shot** | Just ask | Correct, but a long essay with a table 😅 |
| **2. Few-shot** | Show 2 examples first | `contract` ✅ |
| **3. Role + rules + format** | "You are an expert. Reply ONLY with the type." | `contract` ✅ (clean) |
| **4. Step-by-step** (chain of thought) | "List clues first, then FINAL: type" | Clues + `FINAL: contract` ✅ (explainable) |

### Key lessons
- **Code needs predictable answers.** A one-word `contract` is easy to use in code. An essay isn't.
- **Few-shot** = learning by example. Like showing a new employee 2 filled forms before giving them a blank one.
- **Delimiters** (`<document> ... </document>`) separate *your instructions* from *their text*. This also helps defend against **prompt injection** (Phase 10).
- **Chain of thought** = "show your working". Better on tricky cases, and you can see *why* it decided.
- Next phase: **structured output** = a *guaranteed* format (not just asking nicely).

---

## Step 6 — Your first chatbot 🎉

It combines everything:
```
loop:
  1. read user text          → add HumanMessage to history
  2. trim history            → keep system + last 10 messages
  3. stream the answer       → print word by word, collect chunks
  4. save the answer         → add AIMessage to history
```

### 🧠 Context management (`trim_messages`)
- The history list grows with every message. But LLMs have a **context window** (a max size).
- Too long → error, slow, and costly.
- So we **keep only the most recent messages** (and always the system message).
- **Analogy:** a whiteboard. When it's full, erase the oldest notes but keep the title.
- Other strategies (good to know for interviews):
  - **Summarise** old messages into a short note
  - **Count tokens** instead of messages (more exact)
  - Store long-term facts separately (**long-term memory**, Phase 7)

✅ **You've now built JD project #1: "AI-powered chatbot".**

---

## ✍️ Try it yourself (5-minute exercises)

1. In `step2_messages.py`, change the system message to *"You are a pirate accountant"*. Run it. 🏴‍☠️
2. In `step3_temperature.py`, change `MODEL` to `"openai/gpt-oss-120b"`. Does temperature change answers as much?
3. In `step5_prompting.py`, replace the document with a resume-like text. Do all 4 techniques still work?
4. In `step6_chatbot.py`, set `MAX_MESSAGES = 2`. Tell it your name, ask 2 other questions, then ask your name. What happens, and why?
5. Open **LangSmith → Tracing → documind**. Click a chatbot call and see the **whole history** being sent.

---

## 🎤 Interview questions (with simple answers)

1. **What is a token?** → A small piece of text (~¾ of a word). LLM limits and prices are counted in tokens.
2. **Do LLMs remember previous messages?** → No, they're stateless. The app resends the conversation history each time.
3. **What is temperature?** → It controls randomness. 0 = consistent answers (good for extraction), higher = creative.
4. **What's the difference between system and human messages?** → System sets the rules and role (from the developer). Human is the user's input.
5. **Why use streaming?** → Users see the answer start almost immediately, so the app feels faster.
6. **What is few-shot prompting?** → Giving the model a few examples in the prompt so it follows the pattern.
7. **What is chain-of-thought prompting?** → Asking the model to reason step by step before answering. It improves accuracy on tricky tasks.
8. **How do you handle long conversations?** → Trim old messages, summarise them, or count tokens to stay inside the context window.
9. **What is a reasoning model?** → A model that "thinks" (generates hidden reasoning tokens) before answering, for example gpt-oss or OpenAI o-series.
10. **How did you make your app work with multiple LLM providers?** → LangChain's `init_chat_model` gives one interface. I wrapped it in a `get_llm()` function, so switching providers is a config change.
