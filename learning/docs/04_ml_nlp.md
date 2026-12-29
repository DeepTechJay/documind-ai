# Phase 3 — ML & NLP: classic machine learning for text 📊

> **Goal:** learn the "before LLMs" toolkit (Pandas, TF-IDF, Scikit-learn, Hugging Face embeddings),
> build DocuMind's document classifier, and know **when NOT to use an LLM**.

**How to study this phase:** for each step, read its section below → run the script → look at the output → read the script's code (it's short and fully commented).

```
learning/lessons/phase3_ml_nlp/
├── step1_eda.py                  → look at the data first (Pandas + charts)
├── step2_text_preprocessing.py   → turn words into numbers (Bag of Words, TF-IDF)
├── step3_tfidf_classifier.py     → train + test a classifier (Scikit-learn)
├── step4_transformers_basics.py  → tokens, embeddings, similarity (Hugging Face)
├── step5_compare_classifiers.py  → TF-IDF vs embeddings vs LLM: who wins?
└── step6_clustering.py           → find groups with NO labels (K-Means, PCA)
app/classifier.py                 → DocuMind's real "hybrid ML → LLM" classifier
data/training/documents.csv       → 600 labelled example texts (text, label)
learning/outputs/                 → charts are saved here (gitignored, created automatically)
```

Run any step from the project folder (venv on):
```bash
python -m learning.lessons.phase3_ml_nlp.step1_eda
```
> 💡 Charts are saved in `learning/outputs/` (created automatically). Open them from VS Code's sidebar.
> Only **step 5** calls an LLM. All the others are free, offline and fast.
> Steps 4–6 download a free ~90 MB model the first time.

---

## Step 1 — EDA: look before you learn 🔍

- **What it is:** EDA (Exploratory Data Analysis) = checking your data **before** training a model.
- **Analogy:** a doctor checks the patient before giving medicine.
- **Pandas** = "Excel inside Python". A **DataFrame** = a table with rows and named columns.

```python
df = pd.read_csv(DATA_DIR / "training" / "documents.csv")
df.shape                 # how big?
df.isna().sum()          # missing values?
df.duplicated().sum()    # duplicates?
df = df.drop_duplicates()
df["label"].value_counts()                     # balanced?
df["words"] = df["text"].str.split().str.len() # new column: text length
```

### What you'll see (real output, shortened)
```
=== 2. Size (rows, columns) ===
(600, 2)
=== 3. Missing values per column ===
text     0
label    0
=== 4. Duplicate rows ===
100 duplicates
after removing: 500 rows
=== 5. How many of each class? ===
resume      150
invoice     150
contract    106
policy       94
=== 6. Text length (words) per class ===
          mean   min   max
contract  21.9  19.0  28.0
invoice   16.3  12.0  20.0
...
📊 Chart saved: .../learning/outputs/eda.png  (open it in VS Code)
```

### 🚨 The big lesson: duplicates cause **data leakage**
- The CSV has **100 exact duplicates on purpose**.
- If the same text lands in **both** the training set and the test set, the model is tested on an answer it already memorised.
- **Analogy:** a student sees the exact exam questions the night before. 100% score, but they learned nothing.
- The score looks better than it really is. This is **data leakage**. Fix: `drop_duplicates()` **before** splitting.

### Balanced classes?
- 94 to 150 per class = roughly balanced. Fine.
- If 95% were invoices, a model that **always** says "invoice" would get 95% accuracy and be useless. Then accuracy lies; look at precision/recall (step 3).
- 🎤 *Interview:* "Before training I do EDA: size, missing values, duplicates, class balance. I remove duplicates before splitting to avoid leakage."

---

## Step 2 — Text preprocessing: words → numbers 🔢

ML models only understand **numbers**. So text goes through 4 steps:

| Step | What | Example |
|---|---|---|
| 1. Clean | lowercase, keep only letters | `invoice no from abc traders the amount due ...` |
| 2. Tokenize | split into words ("tokens") | `['invoice', 'no', 'from', 'abc', ...]` |
| 3. Stopwords | drop common words with no meaning (`the`, `is`, `from`) | `['invoice', 'abc', 'traders', 'inr', 'pay', 'invoice', 'march']` |
| 4. Vectorize | turn words into numbers | Bag of Words or TF-IDF |

### Bag of Words (`CountVectorizer`)
- **What it is:** count how many times each word appears. Order is ignored.
- **Analogy:** tip all the words into a bag and count them.

### TF-IDF (`TfidfVectorizer`)
- **What it is:** a **smarter score** for each word in each document.
  - **TF** (term frequency) = how often the word appears in **this** document → score goes up.
  - **IDF** (inverse document frequency) = how **rare** the word is across **all** documents → rare words score higher.
- A word scores high when it is **frequent here but rare elsewhere** = a good clue.
- **Analogy:** the word "the" is in every letter, so it tells you nothing. The word "agreement" appears in only some letters, so when you see it twice, it's a strong hint.

### What you'll see (real output, shortened)
```
4b. TF-IDF scores (notice 'agreement' scores high in doc 2: frequent there, rare elsewhere):
   agreement  amount  between   due  ...  parties   pay  payment  terminate
0       0.00    0.36     0.00  0.36  ...     0.00  0.47      0.0       0.00
1       0.71    0.00     0.35  0.00  ...     0.35  0.00      0.0       0.35
2       0.00    0.46     0.00  0.46  ...     0.00  0.00      0.6       0.00
```
(Pandas hides middle columns with `...` when the table is wide.)

- **Limitation:** TF-IDF does not understand **meaning**. "end" and "terminate" are unrelated words to it. Embeddings fix that (step 4).
- 🎤 *Interview:* "TF-IDF weights a word by how often it appears in a document, discounted by how common it is overall. It's a strong, fast baseline for text classification."

---

## Step 3 — Train a classifier with Scikit-learn 🎯

- **Supervised learning** = learning from examples **with answers** (labels).
- **Analogy:** a teacher shows 400 solved examples, then gives an exam of 100 **new** questions.

### 1. Split into train and test
```python
X_train, X_test, y_train, y_test = train_test_split(
    df["text"], df["label"], test_size=0.2, random_state=42, stratify=df["label"])
```
- 500 rows → **400 train / 100 test**.
- `stratify` = keep the same class mix in both parts. `random_state=42` = the same split every run.

### 2. A `Pipeline` + 4 algorithms
```python
pipe = Pipeline([("tfidf", TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True)), ("clf", clf)])
```
- **Pipeline** = TF-IDF then the model, glued together. Like an LCEL chain, but for Scikit-learn.
- `ngram_range=(1, 2)` = use single words **and** word pairs ("per month", "due date").
- `sublinear_tf=True` = a word seen 10 times doesn't count 10× more (it uses a log). Fairer.
- Same features, 4 different "brains": Naive Bayes, Logistic Regression, Linear SVM, Random Forest.

### Cross-validation, in plain words
- **What it is:** split the **training** data into 5 parts. Train on 4, test on 1. Repeat 5 times. Average the scores.
- **Analogy:** 5 mock exams instead of 1. One lucky or unlucky exam can't fool you.

### What you'll see (real output)
```
Train: 400 texts | Test: 100 texts (after removing duplicates)

Model                   Test acc  5-fold CV  Train time
Naive Bayes               100.0%     100.0%       0.03s
Logistic Regression       100.0%     100.0%       0.07s
Linear SVM                100.0%     100.0%       0.04s
Random Forest             100.0%     100.0%       0.54s

=== Classification report (Logistic Regression) ===
              precision    recall  f1-score   support
    contract       1.00      1.00      1.00        21
    invoice        1.00      1.00      1.00        30
    policy         1.00      1.00      1.00        19
    resume         1.00      1.00      1.00        30
📊 Saved learning/outputs/confusion_matrix.png  (the diagonal = correct answers)

=== Top 6 clue-words per class ===
  contract : agreement, months, per month, between, and, service
  invoice  : invoice, due, inr, 500, 000, amount
  policy   : employees, policy, the, all, rules, must
  resume   : experience, skills, com, education, years, executive

New text: Kindly remit INR 18,500 for the printer cartridges supplied. GST included.
 -> invoice  (confidence 66%)
```
- **Why 100%?** Our data is generated from templates, so it is easy. Real documents are messier.
- Notice the new text: correct, but only **66%** sure. It doesn't say "invoice" anywhere. That's why DocuMind asks the LLM when confidence is below 60%.

### The metrics, in plain words (example: the "invoice" class)
| Metric | Question it answers | Analogy (a spam filter) |
|---|---|---|
| **Precision** | When it says "invoice", how often is it right? | Of mails moved to spam, how many were really spam? |
| **Recall** | Of all real invoices, how many did it find? | Of all spam mails, how many did it catch? |
| **F1** | One number balancing both | The "overall grade" |
| **Support** | How many real examples of this class in the test set | — |

- **Confusion matrix** = a table: rows = the truth, columns = the prediction. The **diagonal** = correct. Anything off the diagonal shows *which* classes get mixed up (e.g. contracts called policies).
- **Explainability:** Logistic Regression gives each word a weight (`coef_`). The top weights = the words it trusts most. You can **explain** its decision. Hard to do with an LLM.
- 🎤 *Interview:* "I split 80/20 with stratify, used 5-fold cross-validation, and reported precision, recall and F1 per class, not only accuracy."

---

## Step 4 — Transformers & embeddings (Hugging Face) 🤗

- **What it is:** a **transformer** is a neural network that has read billions of sentences and learned **meaning**.
- An **embedding** = a list of numbers (here **384**) that represents a text's meaning. Similar meanings → similar numbers.
- **Analogy:** GPS coordinates for meaning. "end the contract" and "cancel the agreement" live in the same neighbourhood.

Two kinds of transformers (good interview point):
| Kind | Examples | Job |
|---|---|---|
| **Encoder** (reads) | BERT, MiniLM | understanding, embeddings, classification |
| **Decoder** (writes) | GPT, Llama | chatbots, text generation |

We use `settings.embedding_model` = `sentence-transformers/all-MiniLM-L6-v2` (free, local, ~90 MB).

```python
tokenizer.tokenize(sentence)                       # 1. text -> tokens
model = SentenceTransformer(MODEL)
vectors = model.encode(sentences, normalize_embeddings=True)   # 2. text -> 384 numbers
cosine(vectors[0], vectors[i])                     # 3. how close are two meanings?
```
- **Cosine similarity** = how much two arrows point the same way. 1 = same meaning, 0 = unrelated.

### What you'll see (real output)
```
=== 1. Tokenizer ===
tokens: ['the', 'contract', 'terminates', 'after', '60', 'days', "'", 'notice', '.']
ids   : [101, 1996, 3206, 28790, 2044, 3438, 2420, 1005, 5060, 1012, 102]
7 words -> 9 tokens

=== 2. Embeddings ===
shape: (5, 384) -> 5 sentences x 384 numbers each

=== 3. Similarity to: 'How do I end the contract?' ===
  0.36  Either party may terminate with 60 days notice.
  0.58  The agreement can be cancelled with written notice.
  0.23  Invoice total due: INR 53,100
  0.22  Employees get 24 days of annual leave.
```
- 11 ids but 9 tokens? The model adds 2 special tokens: `101` = `[CLS]` (start) and `102` = `[SEP]` (end).
- "cancelled with written notice" scores **0.58** although it shares almost **no words** with the question. TF-IDF would score it near 0.
- This is **semantic search**, the foundation of RAG (Phase 4, `05_rag.md`).

### TF-IDF vs embeddings
| | TF-IDF | Embeddings |
|---|---|---|
| Understands meaning? | ❌ only exact words | ✅ synonyms too |
| Speed / size | super fast, tiny | slower, needs a model |
| Explainable? | ✅ word weights | ❌ 384 mystery numbers |
| Best for | classification with clear keywords | semantic search, RAG |

- 🎤 *Interview:* "TF-IDF matches words; embeddings match meaning. I use TF-IDF for the classifier and embeddings for RAG retrieval."

---

## Step 5 — Classic ML vs embeddings vs LLM 🥊

The **same 24 unseen test texts**, classified 3 ways:
1. **TF-IDF + Logistic Regression** (classic ML)
2. **Embeddings + Logistic Regression** (transformer numbers fed into classic ML)
3. **LLM zero-shot** (no training at all, just ask) — via `resilient(lambda m: m.with_structured_output(Label))`, where `Label.doc_type` is the `DocType` literal, and `llm.batch(..., config={"max_concurrency": 4})` (4 calls at a time).

- **Zero-shot** = the model gets **no examples**, only the task. (Few-shot = a few examples.)
- Only 24 texts, because each LLM call uses free quota.

### What you'll see (sketch — this step calls the LLM)
```
Method                  Accuracy  Time for 24 texts     Cost
TF-IDF + LogReg             100%             0.002s     free
Embeddings + LogReg         100%             0.150s     free
LLM zero-shot                96%             6.500s      API
```
- All are accurate here, but the LLM is **~1000× slower** and uses API quota.
- TF-IDF **needs labelled data**. The LLM needs **none** and handles strange documents better.
- So... why not combine them? 👇

---

## 🧱 `app/classifier.py` — the hybrid ML → LLM classifier

- **What it is:** a 2-level system. Fast, free ML first. The LLM only when the ML is unsure.
- **Analogy:** a hospital front desk. The nurse handles easy cases in seconds. Only unclear cases go to the specialist doctor (expensive, slow).

```python
CONFIDENCE_THRESHOLD = 0.60

def classify_document(text: str) -> dict:
    model = get_classifier()
    probabilities = model.predict_proba([text])[0]   # one chance per class, they add up to 1
    ...
    if confidence >= CONFIDENCE_THRESHOLD:
        return {"doc_type": label, "confidence": ..., "classified_by": "ml-model"}
    return {"doc_type": classify_with_llm(text), "confidence": ..., "classified_by": "llm"}
```
- `train_classifier()` → reads the CSV, **drops duplicates**, trains the same TF-IDF + Logistic Regression pipeline as step 3 (on all 500 rows), saves it with **joblib** to `storage/doc_classifier.joblib` (gitignored).
- `get_classifier()` → loads the saved file, or trains it the first time. `@lru_cache` = load it **once**, then keep it in memory.
- `classify_with_llm()` → structured output (`LLMClassification` with `doc_type: DocType`), first 3,000 characters inside `<document>` tags, with `resilient()` backups.
- The result says **who** decided (`"ml-model"` or `"llm"`), which is useful for debugging and evaluation.
- Used in the ingest pipeline (`app/agents/ingest_graph.py`, Phases 7–8): upload → **classify** → extract (`extract_data`, Phase 2) → save.
- 🎤 *Interview favourite:* "I built a hybrid classifier: TF-IDF + Logistic Regression handles most documents in about a millisecond for free; only low-confidence cases (< 0.6) go to the LLM. It saves cost and latency and keeps answers consistent."

---

## Step 6 — Unsupervised learning: clustering 🧦

- **Supervised** = we give the answers (labels). **Unsupervised** = no answers; the model finds patterns alone.
- **Analogy:** sorting a pile of mixed socks by colour, without anyone telling you the colours.
- **K-Means** = "make K groups, each around a centre point". We ask for `n_clusters=4` and check whether the groups match the real 4 types (which K-Means **never saw**).
- **PCA** = squeeze 384 numbers down to 2, so we can **draw** each document as a dot.
  **Analogy:** a shadow of a 3D object on a wall. Some detail is lost, but you see the shape.

```python
df = pd.read_csv(...).sample(300, random_state=1)
vectors = SentenceTransformer(settings.embedding_model).encode(df["text"].tolist(), normalize_embeddings=True)
df["cluster"] = KMeans(n_clusters=4, random_state=0, n_init=10).fit_predict(vectors)
adjusted_rand_score(df["label"], df["cluster"])
```
- **Adjusted Rand Index (ARI)** = how well the found groups match the real labels. 1.0 = perfect, 0 = random.

### What you'll see (real output)
```
=== Which real labels ended up in each cluster? ===
label    contract  invoice  policy  resume
cluster
0               0        0      74       0
1              78        0       0       0
2               0        0       0      75
3               0       73       0       0

Agreement with the real labels (Adjusted Rand Index): 1.00  (1.0 = perfect, 0 = random)
📊 Saved learning/outputs/clusters.png
```
- Each cluster holds exactly one document type. Embeddings alone separated them perfectly (easy template data again).
- Cluster numbers (0, 1, 2, 3) are just names. K-Means doesn't know "invoice"; you look inside to name them.
- **Real use:** group thousands of unlabelled documents or support tickets to discover topics, then label a few per group to train a supervised model.
- 🎤 *Interview:* "K-Means on sentence embeddings recovered the 4 document types without labels (ARI 1.0). PCA reduced 384 dimensions to 2 for visualisation."

---

## 🧠 Overfitting, in plain words (interview must-know)
- **What it is:** a model that **memorises** the training data instead of learning the pattern. Great on training data, bad on new data.
- **Analogy:** a student who memorises past papers word by word, then fails when the questions change slightly.
- **How we guard against it:** a separate **test set**, **cross-validation**, removing **duplicates** (leakage), and simple models (Logistic Regression) when data is small.
- Opposite problem: **underfitting** = the model is too simple to learn even the training data.

---

## ✍️ Try it yourself (5-minute exercises)

1. In `step1_eda.py`, comment out `df = df.drop_duplicates()`. How do the class counts change?
2. In `step3_tfidf_classifier.py`, change `new` to *"We are hiring a Python developer with 3 years experience."* Which class and what confidence?
3. In `step3_tfidf_classifier.py`, change `ngram_range=(1, 2)` to `(1, 1)` in the `best` pipeline. Do the top clue-words change (no more "per month")?
4. In `step4_transformers_basics.py`, add the sentence *"Please pay the bill."* Is it closer to the invoice sentence than to the contract sentences?
5. In `step6_clustering.py`, change `n_clusters=4` to `3`. Which two document types get merged, and what happens to the ARI?

---

## 🎤 Interview questions (with simple answers)

1. **What is EDA and why do it first?** → Exploring the data (size, missing values, duplicates, class balance) before modelling, so you don't train on bad data.
2. **What is data leakage?** → When test information sneaks into training, e.g. duplicate rows in both sets. Scores look great but are fake. Fix: drop duplicates and split before any fitting.
3. **What is TF-IDF?** → A word score: high if the word is frequent in this document but rare across all documents. A fast, strong baseline for text classification.
4. **Precision vs recall?** → Precision: when the model says X, how often it is right. Recall: of all real X, how many it found. F1 balances both.
5. **What is a confusion matrix?** → A table of truth vs prediction. The diagonal is correct; off-diagonal cells show which classes get confused.
6. **What is cross-validation?** → Split training data into k parts, train k times each time testing on a different part, then average. More reliable than one split.
7. **What is overfitting and how do you prevent it?** → Memorising training data and failing on new data. Use a test set, cross-validation, more data, simpler models or regularisation.
8. **TF-IDF vs embeddings?** → TF-IDF counts exact words and is fast and explainable. Embeddings capture meaning (synonyms) and power semantic search and RAG.
9. **Encoder vs decoder transformers?** → Encoders (BERT, MiniLM) read text to understand it and make embeddings. Decoders (GPT, Llama) generate text.
10. **Why not use an LLM for everything?** → LLMs are slower, cost money/quota and are less consistent. For a simple task with labelled data, classic ML is ~1000× faster and free. Best: a hybrid, ML first, LLM when unsure, like DocuMind's `app/classifier.py`.
