"""Tests for the machine-learning document classifier (no AI calls)."""

import pandas as pd
from sklearn.model_selection import train_test_split

from app.classifier import TRAINING_FILE, get_classifier, train_classifier


def test_classifier_accuracy_on_unseen_data():
    data = pd.read_csv(TRAINING_FILE).drop_duplicates()
    train, test = train_test_split(data, test_size=0.2, random_state=0, stratify=data["label"])
    model = get_classifier().__class__(get_classifier().steps)  # fresh copy of the same pipeline
    model.fit(train["text"], train["label"])
    accuracy = (model.predict(test["text"]) == test["label"]).mean()
    assert accuracy > 0.90


def test_classifier_predicts_obvious_examples():
    model = train_classifier()
    examples = {
        "Invoice No. 55. Amount due INR 4,000. GST 18%. Pay within 30 days.": "invoice",
        "This Agreement is made between A and B. Either party may terminate with notice.": "contract",
        "Rahul Verma. Python Developer. Skills: Python, SQL. 3 years experience.": "resume",
        "Leave policy. All employees get 24 days of annual leave. HR approval required.": "policy",
    }
    for text, expected in examples.items():
        assert model.predict([text])[0] == expected
