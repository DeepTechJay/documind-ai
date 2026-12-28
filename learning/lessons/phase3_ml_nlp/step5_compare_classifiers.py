"""
STEP 5 — Classic ML vs Transformers vs LLM: which classifier is best?

Run:   python -m learning.lessons.phase3_ml_nlp.step5_compare_classifiers

We classify the SAME 24 unseen texts 3 ways:
    1. TF-IDF + Logistic Regression       (classic ML)
    2. Embeddings + Logistic Regression   (transformer features + classic ML)
    3. LLM zero-shot                      (no training at all, just ask)

And compare accuracy AND speed. A great interview story:
    "I chose a hybrid: the fast ML model first, the LLM only when it's unsure."
"""

import time

import pandas as pd
from langchain_core.messages import HumanMessage, SystemMessage
from pydantic import BaseModel
from sentence_transformers import SentenceTransformer
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline

from app.config import DATA_DIR, settings
from app.llm import resilient
from app.schemas import DocType

df = pd.read_csv(DATA_DIR / "training" / "documents.csv").drop_duplicates()
X_train, X_test, y_train, y_test = train_test_split(
    df["text"], df["label"], test_size=0.2, random_state=42, stratify=df["label"])
X_small, y_small = X_test[:24].tolist(), y_test[:24].tolist()  # small set (LLM calls cost quota)

results = []

# --- 1. TF-IDF + Logistic Regression ---
tfidf_model = Pipeline([("tfidf", TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True)),  # same as app/classifier.py
                        ("clf", LogisticRegression(max_iter=1000))])
tfidf_model.fit(X_train, y_train)
start = time.time()
preds = tfidf_model.predict(X_small)
results.append(("TF-IDF + LogReg", preds, time.time() - start))

# --- 2. Embeddings + Logistic Regression ---
encoder = SentenceTransformer(settings.embedding_model)
emb_clf = LogisticRegression(max_iter=1000).fit(encoder.encode(X_train.tolist()), y_train)
start = time.time()
preds = emb_clf.predict(encoder.encode(X_small))
results.append(("Embeddings + LogReg", preds, time.time() - start))


# --- 3. LLM zero-shot (no training) ---
class Label(BaseModel):
    doc_type: DocType


llm = resilient(lambda m: m.with_structured_output(Label))  # with backup models (free-tier limits)
prompts = [[SystemMessage("Classify the business document."), HumanMessage(t)] for t in X_small]
start = time.time()
preds = [r.doc_type for r in llm.batch(prompts, config={"max_concurrency": 4})]
results.append(("LLM zero-shot", preds, time.time() - start))

# --- Compare ---
print(f"\n{'Method':22} {'Accuracy':>9} {'Time for 24 texts':>18} {'Cost':>8}")
for name, preds, seconds in results:
    accuracy = sum(p == t for p, t in zip(preds, y_small)) / len(y_small)
    cost = "API" if "LLM" in name else "free"
    print(f"{name:22} {accuracy:9.0%} {seconds:17.3f}s {cost:>8}")

# 👉 Typical result: all three are accurate here, but the LLM is ~1000x slower and uses API quota.
#    TF-IDF needs labelled data; the LLM needs none (zero-shot) and handles weird cases better.
#    DocuMind's hybrid (app/classifier.py) gets the best of both.
