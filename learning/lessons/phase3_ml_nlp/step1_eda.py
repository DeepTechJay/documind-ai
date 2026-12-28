"""
STEP 1 — EDA (Exploratory Data Analysis) with Pandas + Matplotlib.

Run:   python -m learning.lessons.phase3_ml_nlp.step1_eda

Simple idea:
    Before training ANY model, look at your data. Like a doctor checking a patient before
    prescribing medicine. Questions we ask:
      - How much data? Any missing values? Any duplicates?
      - Is each class (invoice/contract/...) equally common? (balanced?)
      - How long are the texts?
"""

import matplotlib

matplotlib.use("Agg")  # draw charts to files, not windows (works everywhere)
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

from app.config import DATA_DIR  # noqa: E402
from learning.lessons.common import OUTPUT_DIR  # noqa: E402

OUT = OUTPUT_DIR

# Pandas = "Excel inside Python". A DataFrame is a table with rows and named columns.
df = pd.read_csv(DATA_DIR / "training" / "documents.csv")

print("=== 1. First rows ===")
print(df.head())

print("\n=== 2. Size (rows, columns) ===")
print(df.shape)

print("\n=== 3. Missing values per column ===")
print(df.isna().sum())

print("\n=== 4. Duplicate rows ===")
print(df.duplicated().sum(), "duplicates")
df = df.drop_duplicates()  # data cleaning: remove exact repeats
print("after removing:", len(df), "rows")

print("\n=== 5. How many of each class? (balanced = similar counts) ===")
print(df["label"].value_counts())

# New column: text length in words
df["words"] = df["text"].str.split().str.len()
print("\n=== 6. Text length (words) per class ===")
print(df.groupby("label")["words"].describe()[["mean", "min", "max"]].round(1))

# --- Charts ---
fig, axes = plt.subplots(1, 2, figsize=(11, 4))
df["label"].value_counts().plot.bar(ax=axes[0], color="#4C72B0", title="Documents per class")
axes[0].set_ylabel("count")
for label, group in df.groupby("label"):
    axes[1].hist(group["words"], bins=15, alpha=0.6, label=label)
axes[1].set_title("Text length (words)")
axes[1].legend()
plt.tight_layout()
plt.savefig(OUT / "eda.png", dpi=110)
print(f"\n📊 Chart saved: {OUT / 'eda.png'}  (open it in VS Code)")

# 👉 What we learned:
#    - No missing values, short texts.
#    - 100 DUPLICATES! Why that matters: if the same text lands in BOTH the training set and the
#      test set, the model is tested on answers it already memorised -> the score looks better
#      than it really is. This is called DATA LEAKAGE. Always remove duplicates before splitting.
#    - After cleaning, the classes are only roughly balanced (94-150 each). That's OK.
#      (If 95% were invoices, a model that always says "invoice" would get 95% accuracy
#       while being useless — then accuracy would be a misleading metric.)
