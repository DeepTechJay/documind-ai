"""
STEP 1 — Metadata filtering: search only where it makes sense.

Run:   python -m learning.lessons.phase5_advanced_rag.step1_metadata_filtering

Simple idea:
    Every chunk carries labels (metadata): source file, page, doc_type...
    A filter says "only search chunks with doc_type = contract".
    Like searching only the "Legal" shelf of a library instead of the whole building.

    Benefits: more accurate results, faster search, and ACCESS CONTROL
    (e.g. HR sees resumes, Finance doesn't — filter by department).
"""

from langchain_chroma import Chroma

from app.vectorstore import get_embeddings
from learning.lessons.common import sample_chunks

store = Chroma.from_documents(sample_chunks(), get_embeddings(), collection_name="filter_lesson")
question = "How many days of notice are needed?"

print(f"🙋 {question}\n")
print("=== Without a filter (searches everything) ===")
for d in store.similarity_search(question, k=3):
    print(f"  {d.metadata['doc_type']:9} {d.metadata['source']}")

print("\n=== With filter doc_type = 'contract' ===")
for d in store.similarity_search(question, k=3, filter={"doc_type": "contract"}):
    print(f"  {d.metadata['doc_type']:9} {d.metadata['source']}")

print("\n=== Filter on a specific file ===")
for d in store.similarity_search(question, k=2, filter={"source": "contract_cloudnet_saas.pdf"}):
    print(f"  {d.metadata['source']}: ...{d.page_content[-120:]!r}")

# Filters can combine conditions (Chroma syntax):
both = {"$and": [{"doc_type": "policy"}, {"source": "policy_leave.pdf"}]}
print("\n=== Combined filter ===", [d.metadata["source"] for d in store.similarity_search("leave", k=2, filter=both)])

# 👉 Without the filter, "notice" also matches the LEAVE policy (apply 7 days before).
#    In DocuMind the RAG agent can set doc_type itself when calling search_documents.
