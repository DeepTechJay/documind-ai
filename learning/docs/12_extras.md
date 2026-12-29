# Phase 11 — Extras: MCP, CrewAI, local LLMs & fine-tuning theory 🧩

> **Goal:** plug DocuMind's tools into **any** AI app with **MCP**, compare LangGraph with **CrewAI**,
> run an LLM **on your own laptop** with Ollama, and understand **fine-tuning** and **cloud LLM platforms** well enough to talk about them in an interview.

**How to study this phase:** for each step, read its section below → run the script → look at the output → read the script's code (it's short and fully commented). The second half of this file is **theory only** (no code, because it would cost money or need a big GPU). Read it like a short book chapter.

```
learning/lessons/phase11_extras/
├── step1_mcp_client.py         → our agent uses DocuMind's tools through MCP
├── step2_crewai_comparison.py  → the same kind of job, built with CrewAI
└── step3_ollama_local.py       → (optional) an LLM running on your laptop
app/mcp_server.py               → DocuMind's MCP server (FastMCP)
```

Before you start (venv on, from the project folder):
```bash
pip install -r learning/requirements.txt   # adds CrewAI + MCP adapters (lesson extras)
python -m scripts.load_samples          # step 1 needs the sample documents loaded
```

Run any step:
```bash
python -m learning.lessons.phase11_extras.step1_mcp_client
```

---

## 🔌 `app/mcp_server.py` — DocuMind as an MCP server

- **What it is:** MCP (**Model Context Protocol**) is a **standard plug** that lets any AI app use any tool.
- **Analogy:** **USB-C**. Before USB-C, every phone had its own charger. Now one cable works everywhere. Build your tool **once** as an MCP server, and every MCP client can use it: Claude Desktop, Cursor, VS Code, or our own LangGraph agent.
- **Two sides:**
  - **MCP server** = the device that **offers** tools → `app/mcp_server.py`
  - **MCP client** = the laptop that **uses** them → `step1_mcp_client.py`, Claude Desktop...

How the server is built (with **FastMCP**, from the official `mcp` package):
```python
mcp = FastMCP("documind", log_level="WARNING")   # WARNING = hide noisy log lines

@mcp.tool()
def run_sql_query(query: str) -> str:
    """Run one read-only SQL SELECT query on the DocuMind database."""
    return tools.run_sql_query.invoke({"query": query})

if __name__ == "__main__":
    init_db()
    mcp.run()          # default transport = stdio
```
- `@mcp.tool()` turns a function into an MCP tool. Just like LangChain's `@tool`: the **name**, **docstring** and **type hints** tell the AI what the tool does.
- It **reuses** the tools we already built in `app/agents/tools.py`. So the same safety rules apply (read-only SQL, max 50 rows, see `11_evaluation_safety`).
- 5 tools are offered: `search_documents`, `get_database_schema`, `run_sql_query`, `list_documents`, and `ask_documind` (asks the **whole** multi-agent system from `09_multi_agent`).

**What is "stdio"?** = standard input/output. The client **starts the server as a small background program** and they talk by sending JSON messages through its input and output. No web server, no port.
**Analogy:** two people passing notes under a door.

You rarely start the server yourself. The client does it. (If you run `python -m app.mcp_server` by hand, it just sits and waits for messages. Press `Ctrl+C` to stop.)

🎤 *Interview:* "I exposed DocuMind's tools as an **MCP server** with FastMCP, so any MCP client, like Claude Desktop or my own LangGraph agent, can use them without custom integration code."

---

## Step 1 — An agent that uses tools through MCP

What the script does:
```python
client = MultiServerMCPClient({
    "documind": {
        "transport": "stdio",
        "command": sys.executable,          # the Python of our venv
        "args": ["-m", "app.mcp_server"],   # = python -m app.mcp_server
        "env": dict(os.environ),            # pass our settings to the server program
    }
})
tools = await client.get_tools()            # MCP tools -> normal LangChain tools

agent = create_agent(get_llm(), tools=[t for t in tools if t.name != "ask_documind"], ...)
result = await agent.ainvoke({"messages": [("user", question)]})
```
1. `MultiServerMCPClient` (from `langchain-mcp-adapters`) is told **how to start** our server.
2. `get_tools()` starts it and asks "what tools do you have?". The answer becomes **normal LangChain tools**.
3. `create_agent` (the same function from `09_multi_agent`) gets those tools. The agent **doesn't know or care** that they live in another program.
4. `ask_documind` is left out on purpose, to keep it simple: the agent must use the basic tools itself.

**Why `async` / `await` / `asyncio.run`?** The client has to **wait** for another program to reply. `async` lets Python wait politely without freezing. "Multi" in the name = it can connect to **many** MCP servers at once.

### What you'll see
```
🔌 Tools offered by the MCP server:
   - search_documents: ...
   - get_database_schema: ...
   - run_sql_query: ...
   ...
🙋 How many invoices are unpaid, and what is the notice period in the XYZ Logistics contract?
   🔧 agent called MCP tool: run_sql_query({...})
   🔧 agent called MCP tool: search_documents({...})
🤖 3 unpaid invoices; 60 days notice.
```
**Our real run:** the agent called `run_sql_query` **and** `search_documents` through MCP and answered **"3 unpaid invoices; 60 days notice"**. One question, two tools, two different data sources (SQL + vector store).

---

## 🖥️ (Optional) Connect DocuMind to Claude Desktop

This shows the real power of MCP: a different AI app, **zero new code**. It's optional. Skip it if you don't use Claude Desktop (the free plan is enough to try it).

1. Install **Claude Desktop** from `claude.ai/download` and sign in.
2. Find your repo's Python path. In Terminal, inside the project folder, run:
   ```bash
   echo "$(pwd)/.venv/bin/python"
   pwd
   ```
   Copy both lines. Example: `/Users/you/documind-ai/.venv/bin/python` and `/Users/you/documind-ai`.
3. In Claude Desktop: click **Claude** (top menu bar) → **Settings** → **Developer** → **Edit Config**.
   This opens the folder with `claude_desktop_config.json` (it lives in `~/Library/Application Support/Claude/`). Open that file in VS Code.
4. Paste this (use **your** paths):
   ```json
   {
     "mcpServers": {
       "documind": {
         "command": "/Users/you/documind-ai/.venv/bin/python",
         "args": ["-m", "app.mcp_server"],
         "cwd": "/Users/you/documind-ai",
         "env": { "PYTHONPATH": "/Users/you/documind-ai" }
       }
     }
   }
   ```
   *(Windows: the path is `...\.venv\Scripts\python.exe`, the file lives in `%APPDATA%\Claude\`, and in JSON every `\` is written `\\`.)*
   - `command` = the **venv's** Python (so all our packages are found).
   - `args` = run our server as a module.
   - `cwd` = start inside the repo. `PYTHONPATH` is a backup that makes `app` findable even if `cwd` is ignored.
   - Your `.env` keys are found automatically: `app/config.py` loads `.env` from the repo folder, wherever the program starts.
   - If the file already has other content, add only the `"documind": {...}` part inside `"mcpServers"`.
5. Save. **Fully quit** Claude Desktop (menu bar **Claude → Quit Claude**, or ⌘Q), then open it again.
6. In a new chat, open the **tools / connectors** menu (near the message box). You should see **documind** with its 5 tools.
7. Ask: *"Using documind, how many invoices are unpaid?"* Claude asks permission to use the tool → click **Allow**.

**If it doesn't show up:** Settings → Developer shows the server's status and a log. The usual causes: a wrong path, single `\` instead of `\\`, or documents not loaded yet.

---

## Step 2 — CrewAI: a different way to build a team of agents 👥

- **What it is:** CrewAI is another multi-agent framework. You describe a **team**: roles, goals and tasks. CrewAI runs them.
- **Analogy (cooking):**
  - **LangGraph** = you write the exact recipe, step by step (nodes, edges, state).
  - **CrewAI** = you hire a chef and a waiter and tell them their jobs.

The 3 building blocks:
```python
analyst = Agent(role="Contract Analyst", goal="Find the risky clauses in a contract",
                backstory="You are a careful legal analyst at a small company.", llm=llm)
writer  = Agent(role="Business Writer", goal="Explain contract risks to a busy manager...", ...)

find_risks  = Task(description=f"List the 3 most important risks...\n\n{contract}",
                   expected_output="3 bullet points...", agent=analyst)
write_email = Task(description="Write a 5-line email to the manager summarising these risks.",
                   expected_output="A short email", agent=writer)

crew = Crew(agents=[analyst, writer], tasks=[find_risks, write_email])
result = crew.kickoff()          # runs the tasks in order; the writer receives the analyst's output
```
| CrewAI word | Meaning | LangGraph equivalent |
|---|---|---|
| `Agent` | a role with a goal and a "backstory" (personality) | a node / an agent from `create_agent` |
| `Task` | one job, with the expected result | what a node does |
| `Crew` | the team; runs tasks **in order** (sequential) | the graph with its edges |

**The LLM part (still free):** CrewAI has **its own** `LLM` class, not LangChain's.
- Groq's API speaks the **same "language" as OpenAI's API** (it's "OpenAI-compatible").
- So the script uses CrewAI's **OpenAI connector** and just points it at Groq's address: `base_url="https://api.groq.com/openai/v1"` with your Groq key. No OpenAI account, no money.
- If `.env` (or the terminal) has `LLM_PROVIDER=gemini`, it uses Gemini instead: `LLM(model="gemini/<GEMINI_MODEL>")`.
- If Groq says "rate limit": `LLM_PROVIDER=gemini python -m learning.lessons.phase11_extras.step2_crewai_comparison` (Windows: `$env:LLM_PROVIDER="gemini"; python -m ...`)
- The script also turns **telemetry off** (`CREWAI_TELEMETRY_OPT_OUT`), so CrewAI doesn't send usage data.

### What you'll see
CrewAI prints each agent "thinking" and working, then:
```
================ FINAL EMAIL ================
<a short email to the manager about the XYZ Logistics contract risks>
```

### Why DocuMind uses LangGraph, not CrewAI
CrewAI = **less code**, great for quick role-based prototypes.
LangGraph = **exact control**: our own state, conditional routing, **checkpointer memory**, **`interrupt()` human approval**, streaming. A production business app needs those. (See the comparison table at the end.)

🎤 *Interview:* "CrewAI is quicker for role-based prototypes. I chose LangGraph for DocuMind because I needed exact control over routing, memory with checkpointers and human-in-the-loop approval."

---

## Step 3 — Ollama: an LLM on your own laptop (optional) 💻

- **What it is:** Ollama runs open-source LLMs **locally**: no internet, no API key, no rate limits.
- **Analogy:** Groq/Gemini = **renting** a big brain in someone else's data centre. Ollama = a **small brain living in your own computer**: private, offline, but slower and less smart.
- **Where it's used:** companies with **secret documents** that must never leave the building (banks, hospitals, law firms).

### Install it (free, ~2 GB download)
1. Go to **ollama.com/download** → click **Download for macOS** → open the downloaded file → drag **Ollama** into **Applications** → open it.
2. Ollama starts in the background (a small llama icon appears in the menu bar at the top of the screen).
3. Open a **new** Terminal window and download a small model:
   ```bash
   ollama pull qwen2.5:3b
   ollama list                 # you should see qwen2.5:3b
   ollama run qwen2.5:3b       # optional: chat with it in the terminal (type /bye to exit)
   ```
4. Back in VS Code's terminal (venv on), run:
   ```bash
   python -m learning.lessons.phase11_extras.step3_ollama_local
   ```

### What the script does
1. Checks if Ollama is running (it listens on `http://localhost:11434`). If not, it **prints the install steps** and exits politely.
2. Checks that the model from `.env` (`OLLAMA_MODEL`, default `qwen2.5:3b`) is downloaded.
3. Asks the **same question** to `get_llm("ollama")` and `get_llm("groq")` and prints both answers with the time taken.

**What you'll see:** two answers. Usually the local one is slower (it runs on your CPU) and a bit simpler, but it works **with no internet**.

### Run the WHOLE DocuMind app locally
Set this in `.env`:
```
LLM_PROVIDER=ollama
```
- `get_llm()` now returns the Ollama model everywhere. **No other code changes.** That's the payoff of the `get_llm()` brick from Phase 1.
- Embeddings and reranking are **already local** (Hugging Face models), and the database is local too.
- Backup models are switched off for Ollama (a local model has no rate limits). With `LLM_PROVIDER=gemini`, Gemini goes first and Groq becomes the backup.
- ⚠️ Small local models are **weaker at tool calling**, so agents may make more mistakes. (And if a Groq key is still in `.env`, the Prompt Guard check from `app/guardrails.py` still calls Groq. Leave `GROQ_API_KEY` empty for a 100% offline run; the regex rules still protect you.)

🎤 *Interview:* "I made the LLM provider a config setting, so DocuMind can run fully local with Ollama for sensitive documents, at the cost of some quality."

---

# 📖 THEORY ONLY (no code: this project spends zero money)

## 1. Prompting vs RAG vs fine-tuning: which one when?

Three ways to make an LLM do what you want:

| | **Prompting** | **RAG** | **Fine-tuning** |
|---|---|---|---|
| **What it is** | Better instructions + examples in the prompt | Look up your documents, paste the relevant parts into the prompt | **Re-train** the model a little on your own examples |
| **Analogy** | Giving a smart new employee clear instructions | Giving them an **open-book exam** with the company files | Sending them on a **training course** so new habits stick |
| **Changes the model?** | No | No | **Yes** (its weights) |
| **Good for** | Format, tone, simple tasks | **Facts**, private/fresh data, citations | **Behaviour/style**: always output a strict format, domain jargon, a small cheap model doing one job well |
| **Bad for** | Lots of knowledge | Teaching a new skill or style | Facts that change often (you'd re-train every time) |
| **Cost / effort** | Lowest | Medium | Highest (data + GPU + evaluation) |

**Rule of thumb (say this in interviews):**
1. **Start with prompting.**
2. Need **knowledge** (your documents, fresh data)? → **RAG**.
3. Still need a specific **behaviour** the prompt can't get reliably, or want a **smaller, cheaper** model? → **fine-tune**.
4. They **combine**: a fine-tuned model can still use RAG.

**In DocuMind:** answering from contracts and policies = **RAG** (facts change when new documents arrive, and we need citations). Extraction = **prompting + structured output** (works well already). Fine-tuning a small model to extract invoices would be the next step **if** we needed it cheaper or offline.

## 2. LoRA, QLoRA and PEFT in plain words

**The problem:** a 7-billion-parameter model has 7 billion numbers (weights). Re-training all of them ("full fine-tuning") needs huge GPUs.

- **PEFT** (Parameter-Efficient Fine-Tuning) = the family name: **train only a tiny part** of the model, freeze the rest.
  - **Analogy:** instead of rewriting a whole textbook, you add **sticky notes** to some pages.
- **LoRA** (Low-Rank Adaptation) = the most popular PEFT method. It freezes the original weights and adds **small extra matrices ("adapters")** next to some layers. Only those are trained, often **less than 1%** of the parameters.
  - The adapter file is small (a few MB to a few hundred MB). You can keep **one base model + many adapters** (one for invoices, one for contracts) and swap them.
- **QLoRA** = **Q**uantized LoRA: first shrink the frozen base model to **4-bit** (see quantization below), then train LoRA adapters on top. Much less GPU memory, so a 7B model can be fine-tuned on **one free/cheap GPU**.

🎤 *Interview:* "LoRA freezes the base model and trains small low-rank adapter matrices, so fine-tuning is cheap. QLoRA does the same on a 4-bit quantized base model to save even more memory. Both are PEFT methods."

## 3. How you'd fine-tune a small model on free Google Colab (conceptual)

Google Colab's free tier gives you a notebook with a small GPU (usually an **NVIDIA T4, ~15 GB**) for a few hours. Enough for QLoRA on a 1B–8B model. The steps:

1. **Collect data:** a few hundred to a few thousand **examples** of input → desired output.
   DocuMind example: `invoice text` → `{"invoice_number": "...", "total_amount": 53100, ...}`. (Our existing extraction results could become training data.)
2. **Format it** as chat/instruction pairs (system, user, assistant), and keep **10–20% aside for testing**.
3. **Load a small base model in 4-bit** (e.g. a 1B–3B Llama, Qwen or Gemma) with Hugging Face `transformers` + `bitsandbytes`.
4. **Add LoRA adapters** with the `peft` library.
5. **Train** with `trl`'s `SFTTrainer` (Supervised Fine-Tuning), for 1–3 passes over the data. Libraries like **Unsloth** make this faster on free GPUs.
6. **Evaluate** on the held-out examples **before and after** (the same idea as `11_evaluation_safety`). If it's not clearly better than prompting, don't use it.
7. **Save** the adapter (or merge it into the model), push it to the **Hugging Face Hub**, and optionally convert it to **GGUF** to run it in **Ollama**.

Watch out for: **overfitting** (memorises training data, fails on new data), **bad/biased data** (the model learns your mistakes), and **forgetting** general skills.

## 4. Quantization

- **What it is:** storing the model's numbers with **fewer bits**, so it's smaller and faster.
- **Analogy:** saving a photo as a smaller JPEG. Slightly less detail, much smaller file. Or rounding ₹53,127.4589 to ₹53,127.
- **Tiny example (7B model, weights only):**

| Precision | Bits per number | Size (approx.) |
|---|---|---|
| FP16 / BF16 | 16 | ~14 GB |
| INT8 | 8 | ~7 GB |
| 4-bit (INT4 / NF4 / Q4) | 4 | ~4 GB |

- **Trade-off:** small quality loss, big memory saving. 4-bit is the usual sweet spot for laptops.
- **In DocuMind:** the `qwen2.5:3b` model Ollama downloads is **already 4-bit quantized** (GGUF format). That's why a 3B model is only ~2 GB and runs on a normal laptop.
- Common formats: **GGUF** (Ollama, llama.cpp, CPU-friendly), **GPTQ / AWQ** (GPU), **bitsandbytes NF4** (used in QLoRA training).

## 5. Cloud LLM platforms (one line each)

Big companies often get LLMs through their cloud provider (security, billing, data stays in their account). All are **paid**, so theory only here:

- **AWS Bedrock** — Amazon's service to call many models (Claude, Llama, Mistral, Amazon Nova...) through one AWS API, plus managed RAG ("Knowledge Bases") and agents.
- **Azure OpenAI** (inside Azure AI Foundry) — OpenAI's GPT models hosted in Microsoft Azure, with enterprise security and private networking.
- **GCP Vertex AI** — Google Cloud's ML platform: Gemini and other models, plus tools for training, fine-tuning, deploying and evaluating.

With LangChain, switching to them is still one line with `init_chat_model` (e.g. `"bedrock_converse:..."`, `"azure_openai:..."`, `"google_vertexai:..."`), exactly like our `get_llm()` (see `13_deployment` for deployment).

## 6. LangGraph vs CrewAI vs AutoGen

| | **LangGraph** | **CrewAI** | **AutoGen** (Microsoft) |
|---|---|---|---|
| **Main idea** | You draw a **graph**: state + nodes + edges | A **team** of role-based agents doing tasks | Agents that **talk to each other** in a conversation |
| **Analogy** | A detailed recipe / flowchart | Hiring a team and giving job titles | A group chat of experts |
| **Control** | **Highest**: you decide every step and branch | Medium: CrewAI decides the flow from tasks | Lower: flow comes from the conversation |
| **Memory** | Built-in **checkpointers** (per thread) | Built-in memory options | Conversation history |
| **Human-in-the-loop** | First-class: `interrupt()` + `Command(resume=...)` | Possible (human input on tasks) | Possible (a "human" agent in the chat) |
| **Learning curve** | Steeper | Easiest | Medium |
| **Best for** | Production apps needing reliability and exact control | Quick prototypes, content/research crews | Research, agents debating/coding together |
| **In DocuMind** | ✅ The real app (`09_multi_agent`) | Step 2 comparison | Theory only |

Note: Microsoft now steers new projects to its **Microsoft Agent Framework**, AutoGen's successor. The "group chat of agents" idea is the same.

🎤 *Interview:* "LangGraph gives explicit control with a state graph, checkpointers and interrupts, which is why I used it for production-style flows. CrewAI is faster for role-based prototypes, and AutoGen is conversation-driven multi-agent."

---

## ✍️ Try it yourself (5-minute exercises)

1. In `step1_mcp_client.py`, remove the filter so the agent also gets `ask_documind`. Ask the same question. Which tool does it pick now?
2. Add a new tool to `app/mcp_server.py`: `count_documents()` that returns how many documents exist (hint: reuse `tools.list_documents`). Re-run step 1 and check it's listed.
3. In `step2_crewai_comparison.py`, add a third agent, a "Negotiator", with a task "Suggest 2 changes we should ask the vendor for". Add it to the `Crew`.
4. (If you installed Ollama) In `.env`, set `LLM_PROVIDER=ollama` and run `python -m learning.lessons.phase11_extras.step1_mcp_client`. Does the small local model still call the right tools?
5. Explain to a friend, in 3 sentences, when you'd choose RAG over fine-tuning. No jargon allowed.

---

## 🎤 Interview questions (with simple answers)

1. **What is MCP?** → Model Context Protocol: an open standard for connecting AI apps to tools and data. Build a tool server once, and any MCP client (Claude Desktop, Cursor, your own agent) can use it. Like USB-C for AI tools.
2. **MCP server vs client? What is stdio transport?** → The server offers tools; the client (AI app) uses them. With stdio, the client starts the server as a child program and they exchange JSON messages through its input/output.
3. **How did you use MCP in DocuMind?** → I wrapped our existing tools with FastMCP in `app/mcp_server.py`. A LangGraph agent loads them with `langchain-mcp-adapters`' `MultiServerMCPClient`, and Claude Desktop can use the same server through a config file.
4. **LangGraph vs CrewAI?** → LangGraph: explicit graph, full control, checkpointers, interrupts: good for production. CrewAI: role-based agents and tasks, less code: good for quick prototypes.
5. **Why run a local LLM?** → Privacy (data never leaves the machine), no rate limits, works offline, no per-call cost. Downsides: slower and less capable, needs decent hardware.
6. **When would you fine-tune instead of using RAG?** → RAG for knowledge and facts that change; fine-tuning for a consistent behaviour, style or format, or to make a small cheap model good at one task. Start with prompting, then RAG, then fine-tuning.
7. **What are LoRA and QLoRA?** → LoRA trains small adapter matrices while the base model stays frozen (a PEFT method). QLoRA does that on a 4-bit quantized base model to save memory.
8. **What is quantization?** → Storing model weights with fewer bits (16 → 8 → 4). Smaller and faster, with a small quality loss. Ollama models are usually 4-bit GGUF.
9. **How would you fine-tune on a tight budget?** → QLoRA on a small open model in free Google Colab (T4 GPU) with Hugging Face `transformers`, `peft` and `trl`, a few hundred good examples, and evaluation before/after.
10. **Name the main cloud LLM platforms.** → AWS Bedrock, Azure OpenAI (Azure AI Foundry), Google Vertex AI. They host models with enterprise security; LangChain can switch to them with `init_chat_model`.

---

✅ **Recap:** DocuMind's tools now work in **any MCP client**, you've seen how **CrewAI** compares to LangGraph, you can run the app **fully local** with Ollama, and you can explain **prompting vs RAG vs fine-tuning, LoRA/QLoRA, quantization and cloud platforms**. Next: `13_deployment.md` (Docker, CI, Hugging Face Spaces), then `14_interview_prep.md`.

```bash
git add .
git commit -m "Phase 11: MCP server + client, CrewAI comparison, Ollama, fine-tuning theory"
```
