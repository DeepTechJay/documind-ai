# Phase 5 — Advanced RAG: finding the RIGHT pieces 🎯

> **Goal:** make retrieval smarter, because **bad search = bad answers**,
> and build DocuMind's real search brick: `app/retrieval.py`.

**How to study this phase:** for each step, read its section below → run the script → look at the output → read the script's code (it's short and fully commented).

```
learning/lessons/phase5_advanced_rag/
├── step1_metadata_filtering.py  → search only the right "shelf"
├── step2_hybrid_search.py       → meaning search + keyword search (BM25), merged with RRF
├── step3_reranking.py           → a smarter second opinion (cross-encoder)
└── step4_query_rewriting.py     → ask the same question 3 ways (multi-query)
app/retrieval.py                 → DocuMind's real search: filter + hybrid + rerank
```

Run any step from the project folder (venv on):
```powershell
python -m learning.lessons.phase5_advanced_rag.step1_metadata_filtering
```
💡 Steps 1–3 run **offline** (local models). Step 3 downloads a free ~90 MB reranker model on its first run.
Only step 4 calls an LLM (Groq).

---

## 🧠 Why "advanced" RAG?

In `05_rag.md`, the LLM answered from the **top 3 chunks** of a vector search. But:
- If the right chunk is **not** in the top 3, the LLM can't see it → "I don't know" or a wrong answer.
- If junk chunks **are** in the top 3, the LLM may get confused.

**Analogy:** a chef is only as good as the ingredients the helper brings. Phase 5 trains the **helper** (the retriever), not the chef (the LLM).

The 4 upgrades:
| Upgrade | Fixes | Everyday picture |
|---|---|---|
| Metadata filter | searching in the wrong place | only look on the "Contracts" shelf |
| Hybrid search | meaning search misses exact codes | ask two librarians, one for meaning, one for exact words |
| Reranking | rough first ranking | a second, careful interview round |
| Query rewriting | vague user questions | rephrase the question before searching |

- 🎤 *Interview:* "Most RAG failures are **retrieval** failures. So I improved retrieval with metadata filters, hybrid search, reranking and query rewriting."

---

## Step 1 — Metadata filtering 🏷️

- **What it is:** only search chunks whose labels match, e.g. `doc_type = "contract"`.
- **Analogy:** in a library, go straight to the **Legal** shelf instead of searching the whole building.
- Remember: every chunk carries **metadata** (labels): `source`, `page`, `doc_type`, `chunk`...

```python
store.similarity_search(question, k=3)                                  # everything
store.similarity_search(question, k=3, filter={"doc_type": "contract"}) # only contracts
store.similarity_search(question, k=2, filter={"source": "contract_cloudnet_saas.pdf"})
both = {"$and": [{"doc_type": "policy"}, {"source": "policy_leave.pdf"}]}  # combine rules
```
### What you'll see
```
🙋 How many days of notice are needed?

=== Without a filter (searches everything) ===
  policy    policy_leave.pdf              ← wrong! ("apply 7 days before")
  contract  contract_xyz_logistics.pdf
  policy    policy_expense.pdf

=== With filter doc_type = 'contract' ===
  contract  contract_xyz_logistics.pdf
  contract  contract_xyz_logistics.pdf
  contract  contract_cloudnet_saas.pdf

=== Filter on a specific file ===
  contract_cloudnet_saas.pdf: ...'30 days written notice before the renewal date.\n \n7. GOVERNING LAW ...'
  contract_cloudnet_saas.pdf: ..." 99.5% monthly uptime. For each 0.5% below this, the Customer\ngets a 5% credit ..."

=== Combined filter === ['policy_leave.pdf']
```
- Without a filter, the word "notice" pulled in the **leave policy** first. With the filter, only contracts.

### Why filters matter
1. **Accuracy** — fewer wrong-but-similar chunks.
2. **Speed** — fewer chunks to compare.
3. **Access control** — e.g. filter by department, so Finance users never see HR resumes. 🔐
- **Where in DocuMind:** `retrieve(question, doc_type="contract")`. The RAG agent can set `doc_type` itself when it calls its search tool (`09_multi_agent.md`).
- 🎤 *Interview:* "I store metadata like doc_type and source on every chunk, and filter at query time. It improves precision and can enforce access control."

---

## Step 2 — Hybrid search (BM25 + vectors) 🤝

### The problem
- **Vector (meaning) search** is great for *"how do we get out of the deal?"* → finds "terminate".
- But it's **weak with exact codes and names**: `27XYZLO9876K1Z2` (a GST number), `XYZ-INV-0142`. To an embedding model, a code is just a strange string with no "meaning".

### BM25
- **What it is:** the classic **keyword** search formula used by search engines for decades.
- **How (simple):** a chunk scores high if it contains the question's words, especially **rare** words, and more so in short chunks.
  Common words like "the" count for almost nothing. A rare code like `27XYZLO9876K1Z2` counts a lot.
- **Analogy:** **Ctrl+F**, but smart: it also ranks the results.

| | Vector search | BM25 keyword search |
|---|---|---|
| Good at | meaning, synonyms ("cancel" ≈ "terminate") | exact words, codes, names, numbers |
| Bad at | exact codes | different words for the same idea |

### Hybrid = run both, then merge
How to merge two ranked lists? **RRF — Reciprocal Rank Fusion:**
```
points for a chunk = sum over each list of   1 / (60 + its rank in that list)
```
- **Analogy:** two judges each rank the singers. A singer who is #1 for one judge and #3 for the other beats a singer who is #2 for only one judge.
- **Why ranks, not scores?** BM25 scores (like 7.3) and cosine scores (like 0.45) are on different scales. You can't add them. Ranks are always comparable.
- The `60` is a standard constant. It stops the #1 spot from winning by too much.

Tiny example:
```
chunk A: #1 in vector, #3 in BM25 → 1/61 + 1/63 = 0.0323   ← winner
chunk B: #2 in vector only        → 1/62         = 0.0161
```

```python
by_meaning = vector_store.similarity_search(question, k=3)
by_keyword = bm25.invoke(question)                         # BM25Retriever, k=3
reciprocal_rank_fusion([by_meaning, by_keyword])            # from app/retrieval.py
```
### What you'll see
```
🙋 27XYZLO9876K1Z2
  meaning : invoice_xyz_logistics | invoice_cloudnet | scanned_invoice_greenleaf.png
  keyword : invoice_xyz_logistics | resume_priya_sharma | scanned_invoice_greenleaf.png
  HYBRID  : invoice_xyz_logistics | scanned_invoice_greenleaf.png | invoice_cloudnet

🙋 how do we get out of the deal early?
  meaning : contract_xyz_logistics | contract_xyz_logistics | policy_expense
  keyword : policy_expense | policy_leave | contract_xyz_logistics
  HYBRID  : contract_xyz_logistics | policy_expense | contract_xyz_logistics
```
- GST number: the right document is `invoice_xyz_logistics`. BM25 is **sure** (exact match). With only 11 small chunks, meaning search got lucky too; with thousands of invoices it often won't.
- "Get out of the deal": BM25 is **lost** (no word "terminate" in the question, so it matched common words). Meaning search finds the contract. Hybrid keeps the contract at #1.
- Hybrid isn't perfect for every query, but it's **reliable for both kinds** of question.
- 🎤 *Interview:* "Vector search misses exact identifiers and BM25 misses synonyms, so I use hybrid search and merge the lists with Reciprocal Rank Fusion, which works on ranks so the different score scales don't matter."

---

## Step 3 — Reranking with a cross-encoder 🔍

### Two kinds of models
- **Bi-encoder** (what we used so far): turns the question and each chunk into vectors **separately**, then compares the numbers.
  Fast: chunk vectors are computed once and stored. But a bit rough.
- **Cross-encoder:** reads the question and a chunk **together**, word by word, and outputs one relevance score.
  Much more accurate. But slow: it must run once **per (question, chunk) pair**, every time. Impossible for millions of chunks, perfect for 10.

**Analogy: hiring in 2 rounds.**
- Round 1 (bi-encoder) = scanning CVs for 2 seconds each → shortlist of 10.
- Round 2 (cross-encoder) = a real interview with each of the 10 → pick the best 4.

We use the free model **`cross-encoder/ms-marco-MiniLM-L-6-v2`** (trained on Bing search questions and answers), via `sentence_transformers.CrossEncoder`.

```python
candidates = store.similarity_search(question, k=6)                      # round 1
scores = get_reranker().predict([(question, d.page_content) for d in candidates])  # round 2
reranked = sorted(zip(candidates, scores), key=lambda pair: pair[1], reverse=True)
```
### What you'll see
```
🙋 How much credit do we get if uptime is below the guarantee?

=== Round 1: vector search order ===
  1. contract_cloudnet_saas.pdf   'SOFTWARE SUBSCRIPTION AGREEMENT ...'
  2. policy_expense.pdf           'SUNRISE RETAIL PVT. LTD. - EXPENSE REIMBURSEMENT POLICY ...'   ← junk at #2
  3. contract_cloudnet_saas.pdf   "gets a 5% credit on that month's fee. ..."
  4. contract_xyz_logistics.pdf   'SERVICE AGREEMENT ...'
  5. contract_xyz_logistics.pdf   'If a delivery is late by more than 48 hours, ...'
  6. invoice_xyz_logistics.pdf    'TAX INVOICE ...'

=== Round 2: after the cross-encoder reranks ===
  1. score  -2.31  contract_cloudnet_saas.pdf   'SOFTWARE SUBSCRIPTION AGREEMENT ...'
  2. score  -7.10  contract_cloudnet_saas.pdf   "gets a 5% credit on that month's fee. ..."
  3. score -10.48  contract_xyz_logistics.pdf   'If a delivery is late by more than 48 hours, ...'
  4. score -10.53  policy_expense.pdf           'SUNRISE RETAIL PVT. LTD. - EXPENSE REIMBURSEMENT POLICY ...'
  5. score -11.23  contract_xyz_logistics.pdf   'SERVICE AGREEMENT ...'
  6. score -11.28  invoice_xyz_logistics.pdf    'TAX INVOICE ...'
```
- Vector search put the **expense policy at #2** (money words like "credit"/reimbursement are "close in meaning"). It has nothing to do with uptime.
- The cross-encoder moved **both CloudNet SLA chunks to #1 and #2**, and pushed the expense policy down to #4.
- Scores are not percentages: **higher = more relevant**, very negative = irrelevant. Apps can **drop** chunks below a threshold so the LLM never sees junk.
- 🎤 *Interview:* "I retrieve a wide candidate list with a fast bi-encoder, then rerank with a cross-encoder that reads question and chunk together. Better top-k means better context and fewer hallucinations."

---

## Step 4 — Query rewriting (multi-query) ✏️

- **What it is:** the LLM rewrites a short, vague question into several clearer search queries. We search with **all** of them and merge with RRF.
- **Analogy:** asking a shop assistant for "that fizzy thing". A good assistant thinks: soda? sparkling water? cola? and checks all three aisles.

```python
class Queries(BaseModel):
    queries: list[str] = Field(description="3 different search queries for the same question")

rewriter = get_llm().with_structured_output(Queries)      # structured output, Phase 2
rewritten = rewriter.invoke(f"Rewrite this question ... into 3 clear, different search queries ...: {question}").queries
all_results = [store.similarity_search(q, k=3) for q in [question, *rewritten]]
merged = reciprocal_rank_fusion(all_results)
```
- **Structured output** (from `03_langchain_core.md`) guarantees we get back a real Python list of 3 strings, not an essay.

### What you'll see (sketch; the LLM's wording will differ)
```
🙋 Original: money back rules?
   ✏️  employee expense reimbursement policy
   ✏️  how to claim refund for business travel expenses
   ✏️  rules for submitting expense claims and approval limits

=== Original query only ===
   ['policy_expense.pdf', 'policy_leave.pdf', 'contract_cloudnet_saas.pdf']

=== All 4 queries, merged with RRF ===
   ['policy_expense.pdf', 'policy_leave.pdf', 'invoice_cloudnet.pdf']
```
- The rewrites use the words the document actually uses ("expense reimbursement"), so `policy_expense.pdf` gets votes from every query and ranks #1 with confidence.
- **Cost:** one extra LLM call per question (slower, uses free quota).

### Related tricks (good to know for interviews)
- **HyDE** — the LLM writes a *fake answer* first, and we search with that. Answers look more like documents than questions do.
- **Step-back** — turn a very specific question into a more general one first.
- **Follow-up rewriting** — "and the second one?" → "What is the due date of invoice GL-5521?" (uses chat history).
- **Where in DocuMind:** the RAG **agent** does a smarter version automatically: if results look poor, it rephrases and searches again (`07_langgraph_basics.md`, `09_multi_agent.md`).
- 🎤 *Interview:* "Users ask vague questions. Multi-query rewriting generates several phrasings, retrieves for each and fuses the results, which improves recall at the cost of one extra LLM call."

---

## 🧱 `app/retrieval.py` — DocuMind's real search brick

Everything above, in one function:
```python
from app.retrieval import retrieve, format_chunks
chunks = retrieve("What is the notice period?", doc_type="contract")   # k=4, rerank=True by default
context = format_chunks(chunks)
```
What `retrieve(question, doc_type=None, k=4, rerank=True)` does:
```
question
   ├──► vector search in ChromaDB (storage/chroma)  → top 10   ┐  both use the same
   └──► BM25 over all stored chunks                 → top 10   ┘  doc_type filter (if given)
             ▼
   Reciprocal Rank Fusion → keep the best 12 candidates
             ▼
   cross-encoder reranks the 12 → return the top k (4)
```
- `rerank=False` → skip the reranker and return the top k after RRF (faster).
- BM25 needs the raw chunk texts, so it uses `all_chunks(where)` from `app/vectorstore.py`.
- RRF identifies chunks by `document_id` + `chunk` number (`chunk_key`), so the same chunk found by both searches is counted **once**, with points from both.
- `@lru_cache` on `get_reranker()` = load the model once, reuse it.

`format_chunks(docs)` puts a **source label** above every chunk:
```
[source: policy_leave.pdf, page 1]
SUNRISE RETAIL PVT. LTD. - EMPLOYEE LEAVE POLICY
Effective from: 01 January 2026 | Applies to: all full-time employees
1. ANNUAL LEAVE
Employees get 24 days of paid annual leave per calendar year. ...
```
The LLM copies these labels into its answer → **citations**.

- Needs documents loaded first: `python -m scripts.load_samples`.
- Used by: the RAG agent (`app/agents/specialists.py`) and `learning/lessons/common.py → answer_with_rag()` (used for evaluation in `11_evaluation_safety.md`).
- 🎤 *Interview:* "My retriever does hybrid search, vector plus BM25, top 10 each, fuses them with RRF, reranks the top 12 with a cross-encoder and sends the best 4 to the LLM with source labels for citations. It also supports metadata filters by document type."

---

## ✍️ Try it yourself (5-minute exercises)

1. In `step1_metadata_filtering.py`, change the question to *"What is the maximum hotel cost?"* and the filter to `{"doc_type": "policy"}`. Does the expense policy come first?
2. In `step2_hybrid_search.py`, add the question `"XYZ-INV-0142"` (an invoice number). Which list finds it: meaning, keyword, or both?
3. In `step3_reranking.py`, change `k=6` to `k=11` (all chunks). Does the reranker still put the CloudNet SLA on top?
4. In a Python shell, run `retrieve("Who needs Finance Head approval?", rerank=False)` and then with `rerank=True`. Compare the order.
5. In `step4_query_rewriting.py`, try the vague question *"time off for new parents?"*. Do the rewrites find the leave policy (maternity 26 weeks)?

---

## 🎤 Interview questions (with simple answers)

1. **Why do RAG systems give wrong answers?** → Most often the retriever didn't find the right chunk, or sent junk. Better retrieval fixes most problems.
2. **What is metadata filtering?** → Restricting the search to chunks with certain labels (like doc_type = contract). It improves accuracy and can enforce access control.
3. **What is BM25?** → A classic keyword-ranking formula. It scores chunks by matching words, giving more weight to rare words. Great for codes and names.
4. **What is hybrid search?** → Running keyword (BM25) and vector search together and merging the results, so you get exact-match and meaning-match strengths.
5. **What is Reciprocal Rank Fusion?** → A way to merge ranked lists: each item gets 1/(60 + rank) from every list. It uses ranks, so different score scales don't matter.
6. **Bi-encoder vs cross-encoder?** → Bi-encoder embeds question and chunk separately (fast, can pre-compute, rougher). Cross-encoder reads them together (slow, very accurate). Use bi-encoder to shortlist, cross-encoder to rerank.
7. **Why not use a cross-encoder for the whole search?** → It must run once per (question, chunk) pair at query time. With millions of chunks that's far too slow.
8. **What is multi-query retrieval?** → An LLM rewrites the question into several versions, we search with each and merge. It finds chunks a single phrasing would miss.
9. **What is HyDE?** → Hypothetical Document Embeddings: the LLM writes a fake answer, and we search with its embedding, because answers look more like documents than questions do.
10. **What trade-offs do these upgrades have?** → Reranking adds latency (a model call per candidate). Query rewriting adds an LLM call (cost + time). Hybrid search needs a keyword index too. Measure with evaluation (Phase 10) before adding complexity.
