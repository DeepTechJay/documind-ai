"""
STEP 6 — Unsupervised learning: let the computer find groups by itself.

Run:   python -m learning.lessons.phase3_ml_nlp.step6_clustering

Simple idea:
    Supervised   = we GIVE the answers (labels) and the model learns them.
    Unsupervised = NO answers. The model finds patterns alone.
    Like sorting a pile of mixed socks by colour without anyone telling you the colours.

    K-Means: "make K groups, each around a centre point". We ask for 4 groups and check
             whether they match the real 4 document types (which K-Means never saw).
    PCA:     squeezes 384 numbers down to 2, so we can DRAW the documents on a chart.
"""

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402
from sentence_transformers import SentenceTransformer  # noqa: E402
from sklearn.cluster import KMeans  # noqa: E402
from sklearn.decomposition import PCA  # noqa: E402
from sklearn.metrics import adjusted_rand_score  # noqa: E402

from app.config import DATA_DIR, settings  # noqa: E402
from learning.lessons.common import OUTPUT_DIR  # noqa: E402

df = pd.read_csv(DATA_DIR / "training" / "documents.csv").drop_duplicates().sample(300, random_state=1)
vectors = SentenceTransformer(settings.embedding_model).encode(df["text"].tolist(), normalize_embeddings=True)

# --- K-Means with 4 groups (labels are NOT used) ---
kmeans = KMeans(n_clusters=4, random_state=0, n_init=10)
df["cluster"] = kmeans.fit_predict(vectors)

print("=== Which real labels ended up in each cluster? ===")
print(pd.crosstab(df["cluster"], df["label"]))
score = adjusted_rand_score(df["label"], df["cluster"])
print(f"\nAgreement with the real labels (Adjusted Rand Index): {score:.2f}  (1.0 = perfect, 0 = random)")

# --- PCA: 384 dimensions -> 2, for a picture ---
points = PCA(n_components=2).fit_transform(vectors)
fig, axes = plt.subplots(1, 2, figsize=(12, 5))
for label in df["label"].unique():
    mask = (df["label"] == label).to_numpy()
    axes[0].scatter(points[mask, 0], points[mask, 1], s=12, label=label)
axes[0].set_title("Coloured by REAL label")
axes[0].legend()
axes[1].scatter(points[:, 0], points[:, 1], c=df["cluster"], s=12, cmap="tab10")
axes[1].set_title("Coloured by K-Means cluster (found alone)")
plt.tight_layout()
plt.savefig(OUTPUT_DIR / "clusters.png", dpi=110)
print("📊 Saved learning/outputs/clusters.png")

# 👉 Real uses: grouping thousands of unlabelled documents or support tickets to discover topics,
#    then labelling a few examples per group to train a supervised model.
