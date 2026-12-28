"""
STEP 3 — Train a document classifier (supervised learning) with Scikit-learn.

Run:   python -m learning.lessons.phase3_ml_nlp.step3_tfidf_classifier

Simple idea:
    Supervised learning = learning from examples WITH answers (labels).
    We show the model 400 labelled texts, then test it on 100 texts it has NEVER seen
    (like a real exam). This is exactly the model DocuMind uses (app/classifier.py).
"""

import time

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402
from sklearn.ensemble import RandomForestClassifier  # noqa: E402
from sklearn.feature_extraction.text import TfidfVectorizer  # noqa: E402
from sklearn.linear_model import LogisticRegression  # noqa: E402
from sklearn.metrics import ConfusionMatrixDisplay, classification_report  # noqa: E402
from sklearn.model_selection import cross_val_score, train_test_split  # noqa: E402
from sklearn.naive_bayes import MultinomialNB  # noqa: E402
from sklearn.pipeline import Pipeline  # noqa: E402
from sklearn.svm import LinearSVC  # noqa: E402

from app.config import DATA_DIR  # noqa: E402
from learning.lessons.common import OUTPUT_DIR  # noqa: E402

df = pd.read_csv(DATA_DIR / "training" / "documents.csv").drop_duplicates()  # avoid data leakage (step 1)

# --- 1. Split: 80% to learn from, 20% for the final exam ---
# stratify = keep the same class mix in both parts. random_state = same split every run.
X_train, X_test, y_train, y_test = train_test_split(
    df["text"], df["label"], test_size=0.2, random_state=42, stratify=df["label"]
)
print(f"Train: {len(X_train)} texts | Test: {len(X_test)} texts (after removing duplicates)\n")

# --- 2. Compare 4 classic algorithms (same TF-IDF features, different "brains") ---
models = {
    "Naive Bayes": MultinomialNB(),
    "Logistic Regression": LogisticRegression(max_iter=1000),
    "Linear SVM": LinearSVC(),
    "Random Forest": RandomForestClassifier(n_estimators=200, random_state=42),
}
print(f"{'Model':22} {'Test acc':>9} {'5-fold CV':>10} {'Train time':>11}")
for name, clf in models.items():
    pipe = Pipeline([("tfidf", TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True)), ("clf", clf)])
    start = time.time()
    pipe.fit(X_train, y_train)
    seconds = time.time() - start
    test_acc = pipe.score(X_test, y_test)
    # Cross-validation: split the TRAINING data 5 ways, train 5 times, average. More reliable than 1 split.
    cv = cross_val_score(pipe, X_train, y_train, cv=5).mean()
    print(f"{name:22} {test_acc:9.1%} {cv:10.1%} {seconds:10.2f}s")

# --- 3. Look closer at the model DocuMind uses ---
best = Pipeline([("tfidf", TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True)),
                 ("clf", LogisticRegression(max_iter=1000))]).fit(X_train, y_train)
predictions = best.predict(X_test)

print("\n=== Classification report (Logistic Regression) ===")
print(classification_report(y_test, predictions))
#   precision = when it says "invoice", how often is it right?
#   recall    = of all real invoices, how many did it find?
#   f1        = the balance of both (one number to compare models)

ConfusionMatrixDisplay.from_predictions(y_test, predictions, cmap="Blues")
plt.title("Confusion matrix: rows = truth, columns = prediction")
plt.tight_layout()
plt.savefig(OUTPUT_DIR / "confusion_matrix.png", dpi=110)
print("📊 Saved learning/outputs/confusion_matrix.png  (the diagonal = correct answers)")

# --- 4. Which words does the model think matter most? (explainability) ---
words = best.named_steps["tfidf"].get_feature_names_out()
coefs = best.named_steps["clf"].coef_
print("\n=== Top 6 clue-words per class ===")
for i, label in enumerate(best.classes_):
    top = coefs[i].argsort()[-6:][::-1]
    print(f"  {label:9}: {', '.join(words[j] for j in top)}")

# --- 5. Use it ---
new = "Kindly remit INR 18,500 for the printer cartridges supplied. GST included."
proba = best.predict_proba([new])[0]
print(f"\nNew text: {new}\n -> {best.predict([new])[0]}  (confidence {proba.max():.0%})")

# 👉 Note: our data is generated from templates, so scores are very high.
#    Real-world data is messier — that's why DocuMind falls back to the LLM when confidence < 60%.
