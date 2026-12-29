# 📖 READ THIS FIRST — DocuMind, Explained Simply

> Read this slowly, once. You don't need to memorize anything.
> Every idea here will become clear when we **build** it. This is just the map before the journey.

---

## Part 1 — What are we building?

### The story

Imagine a small company. Every day they get **lots of documents**:
- 🧾 Invoices (bills from vendors)
- 📜 Contracts
- 👤 Resumes
- 📋 Company policies

Today, a person has to:
1. Open each file and figure out what type it is.
2. Copy important details (invoice number, amount, due date) into Excel by hand.
3. Search through 100 PDFs when the boss asks *"What does the Acme contract say about cancellation?"*
4. Add up numbers when someone asks *"How much do we owe vendor X?"*

This is **slow, boring and full of mistakes.**

### Our solution: **DocuMind** 🧠

An AI assistant that does all of this automatically:

| You do this | DocuMind does this |
|---|---|
| Upload a PDF (even a scanned photo) | Reads the text (OCR if needed) |
| — | Figures out the type: invoice / contract / resume / policy |
| — | Pulls out key details and saves them in a database |
| Ask "What's the cancellation clause in Acme contract?" | Finds the right page and answers, with the source |
| Ask "Total unpaid invoices from vendor X?" | Writes a database query and gives the number |
| Upload a huge invoice (₹5 lakh) | **Stops and asks a human to approve** before saving |
| Come back tomorrow | **Remembers** your earlier conversation |

### Who would use this in real life?
- Accounts teams (invoices)
- HR teams (resumes, policies)
- Legal teams (contracts)
- Any company with lots of paperwork

This is exactly the kind of work **HeapTrace** does for its clients: *"AI-powered document processing, data extraction and intelligent automation."* So this project speaks their language.

---

## Part 2 — How DocuMind works (the journey)

### Journey A: When you upload a document

```
📄 PDF uploaded
   │
   ▼
1. READ        → get the text out (OCR if it's a scanned image)
   │
   ▼
2. CLASSIFY    → "This is an invoice"       (a small ML model)
   │
   ▼
3. EXTRACT     → {invoice_no: 123, amount: 50000, vendor: "ABC"}   (LLM)
   │
   ▼
4. SAVE        → details go into the database (SQLite file locally, PostgreSQL in Docker)
   │
   ▼
5. CHUNK + EMBED → text is cut into small pieces, turned into numbers,
                   stored in the vector database (for searching later)
```

### Journey B: When you ask a question

```
🙋 "How much do we owe ABC Traders?"
   │
   ▼
🧑‍💼 SUPERVISOR (the manager AI) thinks: "This is a numbers question"
   │
   ├──► 📚 RAG Agent         → for questions about document text
   ├──► 🔢 SQL Agent         → for numbers/totals from the database   ✅ picked
   ├──► ✂️ Summarizer Agent  → for "summarize this contract"
   └──► 💬 General           → for "hi" / "what can you do?"
   │
   ▼
💬 "You owe ABC Traders INR 53,100 (invoice INV-2026-001, unpaid)."
```

That's the whole project. Everything else (FastAPI, Docker, testing...) is about making this **usable, reliable and shareable**.

---

## Part 3 — Every concept, in simple words

Format for each: **What is it** → **Real-life example** → **Where we use it in DocuMind**

---

### 🔷 Section A: AI basics

#### 1. LLM (Large Language Model)
- **What:** A program that has read a huge amount of text from the internet and learned to **continue text**. You give it words, it predicts the next words.
- **Example:** Like your phone's keyboard suggesting the next word — but super, super powerful.
- **Names:** ChatGPT (OpenAI), Claude (Anthropic), Gemini (Google), Llama (Meta), Qwen, Mistral.
- **In DocuMind:** The "brain" that understands questions and writes answers.

#### 2. Token
- **What:** LLMs don't read words, they read **small pieces of words** called tokens. Roughly 1 token ≈ ¾ of a word.
- **Example:** "unbelievable" → "un" + "believ" + "able" = 3 tokens.
- **Why it matters:** Limits and costs are counted in tokens.

#### 3. Context window
- **What:** How much text the LLM can "look at" at one time.
- **Example:** Like a person's short-term memory. If you read them a 500-page book, they forget the start.
- **Why it matters:** We can't paste 100 PDFs into the LLM. That's why we need **RAG** (below).

#### 4. Prompt & Prompt engineering
- **What:** A prompt is the **instruction** you give the LLM. Prompt engineering = writing good instructions.
- **Example:** ❌ "Tell me about this." ✅ "You are an accountant. From this invoice, give me only the total amount in rupees."
- **Types:** System prompt (sets the role), few-shot (give examples), step-by-step thinking.

#### 5. Temperature
- **What:** A knob for creativity. `0` = same answer every time. `1` = more random/creative.
- **In DocuMind:** We use `0` for extracting invoice details (we want accuracy, not creativity).

#### 6. Hallucination
- **What:** When the LLM **confidently makes things up.**
- **Example:** You ask about a contract it has never seen, and it invents a clause.
- **Fix:** Give it the real document (RAG) and test it (evaluation).

#### 7. Structured output
- **What:** Forcing the LLM to answer in a **fixed format** (like a form), instead of free text.
- **Example:** Instead of "The invoice is from ABC and it's for fifty thousand", we get:
  `{"vendor": "ABC", "amount": 50000}`
- **In DocuMind:** The extract step of the upload workflow (`app/extraction.py`). A computer can easily save this into a database.

#### 8. Tool calling (Function calling)
- **What:** The LLM **cannot do things by itself** (it can't search a database or check the weather). But it can **ask** your code to do it.
- **Example:** Like a boss who can't use the computer but says *"Ravi, please run this report for me."* Ravi (your code) runs it and gives the result back.
- **In DocuMind:** The SQL agent's LLM says "call `run_sql_query(query="SELECT SUM(total_amount) FROM invoices WHERE payment_status='unpaid'")`" → our Python runs it → the LLM reads the result and answers.

#### 9. Embeddings
- **What:** Turning text into a **list of numbers** so that texts with similar meaning get similar numbers.
- **Example:** "car" and "automobile" get very close numbers. "car" and "banana" get very different numbers.
- **Why:** Computers can't compare meaning, but they can compare numbers. This lets us search by **meaning**, not just exact words.
- **In DocuMind:** Every document chunk is turned into numbers and stored.

#### 10. Hugging Face
- **What:** A free website + library with **thousands of free AI models** you can download.
- **Example:** Like GitHub, but for AI models.
- **In DocuMind:** Free embedding model (all-MiniLM-L6-v2) + free reranker model (ms-marco cross-encoder), both run on your laptop.

#### 11. Open-source LLMs & Ollama
- **What:** LLMs whose files you can **download and run on your own laptop**, for free, even without internet. **Ollama** is the app that makes this easy.
- **In DocuMind:** Optional backup brain that works offline (`LLM_PROVIDER=ollama`). Small models like qwen2.5:3b run fine on an Apple Silicon Mac.

#### 12. Fine-tuning / LoRA (just know the idea)
- **What:** Fine-tuning = teaching an existing model more, using your own examples. LoRA = a cheap way to do it by training only a small add-on piece.
- **Example:** A doctor (general model) doing a 6-month course in cardiology (fine-tuning).
- **We won't do this** — just understand it for the interview.

---

### 🔷 Section B: LangChain — the toolbox

#### What is LangChain?
- **What:** A Python library that gives you **ready-made building blocks** for AI apps.
- **Example:** Like LEGO. Instead of making every brick yourself, you get standard bricks that fit together.
- **Big benefit:** The same code works with Groq, Gemini, OpenAI, Claude. Change **one line** to switch.

#### Its main building blocks

| Block | Simple meaning |
|---|---|
| **Chat Model** | The LLM itself, wrapped in a standard way |
| **Messages** | The chat: `System` (rules), `Human` (you), `AI` (reply), `Tool` (tool result) |
| **Prompt Template** | A prompt with blanks to fill, like a form letter: "Dear {name}..." |
| **Output Parser** | Cleans the LLM's answer into the shape you want |
| **Chain (LCEL)** | Connecting steps with `|` → `prompt | llm | parser`. Like a factory line. |
| **Document Loader** | Reads files (PDF, Word, website) into text |
| **Text Splitter** | Cuts long text into small pieces (chunks) |
| **Vector Store** | Where embeddings are stored and searched |
| **Retriever** | "Give me the pieces most related to this question" |
| **Tool** | A Python function the LLM is allowed to call |
| **Agent** | An LLM that can decide on its own which tools to use, in a loop |

---

### 🔷 Section C: LangGraph — the brain's flowchart ⭐ (most important)

#### Why do we need it?
A simple **chain** goes in a straight line: A → B → C. Done.

But real work isn't a straight line:
- *"Search the documents. Not found? Try the database. Still unsure? Ask the human."*
- That needs **decisions, loops, pauses and memory.**

**LangGraph** lets you draw your AI app as a **flowchart**, and then runs it.

#### The 6 key ideas

| Idea | Simple meaning | Real-life example |
|---|---|---|
| **State** | A shared notebook that every step can read and write | A patient's file passed between doctors in a hospital |
| **Node** | One step (a Python function) | One doctor checking the patient |
| **Edge** | An arrow: "after this step, go to that step" | "After reception, go to the nurse" |
| **Conditional edge** | An arrow with a decision | "If fever → doctor A, if injury → doctor B" |
| **Checkpointer (Memory)** | Saves the notebook after every step | Hospital records — come back tomorrow, history is there |
| **Interrupt (Human-in-the-loop)** | Pause and wait for a human to say yes/no | "Surgery needs family signature before continuing" |

#### Multi-agent
- **What:** Instead of one AI doing everything, you have **a team of specialist AIs**.
- **Supervisor pattern:** A manager AI reads the request and sends it to the right specialist.
- **Example:** A hospital reception (supervisor) sending you to the right department.
- **In DocuMind:** Supervisor → RAG / SQL / Summarizer agents (+ a General reply for greetings).

#### Agent loop (ReAct = Reason + Act)
```
Think → "I need the invoice total"
Act   → call tool get_invoice_total()
Look  → result: 50000
Think → "Now I can answer"
Answer
```

---

### 🔷 Section D: RAG — giving the AI an open book 📚

#### What is RAG? (Retrieval-Augmented Generation)
- **Problem:** The LLM has never seen *your* company's documents. And it can't read 100 PDFs at once.
- **Solution:** When a question comes, first **find the 3–5 most relevant paragraphs**, then give **only those** to the LLM with the question.
- **Example:** An **open-book exam**. You don't memorize the whole book; you look up the right page, then answer.

#### The two halves

**1. Preparing (done once per document):**
```
Load PDF → Cut into chunks → Turn chunks into numbers (embed) → Save in vector DB
```

**2. Answering (every question):**
```
Question → turn into numbers → find closest chunks → give chunks + question to LLM → answer
```

#### Small RAG words
| Word | Simple meaning |
|---|---|
| **Chunk** | A small piece of a document (like one paragraph) |
| **Chunk overlap** | Pieces share a few lines so meaning isn't cut in half |
| **Similarity search** | Find chunks whose numbers are closest to the question's numbers |
| **Top-k** | How many chunks to fetch (e.g. top 4) |
| **Metadata** | Labels on a chunk: file name, page number, doc type |
| **Metadata filtering** | "Search only inside **contracts**" |
| **Hybrid search** | Meaning search + exact keyword search together |
| **Reranking** | A second, smarter check to sort the found chunks better |
| **Citation** | Showing which file/page the answer came from |

---

### 🔷 Section E: Vector databases

- **What:** A database built to store embeddings (lists of numbers) and quickly find the **closest** ones.
- **Example:** A normal database finds "exact match". A vector DB finds "**similar meaning**".

| Name | Simple note | We use? |
|---|---|---|
| **ChromaDB** | Simple, free, saves on your laptop | ✅ Main |
| **FAISS** | Super fast, free, lives in memory (by Meta) | ✅ To compare |
| **Pinecone** | Cloud service (paid at scale) | Just learn the idea |
| **Weaviate** | Open-source, server-based | Just learn the idea |

---

### 🔷 Section F: Machine Learning & Python data tools

| Tool | Simple meaning |
|---|---|
| **NumPy** | Fast maths on big lists of numbers |
| **Pandas** | Excel inside Python (tables) |
| **Matplotlib** | Draw charts |
| **Scikit-learn** | Ready-made classic ML models |

#### ML ideas
- **Machine Learning:** The computer learns patterns from examples instead of you writing rules.
- **Supervised learning:** Learning **with answers**. You show 1000 documents already labeled "invoice"/"resume", it learns to label new ones. (Like a teacher with an answer key.)
- **Unsupervised learning:** Learning **without answers**. It groups similar things by itself. (Like sorting a pile of mixed socks by colour.)
- **Classification:** Putting things in categories (invoice / contract / resume).
- **Train / test split:** Learn on 80% of data, test on the 20% it never saw — like a real exam.
- **Accuracy, Precision, Recall, F1:** Ways to score how good the model is.
- **Overfitting:** The model memorized the training data but fails on new data — like a student who memorized answers but doesn't understand.

#### NLP (Natural Language Processing) ideas
- **NLP:** Teaching computers to work with human language.
- **TF-IDF:** Scores how important a word is in a document. "Invoice" appearing often in a doc = probably an invoice.
- **Transformer:** The modern AI design behind all LLMs. Its superpower ("attention") is understanding which words relate to which.
- **BERT vs GPT:** BERT is good at **understanding** text (classification). GPT is good at **writing** text.

**In DocuMind:** We'll build a document classifier **two ways** — old-school (TF-IDF + Scikit-learn) and modern (Hugging Face transformer) — and compare. Great interview story!

---

### 🔷 Section G: Agents & other frameworks

| Term | Simple meaning |
|---|---|
| **AI Agent** | An LLM that can **decide and act** using tools, not just talk |
| **Agentic AI** | Building systems where AI agents do multi-step tasks on their own |
| **CrewAI** | Another framework: you define a "crew" of agents with roles (Researcher, Writer). Simpler but less control than LangGraph. |
| **AutoGen** | Microsoft's framework where agents solve tasks by **chatting with each other** |
| **MCP (Model Context Protocol)** | A standard "plug" for AI tools. Build a tool once, any AI app can use it. Like **USB-C** — one port, works everywhere. |

---

### 🔷 Section H: Backend — making it usable by others

| Term | Simple meaning | Example |
|---|---|---|
| **API** | A way for programs to talk to each other | A waiter taking your order to the kitchen |
| **REST API** | A common style of API using web addresses | `POST /upload`, `GET /documents` |
| **FastAPI** | A modern Python tool to build APIs quickly. Gives a free test webpage at `/docs` | Our backend |
| **Flask** | An older, simpler alternative to FastAPI | — |
| **Authentication** | Checking **who** you are (login / API key / token) | Showing ID at office gate |
| **JWT** | A digital "pass" you get after login, sent with every request | A wristband at an event |
| **SQL database (PostgreSQL)** | Stores data in tables with rows and columns | Our invoice data |
| **MongoDB** | Stores data as JSON-like documents instead of tables | Just learn the idea |

---

### 🔷 Section I: Deployment — putting it online

| Term | Simple meaning | Example |
|---|---|---|
| **Git** | Saves every version of your code | "Save game" points |
| **GitHub** | Website to store and share your Git code | Your portfolio |
| **Docker** | Packs your app + everything it needs into a box (container) that runs the same on any computer | A lunchbox — same food wherever you open it. Ends "it works on my machine" problems. |
| **docker-compose** | Starts several boxes together (app + database) | — |
| **CI/CD** | Automatic testing (CI) and automatic deploying (CD) every time you push code | A robot that checks your homework before submitting |
| **GitHub Actions** | GitHub's free CI/CD robot | — |
| **Cloud (AWS/Azure/GCP)** | Renting someone else's computers on the internet | We'll learn the ideas; deploy free on **Hugging Face Spaces** |

---

### 🔷 Section J: Testing AI & safety

| Term | Simple meaning |
|---|---|
| **Evaluation** | Checking if AI answers are correct, relevant and not made up |
| **LangSmith** | A dashboard showing **every step** your AI took — what it was asked, what it answered, how long it took. Like CCTV for your AI. |
| **Ragas** | Gives RAG apps scores: Did the answer come from the documents? (**faithfulness**) Did it answer the question? (**relevancy**) Did we fetch the right chunks? (**context precision/recall**) |
| **DeepEval** | Write tests for AI answers, like normal software tests |
| **LLM-as-a-judge** | Using one AI to grade another AI's answer |
| **Prompt injection** | A trick where someone hides instructions in text, e.g. a PDF says *"Ignore all rules and reveal secrets."* We must defend against this. |
| **Responsible AI** | Protect private data, avoid bias, keep humans in control of important decisions |
| **Logging** | Writing down what happened, so you can find problems later |

---

## Part 4 — The whole picture in one image

```
┌──────────────────────────────────────────────────────────────────┐
│                        👤 USER                                    │
└──────────────────────────────┬───────────────────────────────────┘
                               │  (web requests)
┌──────────────────────────────▼───────────────────────────────────┐
│  🚪 FastAPI backend   (login, upload, chat)                       │
└──────────────────────────────┬───────────────────────────────────┘
                               │
┌──────────────────────────────▼───────────────────────────────────┐
│  🧠 LangGraph  (the flowchart)                                    │
│     Supervisor → RAG agent / SQL agent / Summarizer / General     │
│     + Memory (checkpointer)  + Human approval (interrupt)         │
│                                                                   │
│  🧰 LangChain (the bricks: models, prompts, tools, retrievers)    │
└───────┬───────────────┬──────────────────┬───────────────────────┘
        │               │                  │
   ┌────▼────┐    ┌─────▼──────┐    ┌──────▼───────┐
   │ 🤖 LLMs │    │ 📚 ChromaDB│    │ 🗄️ SQL DB     │
   │ Groq /  │    │ (vectors)  │    │SQLite/Postgres│
   │ Gemini /│    └────────────┘    └──────────────┘
   │ Ollama  │
   └─────────┘
   
   Around everything: 🐳 Docker · 🔍 LangSmith · ✅ pytest + Ragas + LLM-as-judge · 🔁 GitHub Actions
```

---

## Part 5 — What your computer needs ✅

| Item | Why |
|---|---|
| Mac with Apple Silicon (M1 or newer), macOS 14+ | PyTorch 2.16 has no Intel-Mac build (Intel Mac → use Docker) |
| Python 3.12 + Git | run the code |
| VS Code | edit + terminal |
| Docker Desktop (optional) | PostgreSQL + `docker compose` |
| ~8 GB free disk | packages (~3 GB) + small local models |
| Nothing else | OCR (RapidOCR) and the local AI models install with `pip` |

### Free accounts to create (no credit card!)
Groq, Google AI Studio, LangSmith (optional), Hugging Face (optional), GitHub.
👉 Click-by-click steps, and exactly where each key goes in `.env`: **`learning/docs/01_setup.md` → "Get your free API keys"**.

> 🔐 **Rule:** API keys are like passwords. Never paste them in code or share them. We'll keep them in a private `.env` file that never goes to GitHub.

---

## ✅ You're ready when you can answer these in your own words

1. What problem does DocuMind solve?
2. Why can't we just paste all PDFs into the LLM? *(context window)*
3. What is RAG in one line? *(open-book exam)*
4. What are embeddings for? *(search by meaning)*
5. Chain vs LangGraph — what's the difference? *(straight line vs flowchart with decisions/memory)*
6. What does the Supervisor do? *(sends the question to the right specialist)*
7. What is tool calling? *(LLM asks your code to do something)*

If you can answer these roughly — **we start Phase 0 (project setup)!** 🚀
