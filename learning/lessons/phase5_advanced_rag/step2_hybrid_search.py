"""
STEP 2 — Hybrid search: meaning search + keyword search together.

Run:   python -m learning.lessons.phase5_advanced_rag.step2_hybrid_search

Simple idea:
    Vector (meaning) search is great for "how do I end the deal?" -> finds "terminate".
    But it's WEAK for exact codes and names: "XYZ-INV-0142", "GSTIN 27ABCDE1234F1Z5".
    Keyword search (BM25, the classic search-engine formula) is the opposite.

    Hybrid = run BOTH, then merge the lists with Reciprocal Rank Fusion (RRF):
        each chunk gets points = 1 / (60 + its rank) from every list it appears in.
    A chunk ranked well in EITHER list rises to the top.
"""

from langchain_chroma import Chroma
from langchain_community.retrievers import BM25Retriever

from app.retrieval import reciprocal_rank_fusion
from app.vectorstore import get_embeddings
from learning.lessons.common import sample_chunks

chunks = sample_chunks()
vector_store = Chroma.from_documents(chunks, get_embeddings(), collection_name="hybrid_lesson")
bm25 = BM25Retriever.from_documents(chunks, k=3)


def show(title: str, docs) -> None:
    print(f"  {title:8}: " + " | ".join(d.metadata["source"].replace(".pdf", "") for d in docs[:3]))


for question in [
    "27XYZLO9876K1Z2",                      # an exact GST number -> keywords win
    "how do we get out of the deal early?",  # no matching keywords -> meaning wins
]:
    print(f"\n🙋 {question}")
    by_meaning = vector_store.similarity_search(question, k=3)
    by_keyword = bm25.invoke(question)
    show("meaning", by_meaning)
    show("keyword", by_keyword)
    show("HYBRID", reciprocal_rank_fusion([by_meaning, by_keyword]))

# 👉 The right answer for the GST number is invoice_xyz_logistics: keyword search nails it every
#    time; meaning search finds it here too, but it is not reliable for exact codes in general.
#    For the "get out of the deal" question, meaning search finds the contracts.
#    Hybrid is reliable for BOTH. DocuMind's app/retrieval.py does exactly this.
