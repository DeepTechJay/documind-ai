"""
STEP 4 — Experiments in LangSmith: a dataset + an evaluator, results in a dashboard.

Run:   python -m learning.lessons.phase10_evaluation.step4_langsmith_evaluate
Needs documents loaded (python -m scripts.load_samples) and a LangSmith key.
Then open LangSmith -> Datasets & Experiments -> "documind-qa".

Simple idea:
    1. Upload test questions + correct answers to LangSmith as a DATASET (once).
    2. evaluate() runs our app on every question and scores each answer with our EVALUATOR.
    3. Every run is saved as an EXPERIMENT. Change a prompt -> run again -> compare side by side.
"""

from langsmith import Client, evaluate
from pydantic import BaseModel

from app.llm import resilient
from learning.lessons.common import answer_with_rag, load_eval_dataset

client = Client()
DATASET = "documind-qa"

# 1. Create the dataset once (inputs = what goes in, outputs = the correct answer)
if not client.has_dataset(dataset_name=DATASET):
    ds = client.create_dataset(DATASET, description="DocuMind RAG questions with reference answers")
    items = load_eval_dataset()
    client.create_examples(
        dataset_id=ds.id,
        inputs=[{"question": i["question"]} for i in items],
        outputs=[{"answer": i["ground_truth"]} for i in items],
    )
    print(f"✔ Created dataset '{DATASET}' with {len(items)} examples")


# 2. The "target": the function being tested (our RAG)
def target(inputs: dict) -> dict:
    answer, _ = answer_with_rag(inputs["question"])
    return {"answer": answer}


# 3. The evaluator: an LLM judge that compares our answer with the reference
class Verdict(BaseModel):
    correct: bool


judge = resilient(lambda m: m.with_structured_output(Verdict), temperature=0)  # main model + backups


def correctness(inputs: dict, outputs: dict, reference_outputs: dict) -> bool:
    verdict = judge.invoke(
        f"Question: {inputs['question']}\nReference answer: {reference_outputs['answer']}\n"
        f"Student answer: {outputs.get('answer', '(no answer - the app failed)')}\n"
        "Is the student answer factually correct and complete?")
    return verdict.correct


# 4. Run the experiment
results = evaluate(target, data=DATASET, evaluators=[correctness], experiment_prefix="rag-hybrid-rerank",
                   max_concurrency=1)  # 1 at a time = stays under free rate limits
df = results.to_pandas()
print(df[["inputs.question", "feedback.correctness"]].to_string(index=False, max_colwidth=70))
print(f"\n📊 Correct: {df['feedback.correctness'].mean():.0%}")
print("👉 Open LangSmith -> Datasets & Experiments -> documind-qa to see every answer, trace and score.")
