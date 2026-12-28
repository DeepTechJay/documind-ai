"""
STEP 4 — Vector databases: ChromaDB and FAISS.

Run:   python -m learning.lessons.phase4_rag.step4_vector_stores

Simple idea:
    A vector database stores chunks + their embeddings and finds the closest ones FAST,
    even with millions of chunks (using clever indexes like HNSW instead of comparing every one).

    ChromaDB -> a real database: saves to disk, supports metadata filters. (DocuMind uses it.)
    FAISS    -> a super-fast search LIBRARY by Meta, lives in memory, you save/load files yourself.
    Pinecone / Weaviate -> similar ideas, but run as cloud/server databases (for big production apps).

    LangChain gives them all the SAME interface: add_documents(), similarity_search(), as_retriever().
"""

from langchain_chroma import Chroma
from langchain_community.vectorstores import FAISS

from app.config import ROOT_DIR
from app.vectorstore import get_embeddings
from learning.lessons.common import sample_chunks

chunks = sample_chunks()
embeddings = get_embeddings()
question = "What uptime does the software provider guarantee?"

# --- ChromaDB (in memory here; the real app saves to storage/chroma) ---
chroma = Chroma.from_documents(chunks, embeddings, collection_name="lesson",
                               collection_metadata={"hnsw:space": "cosine"})
print("=== ChromaDB ===")
for doc, distance in chroma.similarity_search_with_score(question, k=3):
    # Chroma returns a DISTANCE (smaller = closer). With cosine: distance = 1 - similarity.
    print(f"  distance {distance:.2f} | {doc.metadata['source']:28} | {doc.page_content[:60]!r}")

# --- FAISS ---
# FAISS measures straight-line (L2) distance by default: different numbers, SAME ranking.
faiss = FAISS.from_documents(chunks, embeddings)
print("\n=== FAISS ===")
for doc, distance in faiss.similarity_search_with_score(question, k=3):
    print(f"  distance {distance:.2f} | {doc.metadata['source']:28} | {doc.page_content[:60]!r}")

# FAISS: save to disk and load back
path = ROOT_DIR / "outputs" / "faiss_index"
faiss.save_local(str(path))
loaded = FAISS.load_local(str(path), embeddings, allow_dangerous_deserialization=True)
print(f"\nFAISS saved to {path.name}/ and loaded back: {loaded.index.ntotal} vectors")

# --- A retriever = "give me relevant chunks for this question" (a standard LangChain piece) ---
retriever = chroma.as_retriever(search_kwargs={"k": 2})
print("\n=== Retriever ===")
for doc in retriever.invoke("annual leave carry forward"):
    print(f"  {doc.metadata['source']} -> {doc.page_content[:80]!r}")

# 👉 Both find the same answer (the CloudNet SLA). The interface is identical, so switching
#    vector databases in a LangChain app is usually a one-line change.
