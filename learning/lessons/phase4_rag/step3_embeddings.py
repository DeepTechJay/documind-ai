"""
STEP 3 — Semantic search by hand: embeddings + cosine similarity.

Run:   python -m learning.lessons.phase4_rag.step3_embeddings

Simple idea:
    1. Turn every chunk into an embedding (384 numbers that capture its meaning).
    2. Turn the QUESTION into an embedding too.
    3. The chunks whose numbers are closest to the question's numbers = the most relevant.
    A vector database (next step) does exactly this, just faster and at scale.
"""

import numpy as np

from app.vectorstore import get_embeddings
from learning.lessons.common import sample_chunks

chunks = sample_chunks()
embeddings = get_embeddings()  # free Hugging Face model, runs locally

print(f"Embedding {len(chunks)} chunks...")
chunk_vectors = np.array(embeddings.embed_documents([c.page_content for c in chunks]))
print("Shape:", chunk_vectors.shape, "(chunks x numbers)\n")

for question in ["How can we cancel the logistics agreement?", "What is the daily food allowance when travelling?"]:
    q_vector = np.array(embeddings.embed_query(question))
    # Vectors are normalised (length 1), so cosine similarity = a simple dot product
    scores = chunk_vectors @ q_vector
    best = scores.argsort()[::-1][:3]
    print(f"🙋 {question}")
    for i in best:
        c = chunks[i]
        print(f"   {scores[i]:.2f}  {c.metadata['source']:28} {c.page_content[:70]!r}...")
    print()

# 👉 "cancel" found "terminate", and "food allowance" found "Meals during travel".
#    No shared keywords needed — that's the power of meaning-based (semantic) search.
