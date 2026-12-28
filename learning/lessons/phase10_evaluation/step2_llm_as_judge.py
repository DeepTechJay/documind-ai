"""
STEP 2 — LLM-as-a-judge: use one LLM to grade another LLM's answers.

Run:   python -m learning.lessons.phase10_evaluation.step2_llm_as_judge
Needs documents loaded:   python -m scripts.load_samples

Simple idea:
    AI answers are free text, so "answer == expected" doesn't work
    ("60 days notice" vs "sixty days' written notice" are both right).
    So we ask a JUDGE LLM, with clear rules, to score each answer:
      - correctness:  does it match the known correct answer?            (needs a ground truth)
      - faithfulness: is every claim supported by the retrieved context? (catches HALLUCINATIONS)

    Like a teacher with an answer key.
"""

from pydantic import BaseModel, Field

from app.llm import resilient
from learning.lessons.common import answer_with_rag, load_eval_dataset


class Grade(BaseModel):
    correctness: int = Field(description="1-5: how well the answer matches the reference answer (5 = fully correct)")
    faithful: bool = Field(description="True if EVERY claim in the answer is supported by the context")
    reason: str = Field(description="One short sentence explaining the grade")


# resilient() = main model + backup models. If one model is busy, rate-limited or makes a
# small tool-call mistake, the next model tries. (Free tiers fail sometimes — plan for it.)
judge = resilient(lambda m: m.with_structured_output(Grade), temperature=0)

JUDGE_PROMPT = """You are a strict grader of an AI assistant's answers.
<question>{q}</question>
<reference_answer>{ref}</reference_answer>
<context_the_assistant_saw>{ctx}</context_the_assistant_saw>
<assistant_answer>{ans}</assistant_answer>
Grade correctness against the reference, and faithfulness against the context."""

dataset = load_eval_dataset()[:5]  # 5 questions (each uses 2 LLM calls: answer + judge)
total = 0
for item in dataset:
    answer, contexts = answer_with_rag(item["question"])
    grade = judge.invoke(JUDGE_PROMPT.format(q=item["question"], ref=item["ground_truth"],
                                             ctx="\n---\n".join(contexts), ans=answer))
    total += grade.correctness
    print(f"🙋 {item['question']}\n🤖 {answer[:150]}")
    print(f"⚖️  correctness {grade.correctness}/5 | faithful: {grade.faithful} | {grade.reason}\n")

print(f"📊 Average correctness: {total / len(dataset):.1f} / 5")

# 👉 Run this after EVERY change (new prompt, new chunk size, new model) to see if quality went
#    up or down. That's "regression testing" for AI. Ragas (step 3) and LangSmith (step 4)
#    are tools that package exactly this idea.
