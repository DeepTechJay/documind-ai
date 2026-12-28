"""
STEP 1 — Tracing with LangSmith: CCTV for your AI.

Run:   python -m learning.lessons.phase10_evaluation.step1_tracing
Then open LangSmith -> Tracing -> project "documind" and click the newest traces.

Simple idea:
    An AI app makes many hidden steps: retrieve, prompt, LLM call, tool call...
    When an answer is wrong, you need to see WHICH step went wrong.
    LangSmith records every step automatically: inputs, outputs, time, tokens, errors.

    LangChain/LangGraph code is traced automatically when LANGSMITH_TRACING=true (.env).
    Your OWN Python functions can be traced too, with the @traceable decorator.
"""


from langsmith import traceable

from app.config import settings
from app.llm import get_llm
from app.retrieval import format_chunks, retrieve

if not settings.langsmith_tracing or not settings.langsmith_api_key:
    print("⚠️  Tracing is OFF. Set LANGSMITH_TRACING=true and LANGSMITH_API_KEY in .env to see traces.\n")


@traceable(name="find_context", run_type="retriever")  # shows as its own step in the trace
def find_context(question: str) -> str:
    return format_chunks(retrieve(question))


@traceable(name="documind_answer", tags=["lesson", "phase10"], metadata={"version": "1.0"})
def answer(question: str) -> str:
    context = find_context(question)  # nested -> appears INSIDE this trace
    return get_llm().invoke(f"Answer from this context only:\n{context}\n\nQuestion: {question}").text


print(answer("How many weeks of paternity leave do employees get?"))
print(f"\n👉 Open LangSmith -> project '{settings.langsmith_project}' -> trace 'documind_answer'.")
print("   You'll see a TREE: documind_answer -> find_context -> the LLM call (with the exact prompt,")
print("   tokens used and time taken). Tags and metadata let you filter traces later.")

# 👉 Interview: "I use LangSmith tracing to debug and monitor: when an answer is wrong I can see
#    whether retrieval found the right chunks (retrieval problem) or the LLM ignored them (generation problem)."
