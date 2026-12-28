"""
vectorstore.py — store document pieces so we can search them by MEANING.

The RAG "preparing" half:
    pages -> chunks (small pieces) -> embeddings (numbers) -> ChromaDB (vector database)

Simple idea:
    - Chunking: a 10-page contract is too big to send to the LLM, and too broad to search.
      So we cut it into ~800-character pieces, overlapping a little so no sentence is cut in half.
    - Embedding: each piece becomes a list of 384 numbers that captures its MEANING.
      "termination notice" and "how do I end the contract" get similar numbers.
    - ChromaDB: saves pieces + numbers on disk (storage/chroma) and finds the closest ones fast.
"""

from functools import lru_cache

from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter

from app.config import STORAGE_DIR, settings

CHROMA_DIR = STORAGE_DIR / "chroma"
COLLECTION = "documind"

# Tries to split at paragraphs first, then lines, then sentences, then words.
splitter = RecursiveCharacterTextSplitter(chunk_size=800, chunk_overlap=100)


@lru_cache
def get_embeddings() -> HuggingFaceEmbeddings:
    """A free Hugging Face model that runs on your computer (downloaded once, ~90 MB)."""
    return HuggingFaceEmbeddings(
        model_name=settings.embedding_model,
        encode_kwargs={"normalize_embeddings": True},  # makes similarity scores comparable
    )


@lru_cache
def get_vectorstore() -> Chroma:
    return Chroma(
        collection_name=COLLECTION,
        embedding_function=get_embeddings(),
        persist_directory=str(CHROMA_DIR),
        collection_metadata={"hnsw:space": "cosine"},  # compare meanings with cosine similarity
    )


def chunk_pages(pages: list[Document], extra_metadata: dict) -> list[Document]:
    """Cut pages into chunks and stick labels (metadata) on every chunk."""
    chunks = splitter.split_documents(pages)
    for i, chunk in enumerate(chunks):
        chunk.metadata.update(extra_metadata, chunk=i)
    return chunks


def index_document(document_id: int, doc_type: str, pages: list[Document]) -> int:
    """Add a document to the vector database. Returns how many chunks were stored."""
    chunks = chunk_pages(pages, {"document_id": document_id, "doc_type": doc_type})
    ids = [f"doc{document_id}-chunk{c.metadata['chunk']}" for c in chunks]
    get_vectorstore().add_documents(chunks, ids=ids)
    return len(chunks)


def delete_document(document_id: int) -> None:
    get_vectorstore().delete(where={"document_id": document_id})


def all_chunks(where: dict | None = None) -> list[Document]:
    """Get every stored chunk (optionally filtered). Used for keyword (BM25) search."""
    data = get_vectorstore().get(where=where)
    return [Document(page_content=t, metadata=m) for t, m in zip(data["documents"], data["metadatas"])]
