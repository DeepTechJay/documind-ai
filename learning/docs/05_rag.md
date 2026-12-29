# Phase 4 — RAG: let the AI read YOUR documents 📚

> **Goal:** understand how an LLM can answer questions about documents it has never seen,
> and build DocuMind's first "ask your documents" pipeline, with sources.

**How to study this phase:** for each step, read its section below → run the script → look at the output → read the script's code (it's short and fully commented).

```
learning/lessons/phase4_rag/
├── step1_load_documents.py  → PDF and scanned image → text
├── step2_chunking.py        → cut documents into small pieces
├── step3_embeddings.py      → meaning search by hand (numbers + similarity)
├── step4_vector_stores.py   → ChromaDB vs FAISS, and "retrievers"
└── step5_rag_chain.py       → 🎉 a full RAG chain with sources
learning/lessons/common.py              → small helpers: load all 9 samples, cut them into chunks
app/documents.py             → the real "file → text" brick (PDF + OCR)
app/vectorstore.py           → the real "text → chunks → numbers → ChromaDB" brick
```

Run any step from the project folder (venv on):
```bash
python -m learning.lessons.phase4_rag.step1_load_documents
```
💡 The first run downloads a free embedding model (~90 MB) once. After that, everything in steps 1–4 runs **offline**.
Only step 5 calls an LLM (Groq).

---

## 🧠 First, the big idea: what is RAG?

- **What it is:** RAG = **Retrieval-Augmented Generation**. First *find* the right pieces of your documents, then *give them* to the LLM with the question.
- **Analogy:** an **open-book exam**. The LLM is a smart student, but it never read your company files. RAG lets it open the right page of the book before answering.
- **Tiny example:**
  ```
  Question: "How many weeks of maternity leave?"
  1. Retrieve → find the piece of policy_leave.pdf that talks about maternity leave
  2. Augment  → put that piece into the prompt
  3. Generate → LLM answers: "26 weeks [policy_leave.pdf, page 1]"
  ```
- **Why not just ask the LLM?** It has never seen your invoices. It will **guess**. A confident wrong answer is called a **hallucination**.
- **Why not paste ALL documents into the prompt?** Too many tokens (slow, costly, may not fit the context window), and the LLM gets lost in the noise.

RAG has **two halves**:
```
PREPARE (once per document):   file → text → chunks → embeddings → vector database
ASK (every question):          question → embedding → find closest chunks → LLM → answer + source
```
- **Where in DocuMind:** `app/documents.py` + `app/vectorstore.py` do the PREPARE half. `app/retrieval.py` (Phase 5) does the ASK half.
- 🎤 *Interview:* "RAG **grounds** the LLM in our own documents. It reduces hallucinations and lets us show **citations**, without retraining the model."

---

## 🧱 `app/documents.py` — file → text

```python
from app.documents import load_document
pages = load_document("data/samples/invoice_abc_traders.pdf")
# [Document(page_content="TAX INVOICE ...", metadata={"source": "invoice_abc_traders.pdf", "page": 1})]
```
- **Digital PDF** → the text is already inside. `PyPDFLoader` just pulls it out (one `Document` per page).
- **Image / scan** → the text is only **pixels**. We must *read* it with **OCR** (Optical Character Recognition).
  We use **RapidOCR**: free, runs on your laptop, installs with `pip` only (no Tesseract program to install).
- **.txt** → just read the file.
- A PDF with almost no text (a scan saved as PDF) raises a clear error: "upload it as an image instead".
- Metadata is cleaned to just `source` and `page` (pages start at **1**, human style).
- `@lru_cache` on `get_ocr_engine()` = load the OCR model **once** and reuse it (loading is slow).

## 🧱 `app/vectorstore.py` — text → searchable chunks

```python
splitter = RecursiveCharacterTextSplitter(chunk_size=800, chunk_overlap=100)
HuggingFaceEmbeddings(model_name="sentence-transformers/all-MiniLM-L6-v2",
                      encode_kwargs={"normalize_embeddings": True})
Chroma(collection_name="documind", persist_directory="storage/chroma",
       collection_metadata={"hnsw:space": "cosine"})
```
- `index_document(document_id, doc_type, pages)` → cuts pages into chunks, sticks labels on each chunk
  (`document_id`, `doc_type`, `chunk` number), and saves them to ChromaDB with ids like `doc3-chunk0`.
- `delete_document(document_id)` → removes all chunks of one document.
- `all_chunks(where)` → gives back every stored chunk (Phase 5 uses this for keyword search).
- `storage/` is in `.gitignore`: the database is **re-created** on every computer, never uploaded to GitHub.

## 🧱 `learning/lessons/common.py` — lesson helpers

- `sample_pages()` → loads all 9 files in `data/samples` and sets `doc_type` from the file name
  (`invoice_...` → invoice, `scanned_...` → invoice, `contract_...` → contract).
- `sample_chunks()` → cuts them with the **same splitter as the real app** (800/100).
  The 9 samples become just **11 chunks** (they are short documents).

---

## Step 1 — Loading documents (PDF + OCR)

```python
pages = load_document(samples / "contract_xyz_logistics.pdf")
pages = load_document(samples / "scanned_invoice_greenleaf.png")   # OCR
```
### What you'll see
```
=== 1. PDF ===
Number of pages: 1
Type of each page: Document
Metadata: {'source': 'contract_xyz_logistics.pdf', 'page': 1}
Text (first 300 chars):
 SERVICE AGREEMENT
This Service Agreement is made on 01 April 2025 between
Sunrise Retail Pvt. Ltd., Pune ("Client") and XYZ Logistics, Pune ("Service Provider")...

=== 2. Scanned image -> OCR ===
Metadata: {'source': 'scanned_invoice_greenleaf.png', 'page': 1}
Text read by OCR:
 INVOICE
GreenLeaf Stationery
22FCRoad,Pune411004          ← spaces lost!
Invoice Number:GL-5521
...
Total Amount Due: INR 8,400 (incl. GST)
Payment Status: UNPAID
```
### What's a `Document`?
- **What it is:** LangChain's box for text = `page_content` (the text) + `metadata` (labels about the text).
- **Analogy:** a photocopied page with a **sticky note** on it: "from contract_xyz_logistics.pdf, page 1".
- **Metadata** = data *about* the data. It travels with the text all the way to the final answer. That's how DocuMind can say **where** an answer came from.

### OCR is not perfect
- Notice `22FCRoad,Pune411004`: OCR dropped spaces. Real phone photos are much messier.
- That's fine: the LLM extraction step (Phase 2, structured output) understands messy text.
- In big companies: Azure Document Intelligence, AWS Textract, or vision LLMs (theory only, they cost money). The rest of the pipeline stays the same.
- 🎤 *Interview:* "Digital PDFs are parsed directly. Scanned images go through OCR. Both become `Document` objects with metadata, so the rest of the pipeline doesn't care where the text came from."

---

## Step 2 — Chunking ✂️

- **What it is:** cutting a long document into small pieces (**chunks**).
- **Analogy:** cutting a big pizza into slices. Nobody eats a whole pizza in one bite, and you only serve the slices someone asked for.
- **Why?**
  1. Search works better on small, **focused** pieces (one topic each).
  2. We send only the relevant pieces to the LLM, not whole documents (fewer tokens, more accurate).

Two knobs:
| Knob | Meaning |
|---|---|
| `chunk_size` | max **characters** per chunk |
| `chunk_overlap` | characters **repeated** between neighbour chunks, so a sentence cut at the edge still appears whole somewhere |

### What you'll see
```
Document length: 1316 characters

=== chunk_size=200, overlap=0 -> 8 chunks ===
  [177 chars] 'SERVICE AGREEMENT\n \nThis Service Agreement is made on 01 April 2025 ...'
  [167 chars] "The Service Provider will transport goods from the Client's warehouse ..."

=== chunk_size=200, overlap=50 -> 8 chunks ===
  [177 chars] 'SERVICE AGREEMENT\n \nThis Service Agreement is made on 01 April 2025 ...'
  [179 chars] "1. SERVICES\nThe Service Provider will transport goods ..."     ← heading kept!

=== chunk_size=800, overlap=100 -> 2 chunks ===
  [721 chars] 'SERVICE AGREEMENT ...'
  [682 chars] "If a delivery is late by more than 48 hours, the Service Provider will pay a penalty of\n2% ..."

=== Overlap in action ===
end of chunk 1   : ' and XYZ Logistics, Pune ("Service Provider").\n \n1. SERVICES'
start of chunk 2 : '1. SERVICES\nThe Service Provider will transport goods from t'
```
- With overlap 0, chunk 2 lost its heading "1. SERVICES". With overlap 50, the heading is repeated, so chunk 2 still knows what it's about.

### Why "Recursive"?
`RecursiveCharacterTextSplitter` tries to cut at the **most natural place** first:
```
paragraphs ("\n\n")  →  lines ("\n")  →  words (" ")  →  single characters
```
Like cutting a book at chapter ends if possible, else at paragraph ends, and only cutting mid-sentence as a last resort.

### Choosing the size = a trade-off
- **Too small** → chunks lose context. "60 days" ... 60 days of *what*?
- **Too big** → chunks mix topics, search gets fuzzy, more tokens sent to the LLM.
- DocuMind uses **800 / 100**. Metadata (`source`, `page`) is copied to every chunk automatically.
- 🎤 *Interview:* "I chose chunk size 800 with overlap 100 after looking at our documents. Clauses are short, so 800 characters holds one or two clauses. Overlap keeps sentences from being cut in half."

---

## Step 3 — Embeddings: search by MEANING 🧭

### Embedding
- **What it is:** a list of numbers (a **vector**) that captures the **meaning** of a text.
- **Analogy:** GPS coordinates for meaning. Texts that mean similar things get coordinates **close together** on a "meaning map".
  "cancel the agreement" and "terminate the contract" live next door, even with no shared words.
- **Tiny example:** `all-MiniLM-L6-v2` turns any text into **384 numbers**: `[0.02, -0.11, 0.07, ...]`.
- It's a free Hugging Face **sentence-transformers** model that runs on your laptop. No API key, no cost.

### Similarity
- **What it is:** a score for "how close are two vectors?". We use **cosine similarity**: 1 = same meaning, 0 = unrelated.
- Our vectors are **normalised** (length 1), so cosine similarity is just a **dot product**: `chunk_vectors @ q_vector`.

```python
chunk_vectors = np.array(embeddings.embed_documents([c.page_content for c in chunks]))
q_vector = np.array(embeddings.embed_query(question))
scores = chunk_vectors @ q_vector          # one score per chunk
best = scores.argsort()[::-1][:3]          # top 3 = highest scores
```
### What you'll see
```
Embedding 11 chunks...
Shape: (11, 384) (chunks x numbers)

🙋 How can we cancel the logistics agreement?
   0.45  contract_xyz_logistics.pdf   'If a delivery is late by more than 48 hours, ...'   ← has the termination clause
   0.30  contract_xyz_logistics.pdf   'SERVICE AGREEMENT ...'
   0.27  policy_expense.pdf           'SUNRISE RETAIL PVT. LTD. - EXPENSE REIMBURSEMENT POLICY ...'

🙋 What is the daily food allowance when travelling?
   0.22  policy_expense.pdf           'SUNRISE RETAIL PVT. LTD. - EXPENSE REIMBURSEMENT POLICY ...'
   0.19  policy_leave.pdf             '...'
   0.16  contract_xyz_logistics.pdf   '...'
```
- "cancel" found the chunk that says "terminate". "food allowance" found the expense policy (it says "Meals during travel"). **No shared keywords needed.** That's **semantic search**.
- **Top-k** = "give me the k best results". Here k = 3.
- Notice the scores are not very high (0.22). Small models give rough scores. The **ranking** is what matters. (Phase 5 adds a smarter second opinion: reranking.)
- 🎤 *Interview:* "Embeddings map text to vectors so that similar meanings are close. We embed chunks once, embed the question at query time, and return the top-k most similar chunks."

---

## Step 4 — Vector databases: ChromaDB and FAISS 🗄️

- **What it is:** a database that stores chunks + their vectors and finds the closest ones **fast**.
- **Analogy:** a library where books are shelved **by topic**, not alphabetically. To find "books like this one", you walk to one shelf instead of checking every book.
- Step 3 compared the question with **every** chunk. Fine for 11 chunks, too slow for 10 million.
  Vector databases use smart indexes (like **HNSW**, a "shortcut map" between neighbours) to jump close to the answer quickly.

```python
chroma = Chroma.from_documents(chunks, embeddings, collection_name="lesson",
                               collection_metadata={"hnsw:space": "cosine"})
faiss  = FAISS.from_documents(chunks, embeddings)
retriever = chroma.as_retriever(search_kwargs={"k": 2})
```
### What you'll see
```
=== ChromaDB ===
  distance 0.55 | contract_cloudnet_saas.pdf   | 'SOFTWARE SUBSCRIPTION AGREEMENT ...'
  distance 0.63 | contract_xyz_logistics.pdf   | 'SERVICE AGREEMENT ...'
  distance 0.64 | contract_cloudnet_saas.pdf   | "gets a 5% credit on that month's fee. ..."

=== FAISS ===
  distance 1.11 | contract_cloudnet_saas.pdf   | 'SOFTWARE SUBSCRIPTION AGREEMENT ...'
  distance 1.26 | contract_xyz_logistics.pdf   | 'SERVICE AGREEMENT ...'
  distance 1.28 | contract_cloudnet_saas.pdf   | "gets a 5% credit on that month's fee. ..."

FAISS saved to faiss_index/ and loaded back: 11 vectors

=== Retriever ===
  policy_leave.pdf -> 'SUNRISE RETAIL PVT. LTD. - EMPLOYEE LEAVE POLICY ...'
  policy_expense.pdf -> 'SUNRISE RETAIL PVT. LTD. - EXPENSE REIMBURSEMENT POLICY ...'
```
- Both found the CloudNet contract (the one with the 99.5% uptime SLA) first. **Different numbers, same ranking.**
- These are **distances**: **smaller = closer** (the opposite of similarity).
- FAISS is saved to `learning/outputs/faiss_index/` (ignored by Git).

### Retriever
- **What it is:** a standard LangChain piece with one job: "question in → relevant chunks out" (`retriever.invoke(question)`).
- **Analogy:** a librarian. You don't care how the shelves are organised. You ask, they bring the right books.
- Because it's a **Runnable**, it plugs straight into an LCEL chain with `|` (Phase 2, `03_langchain_core.md`). That's step 5.

### 📦 Theory box: which vector database?
| | ChromaDB | FAISS | Pinecone / Weaviate |
|---|---|---|---|
| What | A real (small) database | A search **library** by Meta | Managed **cloud** vector databases |
| Saves to disk | Yes, automatically (`storage/chroma`) | You call `save_local` / `load_local` | Stored in their cloud |
| Metadata filters | Yes, built in | Basic | Yes, strong |
| Speed / scale | Good for small–medium apps | Extremely fast, in memory | Billions of vectors, auto-scaling |
| Cost | Free, local | Free, local | Need an account (paid plans / card) → **theory only for us** |
| In DocuMind | ✅ main store | Comparison only | Not used |

LangChain gives all of them the **same interface** (`add_documents`, `similarity_search`, `as_retriever`). Switching is usually a one-line change.

### 📦 Theory box: cosine vs L2
- **Cosine** = compares the **direction** of two arrows (do they point the same way?). Ignores length. Chroma here: `distance = 1 − similarity`.
- **L2** (Euclidean) = the **straight-line distance** between two points, like a ruler on a map. FAISS uses it by default.
- When vectors are **normalised** (length 1, which we do), both give the **same ranking**. Only the numbers differ.
- 🎤 *Interview:* "Chroma for persistence and metadata filters, FAISS for raw in-memory speed, Pinecone/Weaviate for managed production scale. With normalised embeddings, cosine and L2 rank results the same way."

---

## Step 5 — A complete RAG chain 🎉

```python
rag_chain = (
    {"context": retriever | format_docs, "question": RunnablePassthrough()}
    | prompt
    | get_llm()
    | StrOutputParser()
)
```
How to read it:
```
question ─┬─► retriever (top 3 chunks) ─► format_docs ─► "context"
          └─► unchanged (RunnablePassthrough) ─────────► "question"
                                  ▼
            prompt (fills {context} and {question}) ─► LLM ─► plain text
```
- `format_docs` writes each chunk with a label: `[policy_leave.pdf, page 1]`. The LLM can copy that label into its answer = a **citation**.
- The prompt has 3 strict rules:
  1. Answer using **ONLY** the context.
  2. If it's not there, say *"I don't know based on the documents."* **Do not guess.**
  3. End with the source in brackets.
- The context sits inside `<context> ... </context>` **delimiters** (you met them in `02_llm_basics.md`).

### What you'll see (sketch; your wording will differ)
```
🙋 How many weeks of maternity leave do employees get?
🤖 Employees get 26 weeks of paid maternity leave. [policy_leave.pdf, page 1]

🙋 What is the penalty if XYZ Logistics delivers late?
🤖 If a delivery is late by more than 48 hours, XYZ Logistics pays a penalty of 2% of that
   month's fee per week of delay, capped at 10%. [contract_xyz_logistics.pdf, page 1]

🙋 Who is the CEO of Sunrise Retail?
🤖 I don't know based on the documents.

=== Without RAG (the LLM has never seen our documents) ===
🤖 I don't have specific information about the contract between XYZ Logistics and Sunrise Retail.
   Typically, late delivery penalties in logistics contracts range from ...
```
- Question 3 is **not** in the documents. A good RAG system says "I don't know" instead of inventing. This is the most important RAG rule.
- Without RAG, the LLM either admits it doesn't know or (worse) invents a "typical" penalty.

### Key words
- **Grounding** = tying the answer to real source text. **Analogy:** a journalist who must quote a source for every claim.
- **Citation** = showing *which* document and page the answer came from, so a human can check it.
- **Hallucination** = a confident answer that is made up. RAG + "say I don't know" + citations reduce it (they don't remove it 100%; we *measure* it in `11_evaluation_safety.md`).

### Where it's used in DocuMind
- The real **RAG agent** (`app/agents/specialists.py`) is this chain upgraded into an **agent**: it decides itself *what* to search, can search several times, and uses the Phase 5 retrieval upgrades.
  You'll build agents in `07_langgraph_basics.md` and the multi-agent team in `09_multi_agent.md`.
- 🎤 *Interview:* "My RAG chain is retriever → format with source labels → prompt with 'only use the context, else say I don't know' → LLM. That gives grounded answers with citations."

✅ **You've now built another JD project: "RAG-based document Q&A with citations".**

---

## ✍️ Try it yourself (5-minute exercises)

1. In `step2_chunking.py`, add `(100, 20)` to the list of sizes. How many chunks now? Read one. Does it still make sense on its own?
2. In `step3_embeddings.py`, add your own question: *"Who knows Python?"*. Does the resume come first, even though you never said "resume"?
3. In `step4_vector_stores.py`, remove `collection_metadata={"hnsw:space": "cosine"}`. Chroma now uses L2. Do the distances change? Does the **order** change?
4. In `step5_rag_chain.py`, change `"k": 3` to `"k": 1` and ask *"How many days of sick leave?"*. Still correct? Now try a question that needs two documents.
5. In `step5_rag_chain.py`, delete the line *"If the answer is not in the context, say ..."*. Ask about the CEO again. Does the LLM start guessing? 😬

---

## 🎤 Interview questions (with simple answers)

1. **What is RAG?** → Retrieval-Augmented Generation. Find the relevant document pieces first, then give them to the LLM with the question, so it answers from real data.
2. **Why RAG instead of fine-tuning?** → RAG is cheaper, updates instantly when documents change (just re-index), and can show sources. Fine-tuning teaches style/skills, not fresh facts.
3. **What is chunking and why do we need it?** → Cutting documents into small pieces. Small focused pieces search better and cost fewer tokens to send to the LLM.
4. **What is chunk overlap?** → Some characters repeated between neighbour chunks, so a sentence cut at the edge isn't lost.
5. **What is an embedding?** → A vector of numbers that represents the meaning of a text. Similar meanings get close vectors.
6. **Cosine similarity vs L2 distance?** → Cosine compares direction (1 = same meaning). L2 is straight-line distance (smaller = closer). With normalised vectors they rank results the same.
7. **ChromaDB vs FAISS?** → Chroma is a database: persists to disk, has metadata filters. FAISS is a very fast in-memory search library; you save and load it yourself.
8. **What is a retriever in LangChain?** → A Runnable that takes a question and returns relevant `Document`s. Any vector store can become one with `.as_retriever()`.
9. **How do you reduce hallucinations in RAG?** → Tell the model to answer only from context and say "I don't know" otherwise, include source labels for citations, improve retrieval quality (Phase 5), and evaluate (Phase 10).
10. **How do you handle scanned documents?** → OCR turns the image into text (RapidOCR locally; Textract/Azure Document Intelligence in the cloud). Then it goes through the same chunk → embed → store pipeline.
