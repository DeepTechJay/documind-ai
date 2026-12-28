"""
STEP 2 — Text preprocessing: turning words into numbers.

Run:   python -m learning.lessons.phase3_ml_nlp.step2_text_preprocessing

Simple idea:
    ML models only understand NUMBERS. So we must turn text into numbers:
      1. Clean      -> lowercase, remove punctuation and numbers
      2. Tokenize   -> split into words ("tokens")
      3. Stopwords  -> drop very common words that carry no meaning ("the", "is", "and")
      4. Vectorize  -> count words (Bag of Words) or score them (TF-IDF)
"""

import re

import pandas as pd
from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS, CountVectorizer, TfidfVectorizer

text = "INVOICE No. 4521 from ABC Traders: the amount due is INR 12,000. Please pay the invoice by 5 March!"

# 1. Clean
cleaned = text.lower()
cleaned = re.sub(r"[^a-z\s]", " ", cleaned)  # keep only letters and spaces
print("1. Cleaned  :", " ".join(cleaned.split()))

# 2. Tokenize
tokens = cleaned.split()
print("2. Tokens   :", tokens)

# 3. Remove stopwords
tokens = [t for t in tokens if t not in ENGLISH_STOP_WORDS]
print("3. No stops :", tokens)

# 4a. Bag of Words: just COUNT each word
docs = [
    "invoice amount due pay invoice",
    "agreement between parties terminate agreement notice",
    "invoice payment due amount",
]
bow = CountVectorizer()
counts = bow.fit_transform(docs)
print("\n4a. Bag of Words (each row = a document, each column = a word count):")
print(pd.DataFrame(counts.toarray(), columns=bow.get_feature_names_out()))

# 4b. TF-IDF: a SMARTER score
#   TF  (term frequency)          = how often the word appears in THIS document  -> higher
#   IDF (inverse doc frequency)   = how RARE the word is across ALL documents     -> higher
#   So a word gets a high score if it's frequent HERE but rare ELSEWHERE = a good clue.
tfidf = TfidfVectorizer()
scores = tfidf.fit_transform(docs)
print("\n4b. TF-IDF scores (notice 'agreement' scores high in doc 2: frequent there, rare elsewhere):")
print(pd.DataFrame(scores.toarray(), columns=tfidf.get_feature_names_out()).round(2))

# 👉 Interview: "TF-IDF weights a word by how often it appears in a document, discounted by
#    how common it is across all documents. It's a strong, fast baseline for text classification."
#    Limitation: it doesn't understand MEANING ("car" and "automobile" are unrelated to it).
#    Embeddings fix that -> step 4.
