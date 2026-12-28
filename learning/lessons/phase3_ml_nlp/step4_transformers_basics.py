"""
STEP 4 — Transformers & embeddings with Hugging Face.

Run:   python -m learning.lessons.phase3_ml_nlp.step4_transformers_basics
(First run downloads a free ~90 MB model, once.)

Simple idea:
    TF-IDF counts words. It doesn't know "terminate" and "end" mean the same thing.
    A TRANSFORMER model has read billions of sentences and learned MEANING.
    It turns any text into an EMBEDDING: a list of numbers where similar meanings
    are close together.

    Two kinds of transformers (good interview point):
      - Encoders (BERT, MiniLM): READ text -> understanding, embeddings, classification
      - Decoders (GPT, Llama):   WRITE text -> chatbots, generation
"""

import numpy as np
from sentence_transformers import SentenceTransformer
from transformers import AutoTokenizer

from app.config import settings

MODEL = settings.embedding_model  # sentence-transformers/all-MiniLM-L6-v2

# --- 1. Tokenizer: text -> tokens -> ids ---
tokenizer = AutoTokenizer.from_pretrained(MODEL)
sentence = "The contract terminates after 60 days' notice."
tokens = tokenizer.tokenize(sentence)
ids = tokenizer.encode(sentence)
print("=== 1. Tokenizer ===")
print("tokens:", tokens)   # rare words get split into pieces marked '##' (common words stay whole)
print("ids   :", ids)      # each token has a number in the model's vocabulary
print(f"{len(sentence.split())} words -> {len(tokens)} tokens")

# --- 2. Embeddings: text -> 384 numbers ---
model = SentenceTransformer(MODEL)
sentences = [
    "How do I end the contract?",                          # 0  (question)
    "Either party may terminate with 60 days notice.",     # 1  same MEANING, different words
    "The agreement can be cancelled with written notice.", # 2  same meaning again
    "Invoice total due: INR 53,100",                       # 3  different topic
    "Employees get 24 days of annual leave.",              # 4  different topic
]
vectors = model.encode(sentences, normalize_embeddings=True)
print("\n=== 2. Embeddings ===")
print("shape:", vectors.shape, "-> 5 sentences x 384 numbers each")
print("first 6 numbers of sentence 0:", vectors[0][:6].round(3))


# --- 3. Cosine similarity: how close are two meanings? (1 = same, 0 = unrelated) ---
def cosine(a: np.ndarray, b: np.ndarray) -> float:
    return float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b)))


print("\n=== 3. Similarity to: 'How do I end the contract?' ===")
for i in range(1, len(sentences)):
    print(f"  {cosine(vectors[0], vectors[i]):.2f}  {sentences[i]}")

# 👉 The two "ending a contract" sentences score higher than the unrelated ones, even though they
#    share almost NO words with the question.
#    That's "semantic search" — the foundation of RAG (Phase 4).
