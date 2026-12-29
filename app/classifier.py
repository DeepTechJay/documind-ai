"""
classifier.py — "What type of document is this?"  (invoice / contract / resume / policy)

Simple idea — a 2-level system (used a lot in real companies):

    1. FAST & FREE: a small machine-learning model (TF-IDF + Logistic Regression)
       trained on 500 labelled examples (600 rows minus 100 duplicates). Takes ~1 millisecond.
    2. SMART BACKUP: if the ML model is NOT confident (< 60%), we ask the LLM instead.

Why not always use the LLM?
    The ML model is ~1000x faster, free, works offline and gives the same answer every time.
    The LLM is only called for the hard cases. Best of both worlds.
"""

from functools import lru_cache

import joblib
import pandas as pd
from langchain_core.messages import HumanMessage, SystemMessage
from pydantic import BaseModel, Field
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline

from app.config import DATA_DIR, STORAGE_DIR
from app.llm import resilient
from app.schemas import DocType

TRAINING_FILE = DATA_DIR / "training" / "documents.csv"
MODEL_FILE = STORAGE_DIR / "doc_classifier.joblib"
CONFIDENCE_THRESHOLD = 0.60


def train_classifier() -> Pipeline:
    """Train the ML model on the CSV and save it to storage/."""
    data = pd.read_csv(TRAINING_FILE).drop_duplicates()  # duplicates would make test scores look too good
    model = Pipeline([
        # Step 1: text -> numbers. TF-IDF gives each word a score:
        #         high if it's common in THIS text but rare in others (e.g. "invoice", "GST").
        ("tfidf", TfidfVectorizer(lowercase=True, ngram_range=(1, 2), sublinear_tf=True)),
        # Step 2: numbers -> label. Logistic Regression learns which words point to which type.
        ("clf", LogisticRegression(max_iter=1000)),
    ])
    model.fit(data["text"], data["label"])
    joblib.dump(model, MODEL_FILE)
    return model


@lru_cache
def get_classifier() -> Pipeline:
    """Load the saved model, or train it the first time (takes ~1 second)."""
    if MODEL_FILE.exists():
        try:
            return joblib.load(MODEL_FILE)
        except Exception:  # file damaged or saved by a different scikit-learn version -> train again
            pass
    return train_classifier()


class LLMClassification(BaseModel):
    doc_type: DocType = Field(description="The type of the document")


def classify_with_llm(text: str) -> str:
    llm = resilient(lambda m: m.with_structured_output(LLMClassification))
    result = llm.invoke([
        SystemMessage("You classify business documents. Choose exactly one type."),
        HumanMessage(f"<document>\n{text[:3000]}\n</document>"),
    ])
    return result.doc_type


def classify_document(text: str) -> dict:
    """
    Returns e.g. {"doc_type": "invoice", "confidence": 0.93, "classified_by": "ml-model"}
    """
    model = get_classifier()
    probabilities = model.predict_proba([text])[0]  # one chance per class, they add up to 1
    best = probabilities.argmax()
    label, confidence = model.classes_[best], float(probabilities[best])

    if confidence >= CONFIDENCE_THRESHOLD:
        return {"doc_type": label, "confidence": round(confidence, 2), "classified_by": "ml-model"}

    # Not sure -> ask the LLM. If every LLM is unavailable, fall back to the ML model's best guess
    # (a slightly less sure answer is better than a failed upload).
    try:
        return {"doc_type": classify_with_llm(text), "confidence": round(confidence, 2), "classified_by": "llm"}
    except Exception:
        return {"doc_type": label, "confidence": round(confidence, 2), "classified_by": "ml-model (low confidence)"}
