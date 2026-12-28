# Phase 7 — LangGraph Advanced: memory, pauses, streaming, parallel work 🧠⏸️

> **Goal:** give graphs a **memory**, make them **pause for a human**, **stream** their progress,
> run work **in parallel**, remember users **across chats**, and build graphs from **smaller graphs**.

**How to study this phase:** for each step, read its section below → run the script → look at the output → read the script's code (it's short and fully commented).

```
learning/lessons/phase7_langgraph_advanced/
├── step1_memory.py              → checkpointer + thread_id (short-term memory), time travel
├── step2_human_in_the_loop.py   → interrupt() + Command(resume=...)  (asks YOU to type)
├── step3_streaming.py           → stream modes: updates / values / messages
├── step4_map_reduce_send.py     → Send API: many workers in parallel
├── step5_long_term_memory.py    → Store + Runtime context (memory across chats)
└── step6_subgraphs.py           → a whole graph used as one node
app/agents/memory.py             → DocuMind's checkpointer (SqliteSaver)
app/agents/ingest_graph.py       → pauses big invoices for approval
app/agents/chat_graph.py         → chat with memory per thread
```

Run any step from the project folder (venv on):
```powershell
python -m learning.lessons.phase7_langgraph_advanced.step1_memory
```
Steps 2 and 6 need **no API key**. Steps 1, 3, 4, 5 call Groq.

---

## Step 1 — Memory with a checkpointer 💾

Remember Phase 1 (`02_llm_basics.md`)? **LLMs have no memory.** We had to keep a `history` list and resend it by hand.
LangGraph can do this for you.

- **What it is (one line):** a **checkpointer** saves the whole state after **every step**, under a **`thread_id`**.
- **Analogy:** a **video-game save point**. The `thread_id` is the **save-slot name**. Load the same slot → you continue where you left off.

```python
graph = builder.compile(checkpointer=InMemorySaver())   # 👈 the only change needed

config = {"configurable": {"thread_id": "ravi"}}
graph.invoke({"messages": [{"role": "user", "content": text}]}, config)
```
- We send **only the new message**. The checkpointer loads the old ones, and the `add_messages` reducer appends the new one.
- Different `thread_id` = different save slot = **fresh memory**.

### Which checkpointer?
| Checkpointer | Saved where | Use |
|---|---|---|
| `InMemorySaver` | RAM (lost when the program stops) | learning, tests |
| `SqliteSaver` | one file | **DocuMind** (`storage/checkpoints.db`) |
| `PostgresSaver` | PostgreSQL | big production apps |

Same idea, one line different.

### Look inside + time travel ⏪
```python
state = graph.get_state(config)                    # the LATEST snapshot
len(state.values["messages"])                      # -> 4
history = list(graph.get_state_history(config))    # EVERY snapshot, newest first
len(history)                                       # -> 6
```
- Why 6? Each `.invoke()` saves **3** snapshots: the input arrives, the start step, and after `chatbot` runs. Two calls on thread `ravi` → 6.
- Each snapshot has a `checkpoint_id`. Pass it in the config to **re-run from an old point**. That's **time travel**.
- **Analogy:** "Undo" history in a document. You can jump back to any version and try again.

### What you'll see (sketch, needs Groq)
```
[ravi] 🙋 Hi, I'm Ravi from the accounts team. Keep answers to one line.
[ravi] 🤖 Hi Ravi! How can I help the accounts team today?

[ravi] 🙋 What's my name and team?
[ravi] 🤖 You're Ravi from the accounts team.          ← remembers!

[meera] 🙋 What's my name?
[meera] 🤖 I don't know your name yet. What is it?     ← new thread, fresh memory

=== Saved state of thread 'ravi' ===
number of messages saved: 4
number of checkpoints (saved snapshots): 6
```
(The two numbers at the bottom are real: we checked them with a fake LLM.)

- 🧾 **In DocuMind:** `app/agents/memory.py` has `get_checkpointer()`, which returns one `SqliteSaver` on `storage/checkpoints.db` (git-ignored). Both graphs use it:
  - `chat_graph.py`: `ask(question, thread_id)`. The API uses thread id `f"{user}:{thread_id}"`, so users can't read each other's chats.
  - `ingest_graph.py`: each document has its own slot, `ingest-{document_id}`.
- Because it's a **file**, memory survives a server restart.
- 🎤 *Interview favourite:* "LLMs are stateless. In LangGraph I add memory by compiling with a **checkpointer**. It saves the state after each step under a `thread_id`. In production I'd use a database-backed one like SqliteSaver or PostgresSaver."

---

## Step 2 — Human-in-the-loop: pause and wait ⏸️

Some actions are too important for AI alone: paying money, deleting data, emailing a client.

- **What it is (one line):** `interrupt(...)` **stops** the graph in the middle of a node, saves it, and hands a question to a human. `Command(resume=answer)` continues from that exact spot.
- **Analogy:** a **manager's approval stamp**. A big bank transfer waits on the desk until the manager signs. Nothing is lost while it waits.

```python
def human_approval(state: PaymentState) -> dict:
    answer = interrupt({"question": "Approve this payment?", "vendor": state["vendor"], "amount": state["amount"]})
    if answer == "y":
        return {"status": "approved"}
    if answer.replace(".", "").isdigit():          # the human typed a corrected amount
        return {"status": "approved", "amount": float(answer)}
    return {"status": "rejected"}

graph = builder.compile(checkpointer=InMemorySaver())   # REQUIRED for interrupts

result = graph.invoke({"vendor": "XYZ Logistics", "amount": 185000}, config)   # runs until the pause
result["__interrupt__"][0].value                                               # the question
graph.invoke(Command(resume="y"), config)                                      # continue
```
- **Why a checkpointer is required:** the paused state must be **saved somewhere**, so the graph can wake up later.
- The value you pass in `Command(resume=...)` becomes the **return value of `interrupt()`**.
- ⚠️ On resume, the paused node **starts again from its first line**. `interrupt()` then returns the answer instead of pausing. So don't put "do once" actions (like sending an email) *before* `interrupt()` in the same node.
- The 3 classic human decisions: **approve** → continue, **reject** → stop, **edit** → continue with corrected data. This script supports all three.

### What you'll see (real output, typing `y`)
```
🤖 Prepared payment: INR 185,000 to XYZ Logistics

⏸️  PAUSED. The graph is waiting. It asks: {'question': 'Approve this payment?', 'vendor': 'XYZ Logistics', 'amount': 185000}
   Where is it paused? next node = ('human_approval',)

Type y = approve, n = reject, or a number = approve with a corrected amount: y
✅ PAID INR 185,000 to XYZ Logistics

Final status: paid  |  amount: INR 185,000
```
- Type `150000` → `Final status: paid | amount: INR 150,000` (edited).
- Type `n` (or just press Enter) → `Final status: rejected | amount: INR 185,000`. `send_payment` never runs.

### 🧾 In DocuMind: `app/agents/ingest_graph.py`
- `needs_approval()` sends an **invoice** with `total_amount` above `settings.approval_threshold` (`APPROVAL_THRESHOLD` in `.env`, default **INR 1,00,000**) to `human_review_node`.
- `human_review_node` sets the document status to `pending_approval`, then calls
  `interrupt({"question": "Invoice above INR 100,000. Approve it?", "extracted": ...})`.
- `run_ingestion()` sees `"__interrupt__"` in the output and returns `{"status": "pending_approval", "review": ...}`.
- Hours later, the manager clicks Approve/Reject in the **Documents tab**. The API calls
  `resume_ingestion(document_id, approved)` → `graph.invoke(Command(resume={"approved": approved}), config)` with thread `ingest-{document_id}`.
- `after_review()` then goes to `save` (approved) or `reject`.
- Because the checkpointer is SQLite, the paused invoice survives even a server restart.
- 🎤 *Interview:* "For high-value invoices I used LangGraph's `interrupt()`. The graph pauses, its state is checkpointed, and the API resumes it later with `Command(resume=...)`. That's human-in-the-loop for risky actions."

---

## Step 3 — Streaming a graph 🌊

- **What it is (one line):** `.stream()` reports progress **while** the graph runs, instead of waiting for the end like `.invoke()`.
- **Analogy:** a food-delivery app. "Order accepted → cooking → out for delivery", instead of silence until the doorbell rings.

The graph: `draft` (LLM writes a reply) → `polish` (LLM makes it more polite).

| `stream_mode` | What you get | Use it for |
|---|---|---|
| `"updates"` | After each node: **node name + what it changed** | progress messages, logs |
| `"values"` | After each node: the **full state** | debugging |
| `"messages"` | LLM **tokens** one by one, from inside any node, plus metadata | the chat "typing" effect |

```python
for event in graph.stream(start, stream_mode="updates"):
    for node, update in event.items():
        print(f"✔ node '{node}' finished -> ...")

for token, meta in graph.stream(start, stream_mode="messages"):
    meta["langgraph_node"]          # WHICH node is talking ("draft" or "polish")
    print(token.text, end="", flush=True)
```
- The script shows `"updates"` and `"messages"`. `"values"` is only described (try it in the exercises).

### What you'll see (sketch, needs Groq)
```
=== stream_mode='updates' (one event per finished node) ===
✔ node 'draft' finished -> 'Thank you for reaching out. Invoice INV-2026-001 is not overdue; it is due next we'...
✔ node 'polish' finished -> 'Dear Partner, thank you kindly for your message. Invoice INV-2026-001 is schedu'...

=== stream_mode='messages' (tokens as they are generated) ===

[draft] Thank you for your message. Invoice INV-2026-001 is due next week ...
[polish] Dear Partner, thank you so much for checking in ...
```
- In `"messages"` mode the words appear **little by little**.
- 🧾 **In DocuMind:** the same idea powers progress updates and the typing effect in chat UIs. Step 4 of `02_llm_basics.md` explained *why* (perceived latency).
- 🎤 *Interview:* "LangGraph has several stream modes: `updates` for per-node progress, `values` for the full state, and `messages` for token streaming from inside nodes."

---

## Step 4 — Parallel work with the Send API (map-reduce) 🔀

Task: summarize 3 documents, then write one combined report. One by one is slow.

- **What it is (one line):** `Send` lets a routing function create **N parallel tasks**, one per item, each with its **own small input**.
- **Analogy:** a **manager handing out copies of one task to several workers**. "You take file 1, you take file 2..." Then the manager merges their notes.
- **Map-reduce:** **MAP** = split the work and do pieces at the same time. **REDUCE** = combine the results.

```python
class OverallState(TypedDict):
    documents: list[dict]
    summaries: Annotated[list[str], operator.add]   # parallel results are ADDED together
    report: str

class DocState(TypedDict):        # the small input each worker gets
    name: str
    text: str

def fan_out(state: OverallState) -> list[Send]:
    return [Send("summarize_one", doc) for doc in state["documents"]]

builder.add_conditional_edges(START, fan_out, ["summarize_one"])   # MAP (parallel)
builder.add_edge("summarize_one", "combine")                       # REDUCE (waits for all)
```
- `Send("summarize_one", doc)` = "run node `summarize_one` with **this** doc as its input".
- The **reducer** on `summaries` is essential. Three workers write at the same time. Without `operator.add` they would overwrite each other (LangGraph actually raises an error).
- `combine` runs **once**, after **all** workers finish.
- We don't know N in advance. It could be 3 documents or 300. `Send` handles any number.

### What you'll see (sketch, needs Groq; order of ✔ lines may change)
```
  ✔ summarized contract_cloudnet_saas.pdf
  ✔ summarized policy_leave.pdf
  ✔ summarized contract_xyz_logistics.pdf

=== Summaries (made in parallel, 3.2s total) ===
- contract_xyz_logistics.pdf: A logistics services agreement between ... and XYZ Logistics ...
- contract_cloudnet_saas.pdf: A SaaS subscription contract with CloudNet Solutions ...
- policy_leave.pdf: The company leave policy covering annual, sick and casual leave ...

=== Combined report ===
We have two active vendor contracts (XYZ Logistics, CloudNet) and an updated leave policy. ...
```
- The documents come from `data/samples/` via `app.documents` (Phase 4 loaders).
- 🎤 *Interview:* "For map-reduce in LangGraph I use the `Send` API: a conditional edge returns one `Send` per item, workers run in parallel, and a reducer collects their outputs for a final combine step."

---

## Step 5 — Long-term memory with a Store 🗄️

| | Short-term memory | Long-term memory |
|---|---|---|
| Tool | **Checkpointer** | **Store** |
| Scope | **One** thread (one conversation) | **All** threads of a user |
| Holds | the messages of that chat | facts: "prefers lakhs", "works on XYZ account" |
| Analogy | notes from **today's** doctor visit | your **medical file** (allergies), seen at every visit |

- **What it is (one line):** a **Store** is a small key-value database that any thread can read and write.
- Items live in **namespaces**, like folders: `("users", "ravi")` → `{"fact": "I prefer amounts in lakhs..."}`.

```python
def chatbot(state: MessagesState, runtime: Runtime) -> dict:
    user_id = runtime.context["user_id"]               # WHO is talking
    namespace = ("users", user_id)
    if last.lower().startswith("remember"):
        runtime.store.put(namespace, f"fact-{uuid...}", {"fact": fact})   # save (unique key)
    facts = [item.value["fact"] for item in runtime.store.search(namespace)]   # load
    ...

builder = StateGraph(MessagesState, context_schema=dict)
graph = builder.compile(checkpointer=InMemorySaver(), store=InMemoryStore())
graph.invoke({"messages": [("user", text)]}, config, context={"user_id": user})
```

### 🎒 `Runtime` and `context_schema`
- **What it is:** a way to pass **extra info for this run** (like the user's id) that is **not** part of the state.
- **Analogy:** the visitor badge you show at reception. It says who you are, but it isn't written in the meeting notes.
- A node that asks for `runtime: Runtime` gets `runtime.context` (what you passed as `context=`) and `runtime.store` (the store).
- `context_schema=dict` says what the context looks like. Here, any dict.

### What you'll see (sketch, needs Groq)
```
[ravi / monday] 🙋 Remember: I prefer amounts in lakhs, and I work on the XYZ Logistics account.
   🤖 Got it, Ravi: amounts in lakhs, XYZ Logistics account.

[ravi / friday] 🙋 Which account do I work on, and how should you show amounts?
   🤖 You work on the XYZ Logistics account, and I'll show amounts in lakhs.   ← NEW thread, still knows!

[meera / meera-chat] 🙋 Which account do I work on?
   🤖 I don't have that information yet. Which account is it?                  ← different user

What the store holds for ravi: [{'fact': ' I prefer amounts in lakhs, and I work on the XYZ Logistics account.'}]
```
- Thread `friday` has **no old messages**, but the store still gives the facts.
- ⚠️ Never reuse a `thread_id` across users: the checkpointer would load the other person's chat. DocuMind prefixes thread ids with the username (`f"{user}:{thread_id}"` in `app/api/main.py`).
- In production: a database-backed store (e.g. `PostgresStore`), and let the **LLM decide** which facts are worth saving (here a simple "starts with remember" rule).
- 🧾 **In DocuMind:** the app uses **short-term** memory (checkpointer). Long-term memory is the next upgrade, e.g. remembering each user's favourite currency format.
- 🎤 *Interview:* "Short-term memory is per-thread state via a checkpointer. Long-term memory is cross-thread, stored in a Store under a namespace like `(users, user_id)`, and read inside nodes through the runtime."

---

## Step 6 — Subgraphs: graphs inside graphs 🧩

- **What it is (one line):** a compiled graph can be added as **one node** of a bigger graph.
- **Analogy:** LEGO blocks. Or a company org chart: "Finance" is one box, but inside it has its own team and process.

```python
validation_subgraph = sub.compile()                  # parse_amount -> validate

parent.add_node("receive", receive)
parent.add_node("validation", validation_subgraph)   # 👈 a whole graph as one node
parent.add_node("respond", respond)
```
- Parent and subgraph share the **same state keys** (`text`, `amount`, `valid`, `message`), so you can plug it in directly.
- `get_graph(xray=True)` draws the subgraph **expanded** inside the parent.
- Benefits: small pieces, **test each alone**, reuse, different teams can own different parts.

### What you'll see (real output)
```
📥 received: 'Invoice total INR 53100'
   ✅ valid invoice for INR 53,100
📥 received: 'Invoice total INR 0'
   ❌ invalid amount, sent back to vendor

Parent graph, with the subgraph expanded (xray):
	receive --> validation\3aparse_amount;
	validation\3avalidate --> respond;
	subgraph validation
	validation\3aparse_amount(parse_amount)
	validation\3avalidate(validate)
	validation\3aparse_amount --> validation\3avalidate;
	end
```
(`\3a` is just how Mermaid writes `:`, so the names mean `validation:parse_amount`.)

- 🧾 **In DocuMind:** each specialist (`rag_agent`, `sql_agent`, `summarizer_agent`) is its own small graph built by `create_agent`, running **inside a node** of the supervisor graph in `chat_graph.py`. The node keeps only the agent's final answer, so the chat history stays clean (see `09_multi_agent.md`).
- 🎤 *Interview:* "I split big workflows into subgraphs. Each is compiled and tested alone, then added as a node. In my supervisor, each specialist agent is a subgraph."

---

## ✍️ Try it yourself (5-minute exercises)

1. In `step1_memory.py`, print each snapshot: `for s in history: print(s.metadata["step"], s.next)`. Which snapshot has `next = ('chatbot',)`?
2. In `step2_human_in_the_loop.py`, change the `config` thread id between the first `invoke` and the resume. What happens, and why?
3. In `step3_streaming.py`, add a third loop with `stream_mode="values"` and print `len(event["messages"])` each time.
4. In `step4_map_reduce_send.py`, change `summaries` to a plain `list[str]` (no reducer). Read the error message.
5. In `step5_long_term_memory.py`, add a second "Remember: ..." message for Ravi in a third thread. Print the store again.

---

## 🎤 Interview questions (with simple answers)

1. **How do you add memory to a LangGraph app?** → Compile with a checkpointer (`InMemorySaver`, `SqliteSaver`, `PostgresSaver`) and pass a `thread_id` in the config. The state is saved after every step and reloaded next time.
2. **What is a `thread_id`?** → The id of one conversation (a save slot). Same id = same memory. Different id = fresh start.
3. **What is time travel in LangGraph?** → Every step is saved as a checkpoint. With `get_state_history` you can see them all and re-run from an old `checkpoint_id`.
4. **How does human-in-the-loop work?** → A node calls `interrupt(payload)`. The graph pauses and is checkpointed. Later you call `invoke(Command(resume=value), config)` and `interrupt()` returns that value.
5. **Why does `interrupt()` need a checkpointer?** → The paused state must be stored so the graph can continue later, maybe hours later or after a restart.
6. **Where did you use human-in-the-loop?** → In DocuMind's ingestion graph: invoices above INR 1,00,000 pause for a manager's approval, then resume via the API.
7. **What stream modes does LangGraph have?** → `updates` (what each node changed), `values` (full state after each step), `messages` (LLM tokens from inside nodes).
8. **What is the Send API?** → A way to start many parallel runs of a node, each with its own input. Used for map-reduce, with a reducer collecting the results.
9. **Short-term vs long-term memory?** → Short-term = one thread's state, via the checkpointer. Long-term = facts shared across threads, via a Store with namespaces.
10. **What is a subgraph and why use it?** → A compiled graph used as a node in another graph. It keeps big workflows modular, testable and reusable, like specialist agents inside a supervisor.
