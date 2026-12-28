"""
STEP 4 — Query rewriting (multi-query): ask the same question in several ways.

Run:   python -m learning.lessons.phase5_advanced_rag.step4_query_rewriting

Simple idea:
    Users write short, vague questions: "money back rules?"
    The LLM rewrites it into 3 clearer search queries, we search with ALL of them,
    and merge the results. More ways of asking = less chance of missing the right chunk.

    Related tricks (good to know for interviews):
      - HyDE: ask the LLM to write a FAKE answer, then search with that (answers look like documents).
      - Step-back: rewrite a specific question into a more general one first.
      - Follow-up rewriting: "and the second one?" -> "What is the due date of invoice GL-5521?"
"""

from langchain_chroma import Chroma
from pydantic import BaseModel, Field

from app.llm import get_llm
from app.retrieval import reciprocal_rank_fusion
from app.vectorstore import get_embeddings
from learning.lessons.common import sample_chunks

store = Chroma.from_documents(sample_chunks(), get_embeddings(), collection_name="multiquery_lesson")


class Queries(BaseModel):
    queries: list[str] = Field(description="3 different search queries for the same question")


rewriter = get_llm().with_structured_output(Queries)

question = "money back rules?"
rewritten = rewriter.invoke(
    f"Rewrite this question from an employee into 3 clear, different search queries "
    f"for a company document search engine: {question}"
).queries

print(f"🙋 Original: {question}")
for q in rewritten:
    print(f"   ✏️  {q}")

print("\n=== Original query only ===")
print("  ", [d.metadata["source"] for d in store.similarity_search(question, k=3)])

all_results = [store.similarity_search(q, k=3) for q in [question, *rewritten]]
merged = reciprocal_rank_fusion(all_results)
print("\n=== All 4 queries, merged with RRF ===")
print("  ", [d.metadata["source"] for d in merged[:3]])

# 👉 "money back" -> rewritten into "expense reimbursement policy..." -> finds policy_expense.pdf.
#    Cost: one extra LLM call per question. DocuMind's RAG AGENT does a smarter version of this
#    automatically: it can rephrase and search again if the first results are poor.
