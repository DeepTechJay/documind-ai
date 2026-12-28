# Phase 6 — LangGraph Basics: workflows as graphs 🕸️

> **Goal:** understand what a LangGraph graph is (state, nodes, edges),
> make it take decisions, put an LLM inside it, and build a ReAct agent **by hand**.

**How to study this phase:** for each step, read its section below → run the script → look at the output → read the script's code (it's short and fully commented).

```
learning/lessons/phase6_langgraph_basics/
├── step1_first_graph.py              → state + nodes + edges (no LLM)
├── step2_conditional_routing.py      → decisions (conditional edges) + reducers (no LLM)
├── step3_llm_in_graph.py             → an LLM node that routes questions (mini supervisor)
└── step4_react_agent_from_scratch.py → 🎉 an agent with a LOOP, built by hand
app/agents/ingest_graph.py            → DocuMind's real upload workflow (uses all of this)
```

Run any step from the project folder (venv on):
```powershell
python -m learning.lessons.phase6_langgraph_basics.step1_first_graph
```
Steps 1 and 2 need **no API key** (no LLM). Steps 3 and 4 call Groq.

---

## 🤔 First: why LangGraph? Isn't a chain enough?

In Phase 2 (`03_langchain_core.md`) we built **chains**: `prompt | llm | parser`.
A chain is a **straight line**: A → B → C. Always the same path. Always forward.

Real AI apps need more:

| Need | Example in DocuMind | Chain? | Graph? |
|---|---|---|---|
| **Branching** (decisions) | Big invoice → human. Small invoice → save. | ❌ | ✅ |
| **Loops** (try again) | Agent: call tool → think → call another tool → ... | ❌ | ✅ |
| **Shared state** | Every step reads/writes the same "notebook" | partly | ✅ |
| **Pause & resume** | Wait for a manager's approval (Phase 7) | ❌ | ✅ |
| **Memory** | Remember the conversation (Phase 7) | ❌ | ✅ |

- **What it is (one line):** LangGraph lets you draw your AI workflow as a **flowchart**, and then run that flowchart.
- **Analogy:** a chain is a **train track** (one fixed route). A graph is a **road map** (junctions, U-turns, stops).
- 🎤 *Interview:* "Chains are for fixed, linear steps. I use LangGraph when I need **branching, loops, state, human approval or memory**, which is what agents need. It gives me **control** over every step."

---

## 🧱 The 5 words you must know

| Word | Plain meaning | Hospital analogy |
|---|---|---|
| **State** | The shared notebook every step reads and writes | The patient's file |
| **Node** | One step = a normal Python function | One doctor |
| **Edge** | An arrow: "after this, go there" | "After reception, go to the nurse" |
| **START / END** | Special names for the entry and the exit | Hospital front door / exit door |
| **compile()** | Check the drawing and turn it into something you can run | The hospital opens for patients |

**The golden rule:** a node gets the **whole state**, and returns **only the fields it changed**.
LangGraph merges those changes into the state, then follows the edge to the next node.

---

## Step 1 — Your first graph (no LLM)

A tiny invoice calculator: read the amount → add 18% GST → compute the total.

```python
class InvoiceState(TypedDict):     # 1. STATE: a dict with fixed keys
    text: str
    amount: float
    gst: float
    total: float

def add_gst(state: InvoiceState) -> dict:   # 2. NODE: a plain function
    return {"gst": state["amount"] * 0.18}  #    returns ONLY what changed

builder = StateGraph(InvoiceState)          # 3. GRAPH
builder.add_node("add_gst", add_gst)
builder.add_edge(START, "read_amount")
builder.add_edge("read_amount", "add_gst")
...
builder.add_edge("compute_total", END)
graph = builder.compile()
graph.invoke({"text": "Invoice from ABC Traders: INR 45,000 for office chairs"})
```

- **`TypedDict`** = a normal Python dict, but you list its keys and types up front. Like a printed form with fixed boxes.
- **`compile()`** checks the graph (e.g. there is a START edge, every edge points to a real node) and gives you an object with `.invoke()` and `.stream()`, just like chains.
- **`draw_mermaid()`** prints the graph as **Mermaid** text. Paste it at https://mermaid.live to see the picture.

### What you'll see (real output)
```
Running the graph:
  📖 read_amount  -> amount = 45000.0
  🧮 add_gst      -> gst = 8100.0
  ➕ compute_total -> total = 53100.0

Final state: {'text': 'Invoice from ABC Traders: INR 45,000 ...', 'amount': 45000.0, 'gst': 8100.0, 'total': 53100.0}

graph TD;
	__start__ --> read_amount;
	read_amount --> add_gst;
	add_gst --> compute_total;
	compute_total --> __end__;
```
- Notice: we started with **only** `text`. Each node filled in one more box. The final state has all four.
- This is still a straight line. A chain could do this too. The power comes next.
- 🎤 *Interview:* "A LangGraph node is just a function: state in, partial update out. The framework merges the update."

---

## Step 2 — Decisions (conditional edges) + reducers

### Part A: conditional edges
- **What it is:** an arrow with a **question** on it. A small function looks at the state and returns the **name** of the next node.
- **Analogy:** a traffic police officer at a junction. "Truck? Go left. Car? Go straight."

```python
def route(state: State) -> str:
    if state["vendor"] in {"Shady Supplies"}:
        return "flag_vendor"
    if state["amount"] > 100_000:
        return "manager_review"
    return "auto_approve"

builder.add_conditional_edges("check_invoice", route, ["auto_approve", "manager_review", "flag_vendor"])
```
- The list at the end = **all places it might go**. LangGraph uses it to draw the diagram (dotted arrows `-.->`).

### Part B: reducers
- **What it is:** a rule that says **how** a node's update is merged into the state.
- Default rule = **replace** the old value.
- With a reducer you can say **add to the list** instead.

```python
class State(TypedDict):
    decision: str                                   # default: REPLACE
    log: Annotated[list[str], operator.add]         # reducer: APPEND
```
- `Annotated[list, operator.add]` means: "when a node returns `{"log": ["x"]}`, do `old_log + ["x"]`".
- **Analogy:** a whiteboard (replace = wipe and rewrite) vs a diary (append = add a new line, keep the old ones).
- Without the reducer, `auto_approve` would **wipe out** the line written by `check_invoice`.

### What you'll see (real output)
```
ABC Traders     -> AUTO-APPROVED
   · checked invoice from ABC Traders for INR 53,100
   · small amount -> approved automatically

XYZ Logistics   -> SENT TO MANAGER
   · checked invoice from XYZ Logistics for INR 185,000
   · big amount -> needs a manager

Shady Supplies  -> BLOCKED
   · checked invoice from Shady Supplies for INR 5,000
   · vendor is on the blocked list!
```
- Same graph, three different paths. Each `log` has **two** lines: one from each node (thanks to the reducer).
- 🧾 **In DocuMind:** `app/agents/ingest_graph.py` uses exactly this. After extraction, `needs_approval()` returns `"human_review"` for invoices above `APPROVAL_THRESHOLD` (INR 1,00,000), else `"save"`.
- 🎤 *Interview:* "A conditional edge is a routing function that returns the next node's name. A reducer controls how updates merge, for example `operator.add` to append instead of overwrite."

---

## Step 3 — An LLM inside a graph (mini router)

Nodes can contain **anything**, including LLM calls. Here an LLM reads the question and picks a department.

```python
class State(MessagesState):     # ready-made: {"messages": [...]} with an APPEND reducer
    department: str

class Route(BaseModel):
    department: Literal["finance", "hr", "legal"]

def classify(state: State) -> dict:
    llm = get_llm().with_structured_output(Route)     # Phase 2: guaranteed format
    decision = llm.invoke([SystemMessage("Which department ...?"), *state["messages"]])
    return {"department": decision.department}

builder.add_conditional_edges("classify", lambda s: s["department"], ["finance", "hr", "legal"])
```

### 📨 `MessagesState`
- **What it is:** a ready-made state with one key, `messages`, a list of chat messages.
- Its reducer is **`add_messages`**: new messages are **appended** (and a message with the same id is replaced, not duplicated).
- You can extend it (`class State(MessagesState): department: str`) to add your own boxes.
- It also accepts plain dicts like `{"role": "user", "content": "..."}` and turns them into `HumanMessage`.

### Why `Literal` + structured output?
- The LLM's answer **becomes the name of the next node**. If it said "Finance dept." the graph would crash.
- `Literal["finance", "hr", "legal"]` forces one of exactly three words. Safe routing.

### What you'll see (sketch, needs Groq)
```
🙋 Has the XYZ Logistics invoice been paid yet?
   -> routed to FINANCE: 💰 Finance team: we'll check the invoice and payment status.

🙋 Can I carry forward my unused annual leave?
   -> routed to HR: 👥 HR team: we'll help with leave and policies.

🙋 What is the termination clause in our CloudNet agreement?
   -> routed to LEGAL: ⚖️ Legal team: we'll review the contract terms.
```
- **Analogy:** a hospital receptionist (the LLM) who reads your problem and sends you to the right department.
- 🧾 **In DocuMind:** this is a tiny version of the **supervisor** in `app/agents/chat_graph.py`. It routes to `rag_agent`, `sql_agent`, `summarizer_agent` or `general` (full story in `09_multi_agent.md`).
- 🎤 *Interview:* "For LLM-based routing I use structured output with a `Literal` type, so the route is always a valid node name."

---

## Step 4 — A ReAct agent from scratch (a graph with a LOOP) 🎉

### 🔁 What is ReAct?
- **What it is (one line):** **Re**ason + **Act**. The LLM thinks, uses a tool, looks at the result, thinks again... until it can answer.
- **Analogy:** a student solving a maths problem with a calculator. Think → press keys → read the result → think → ... → write the final answer.

### The graph
```
START -> agent ──(wants a tool?)──yes──> tools ──┐
           ▲            │ no                      │
           │            ▼                         │
           │           END                        │
           └──────────────────────────────────────┘   <- the LOOP
```

```python
tools = [get_invoice, add_numbers]
llm = get_llm().bind_tools(tools)              # the LLM now KNOWS these tools exist

def agent(state: MessagesState) -> dict:
    system = SystemMessage("You are an accounts assistant. Use tools for lookups and maths.")
    return {"messages": [llm.invoke([system, *state["messages"]])]}

builder = StateGraph(MessagesState)
builder.add_node("agent", agent)
builder.add_node("tools", ToolNode(tools))               # runs the requested tools
builder.add_edge(START, "agent")
builder.add_conditional_edges("agent", tools_condition)  # -> "tools" or END
builder.add_edge("tools", "agent")                       # 👈 THE LOOP
```

### The 3 prebuilt helpers
| Piece | What it does |
|---|---|
| `bind_tools(tools)` | Tells the LLM the tool names + descriptions. The LLM can now reply with **tool_calls** instead of text. |
| `ToolNode(tools)` | A ready-made node. It reads the `tool_calls` in the last AI message, runs those Python functions, and adds one `ToolMessage` per result. |
| `tools_condition` | A ready-made routing function. Last message has `tool_calls`? → `"tools"`. No? → `END`. |

- The edge `tools → agent` is the loop. A chain **cannot** do this. That's why agents are built on graphs.
- `graph.stream(..., stream_mode="updates")` prints each node **as it finishes** (more in Phase 7).

### What you'll see (sketch, needs Groq)
```
🙋 What is the total of the unpaid invoices among INV-2026-001, CN-2026-077 and GL-5521?

[agent] 🤖 calls: [('get_invoice', {'invoice_number': 'INV-2026-001'}), ('get_invoice', {'invoice_number': 'CN-2026-077'}), ('get_invoice', {'invoice_number': 'GL-5521'})]
[tools] 🔧 result: {'vendor': 'ABC Traders', 'amount': 53100, 'status': 'unpaid'}
[tools] 🔧 result: {'vendor': 'CloudNet Solutions', 'amount': 12500, 'status': 'paid'}
[tools] 🔧 result: {'vendor': 'GreenLeaf Stationery', 'amount': 8400, 'status': 'unpaid'}
[agent] 🤖 calls: [('add_numbers', {'numbers': [53100, 8400]})]
[tools] 🔧 result: 61500.0
[agent] 🤖 FINAL: The total of the unpaid invoices is INR 61,500 (CloudNet is already paid).
```
- Count the loop: agent → tools → agent → tools → agent → END. **Two** trips round the loop.
- The LLM may call the three lookups at once (**parallel tool calls**) or one by one. Both are fine.

### 🆚 `create_agent` vs this graph
In Phase 2 (`03_langchain_core.md`) you wrote one line:
```python
agent = create_agent(get_llm(), tools=tools, system_prompt="...")
```
**`create_agent` builds this exact graph for you** (a model node, a tools node, and the loop between them), plus extras like **middleware**.

| | `create_agent` | Hand-built graph |
|---|---|---|
| Code | 1 line | ~10 lines |
| Control | Standard ReAct loop | You can add any node, branch or check |
| When to use | Normal tool-using agent | Custom flow (approval step, guard, extra routing) |

- 🧾 **In DocuMind:** each specialist in `app/agents/specialists.py` is built with `create_agent` (the quick way). The **outer** workflows (`ingest_graph.py`, `chat_graph.py`) are hand-built graphs, because they need custom steps.
- 🎤 *Interview favourite:* "`create_agent` is a prebuilt LangGraph graph: an LLM node and a tool node in a loop, routed by whether the last message has tool calls. I built it by hand once so I understand what's inside."

---

## 🧾 Putting it together: DocuMind's upload workflow

Open `app/agents/ingest_graph.py`. You can now read every line:

```
START → load → classify → extract ──(needs_approval)──┬─► human_review ──(after_review)──┬─► save → index → END
                                                      └─► save                           └─► reject → END
```
- **State:** `IngestState(TypedDict, total=False)`. `total=False` = every box is optional (filled step by step).
- **Nodes:** `load_node`, `classify_node`, `extract_node`, `human_review_node`, `save_node`, `index_node`, `reject_node`.
- **Conditional edges:** `needs_approval` (step 2 idea) and `after_review`.
- `human_review_node` uses `interrupt()` to **pause**. That's Phase 7 (`08_langgraph_advanced.md`).

---

## ✍️ Try it yourself (5-minute exercises)

1. In `step1_first_graph.py`, add a node `round_total` after `compute_total` that rounds the total to the nearest 100. Don't forget the edges!
2. In `step2_conditional_routing.py`, remove `Annotated[..., operator.add]` (make it `log: list[str]`). Run it. How many log lines do you get now, and why?
3. In `step2_conditional_routing.py`, add an invoice with `amount: 100_000` exactly. Which route? Change `>` to `>=` and try again.
4. In `step3_llm_in_graph.py`, add an `"it"` department (laptop problems). Update the `Literal`, the node, and the edge list.
5. Copy the Mermaid text from step 4 into https://mermaid.live. Find the loop arrow.

---

## 🎤 Interview questions (with simple answers)

1. **What is LangGraph?** → A library to build AI workflows as graphs: nodes (steps), edges (arrows) and a shared state. It supports loops, branching, memory and human approval.
2. **LangChain chain vs LangGraph?** → A chain is a fixed straight line. LangGraph adds branching, loops, shared state and pause/resume. Agents need these.
3. **What is the State?** → The shared data (usually a `TypedDict`) that every node reads. Each node returns only the fields it changed, and LangGraph merges them.
4. **What is a reducer?** → A rule for merging a node's update into the state. Default is replace. `operator.add` or `add_messages` appends to a list.
5. **What is `MessagesState`?** → A prebuilt state with a `messages` list that uses the `add_messages` reducer, so new messages are appended.
6. **What is a conditional edge?** → An edge with a routing function. It looks at the state and returns the name of the next node.
7. **What does `compile()` do?** → Checks the graph structure and returns a runnable with `.invoke()` / `.stream()`. It's also where you attach a checkpointer (Phase 7).
8. **Explain the ReAct pattern.** → The LLM reasons, calls a tool, sees the result, and repeats until it can answer. In LangGraph: agent node → `tools_condition` → `ToolNode` → back to agent.
9. **What do `ToolNode` and `tools_condition` do?** → `ToolNode` runs the tools the LLM asked for and returns `ToolMessage`s. `tools_condition` routes to the tools node if the last message has tool calls, otherwise to END.
10. **How does `create_agent` relate to LangGraph?** → It builds a ReAct graph for you (model node + tool node in a loop). Use it for standard agents. Build the graph by hand when you need custom steps.
