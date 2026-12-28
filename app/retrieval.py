"""
retrieval.py — find the BEST pieces of documents for a question.

The RAG "searching" half, with 3 upgrades over basic search:

    question
       │
       ├──► 1a. Vector search  (by MEANING)   -> top 10   "end the deal" finds "termination"
       ├──► 1b. BM25 search    (by KEYWORDS)  -> top 10   "XYZ-INV-0142" finds the exact code
       │
       ▼
    2. Merge both lists  (Reciprocal Rank Fusion: things ranked high in EITHER list win)
       │
       ▼
    3. Rerank with a cross-encoder (a small model that reads question + chunk TOGETHER
       and scores how well the chunk answers it — slower but much more accurate)
       │
       ▼
    top 4 chunks  -> sent to the LLM

Plus: metadata filtering — e.g. search ONLY inside contracts.
"""

from functools import lru_cache

from langchain_community.retrievers import BM25Retriever
from langchain_core.documents import Document
from sentence_transformers import CrossEncoder

from app.config import settings
from app.vectorstore import all_chunks, get_vectorstore


@lru_cache
def get_reranker() -> CrossEncoder:
    """A free Hugging Face cross-encoder model (downloaded once, ~90 MB)."""
    return CrossEncoder(settings.reranker_model)


def chunk_key(doc: Document) -> str:
    return f"{doc.metadata.get('document_id')}-{doc.metadata.get('chunk')}"


def reciprocal_rank_fusion(result_lists: list[list[Document]], k: int = 60) -> list[Document]:
    """
    Merge several ranked lists into one.
    Each chunk gets points = 1 / (k + its position) from every list it appears in.
    So a chunk that is #1 in one list and #3 in another beats a chunk that is #2 in only one list.
    """
    scores: dict[str, float] = {}
    docs: dict[str, Document] = {}
    for results in result_lists:
        for position, doc in enumerate(results):
            key = chunk_key(doc)
            scores[key] = scores.get(key, 0) + 1 / (k + position + 1)
            docs[key] = doc
    best_first = sorted(scores, key=scores.get, reverse=True)
    return [docs[key] for key in best_first]


def retrieve(question: str, doc_type: str | None = None, k: int = 4, rerank: bool = True) -> list[Document]:
    """Hybrid search + rerank. Returns the k best chunks."""
    where = {"doc_type": doc_type} if doc_type else None  # metadata filter

    # 1a. Meaning search
    vector_results = get_vectorstore().similarity_search(question, k=10, filter=where)

    # 1b. Keyword search (BM25 = a classic search-engine scoring formula)
    chunks = all_chunks(where)
    keyword_results = BM25Retriever.from_documents(chunks, k=10).invoke(question) if chunks else []

    # 2. Merge
    candidates = reciprocal_rank_fusion([vector_results, keyword_results])[:12]
    if not rerank or not candidates:
        return candidates[:k]

    # 3. Rerank: score every (question, chunk) pair, keep the best k.
    #    If the reranker can't run (e.g. model download failed), the fused order is still good.
    try:
        scores = get_reranker().predict([(question, d.page_content) for d in candidates])
    except Exception:
        return candidates[:k]
    ranked = sorted(zip(candidates, scores), key=lambda pair: pair[1], reverse=True)
    return [doc for doc, _ in ranked[:k]]


def format_chunks(docs: list[Document]) -> str:
    """Turn chunks into text for the LLM, each with its source label for citations."""
    return "\n\n".join(
        f"[source: {d.metadata.get('source')}, page {d.metadata.get('page')}]\n{d.page_content}" for d in docs
    )
