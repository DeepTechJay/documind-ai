"""
STEP 3 — Reranking with a cross-encoder: a second, smarter opinion.

Run:   python -m learning.lessons.phase5_advanced_rag.step3_reranking
(First run downloads a free ~90 MB model, once.)

Simple idea — hiring in 2 rounds:
    Round 1 (fast): vector search quickly picks ~10 candidates from thousands.
        It compares the question and each chunk SEPARATELY (two embeddings).
    Round 2 (careful): a CROSS-ENCODER reads question + chunk TOGETHER, word by word,
        and gives a precise relevance score. Too slow for thousands, perfect for 10.

    bi-encoder  = embeddings, compared afterwards     -> fast, a bit rough
    cross-encoder = reads both at once                -> slow, very accurate
"""

from langchain_chroma import Chroma

from app.retrieval import get_reranker
from app.vectorstore import get_embeddings
from learning.lessons.common import sample_chunks

store = Chroma.from_documents(sample_chunks(), get_embeddings(), collection_name="rerank_lesson")
question = "How much credit do we get if uptime is below the guarantee?"

candidates = store.similarity_search(question, k=6)
print(f"🙋 {question}\n")
print("=== Round 1: vector search order ===")
for i, d in enumerate(candidates, 1):
    print(f"  {i}. {d.metadata['source']:28} {d.page_content[:60]!r}")

scores = get_reranker().predict([(question, d.page_content) for d in candidates])
reranked = sorted(zip(candidates, scores), key=lambda pair: pair[1], reverse=True)

print("\n=== Round 2: after the cross-encoder reranks ===")
for i, (d, score) in enumerate(reranked, 1):
    print(f"  {i}. score {score:6.2f}  {d.metadata['source']:28} {d.page_content[:50]!r}")

# 👉 What to notice:
#    - Vector search put policy_expense.pdf near the top (it shares money words like "credit"),
#      but it has nothing to do with uptime. The cross-encoder pushes it down.
#    - The scores mean something: higher = more relevant, very negative = irrelevant.
#      Apps can DROP chunks below a threshold, so the LLM never sees junk.
#    Better top results -> better context for the LLM -> better answers, fewer hallucinations.
