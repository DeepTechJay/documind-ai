"""
STEP 2 — Chunking: cutting documents into small pieces.

Run:   python -m learning.lessons.phase4_rag.step2_chunking

Simple idea:
    Why cut documents?
      1. Search works better on small, focused pieces (one topic each).
      2. We send only the relevant pieces to the LLM, not whole documents (cheaper, more accurate).

    chunk_size    = max characters per piece
    chunk_overlap = characters repeated between neighbours, so no sentence is cut in half

    RecursiveCharacterTextSplitter tries to cut at the most natural place first:
        paragraphs ("\\n\\n") -> lines ("\\n") -> sentences/words (" ") -> characters
"""

from langchain_text_splitters import RecursiveCharacterTextSplitter

from app.config import DATA_DIR
from app.documents import load_document

pages = load_document(DATA_DIR / "samples" / "contract_xyz_logistics.pdf")
total = sum(len(p.page_content) for p in pages)
print(f"Document length: {total} characters\n")

for size, overlap in [(200, 0), (200, 50), (800, 100)]:
    splitter = RecursiveCharacterTextSplitter(chunk_size=size, chunk_overlap=overlap)
    chunks = splitter.split_documents(pages)
    print(f"=== chunk_size={size}, overlap={overlap} -> {len(chunks)} chunks ===")
    for c in chunks[:2]:
        print(f"  [{len(c.page_content)} chars] {c.page_content[:110]!r}...")
    print()

# Look at overlap: the END of chunk 1 appears again at the START of chunk 2
splitter = RecursiveCharacterTextSplitter(chunk_size=200, chunk_overlap=50)
c1, c2 = splitter.split_documents(pages)[:2]
print("=== Overlap in action ===")
print("end of chunk 1   :", repr(c1.page_content[-60:]))
print("start of chunk 2 :", repr(c2.page_content[:60]))

# 👉 Choosing chunk size is a trade-off:
#    too small -> pieces lose context ("60 days" ... of WHAT?)
#    too big   -> pieces mix topics, search gets fuzzy, more tokens sent to the LLM
#    DocuMind uses 800 / 100. Metadata (source, page) is copied to every chunk automatically.
