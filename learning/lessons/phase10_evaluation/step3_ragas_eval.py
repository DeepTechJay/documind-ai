"""
STEP 3 — Ragas: standard quality scores for RAG apps.

Run:   python -m learning.lessons.phase10_evaluation.step3_ragas_eval
Needs documents loaded:   python -m scripts.load_samples
(Makes many LLM calls: ~5 per question. We test 4 questions. Takes ~2-4 minutes on the free tier.)

Simple idea — Ragas checks BOTH halves of RAG:

    RETRIEVAL (did we find the right chunks?)
      - context_precision : are the retrieved chunks relevant? (little junk)
      - context_recall    : do the chunks contain everything needed for the right answer?

    GENERATION (did the LLM use them well?)
      - faithfulness      : is the answer supported by the chunks? (low = HALLUCINATION)
      - answer_relevancy  : does the answer actually address the question?

    All scores are 0 to 1 (higher = better). Ragas uses an LLM (our free Groq/Gemini) as the judge.
"""

import warnings

from ragas import EvaluationDataset, RunConfig, evaluate
from ragas.embeddings import LangchainEmbeddingsWrapper
from ragas.llms import LangchainLLMWrapper
from ragas.metrics import Faithfulness, LLMContextPrecisionWithReference, LLMContextRecall, ResponseRelevancy

from app.llm import get_llm
from app.vectorstore import get_embeddings
from learning.lessons.common import answer_with_rag, load_eval_dataset

warnings.filterwarnings("ignore")

# 1. Run our RAG on the test questions and collect everything Ragas needs
rows = []
for item in load_eval_dataset()[:4]:
    answer, contexts = answer_with_rag(item["question"])
    rows.append({
        "user_input": item["question"],      # the question
        "response": answer,                  # our app's answer
        "retrieved_contexts": contexts,      # the chunks our app found
        "reference": item["ground_truth"],   # the known correct answer
    })
    print(f"✔ answered: {item['question']}")

# 2. Score it
judge_llm = LangchainLLMWrapper(get_llm())                  # the judge (free)
judge_embeddings = LangchainEmbeddingsWrapper(get_embeddings())  # for answer_relevancy (local, free)
result = evaluate(
    EvaluationDataset.from_list(rows),
    # strictness=1 -> ask for 1 generated question, not 3 (Groq returns only 1 anyway)
    metrics=[Faithfulness(), ResponseRelevancy(strictness=1), LLMContextPrecisionWithReference(), LLMContextRecall()],
    llm=judge_llm,
    embeddings=judge_embeddings,
    # Free Groq allows ~8,000 tokens per minute. Ragas normally runs many jobs at the same time,
    # which hits that limit. max_workers=1 = one job at a time: slower, but it works for free.
    run_config=RunConfig(max_workers=1, timeout=180, max_retries=6, max_wait=60),
    show_progress=False,
)

# 3. Results
df = result.to_pandas()
score_columns = [c for c in df.columns if c not in ("user_input", "response", "retrieved_contexts", "reference")]
print("\n=== Scores per question ===")
print(df[["user_input", *score_columns]].round(2).to_string(index=False, max_colwidth=45))
print("\n=== Average ===")
print(df[score_columns].mean().round(2).to_string())

# 👉 NaN in a cell = that judge call failed (usually the free-tier rate limit). Wait and re-run,
#    or switch model in .env. A judge is also an LLM, so it is NOT perfect: a very short answer like
#    "60 days." can get a strange faithfulness score. Look at averages over many questions.
#
# 👉 How to read it:
#    low context_recall    -> fix RETRIEVAL (chunk size, hybrid search, more k, better embeddings)
#    low faithfulness      -> fix GENERATION (stricter prompt: "only from context", lower temperature)
#    low answer_relevancy  -> the answer drifts off-topic; tighten the prompt
#
# 📝 DeepEval is another popular tool for this (pytest-style tests for LLMs). It currently has a
#    package conflict with the Hugging Face libraries we use, so we don't install it. Our
#    tests/test_llm_quality.py shows the same idea (LLM-judged tests with pytest).
#    See learning/docs/11_evaluation_safety.md.
