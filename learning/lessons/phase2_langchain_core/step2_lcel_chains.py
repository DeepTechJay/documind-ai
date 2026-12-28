"""
STEP 2 — Chains with LCEL: connect steps with the | pipe.

Run:   python -m learning.lessons.phase2_langchain_core.step2_lcel_chains

Simple idea:
    LCEL = LangChain Expression Language.  chain = prompt | llm | parser
    Like a factory line: the output of each machine goes into the next one.

    Every piece is a "Runnable", so EVERY chain automatically gets:
        .invoke(x)    one input  -> one output
        .batch([..])  many inputs at once (in parallel)
        .stream(x)    output piece by piece
"""

from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import RunnableLambda, RunnableParallel

from app.llm import get_llm

llm = get_llm()

# ---------------------------------------------------------------
# Part A: the simplest chain
# ---------------------------------------------------------------
prompt = ChatPromptTemplate.from_template("Explain '{term}' to a new accounts intern in one sentence.")
chain = prompt | llm | StrOutputParser()   # StrOutputParser: AIMessage -> plain text

print("=== Part A: invoke ===")
print(chain.invoke({"term": "purchase order"}))

# ---------------------------------------------------------------
# Part B: batch = many inputs in parallel (much faster than a loop)
# ---------------------------------------------------------------
print("\n=== Part B: batch ===")
terms = [{"term": "GST"}, {"term": "TDS"}, {"term": "accounts payable"}]
for t, answer in zip(terms, chain.batch(terms)):
    print(f"  {t['term']}: {answer}")

# ---------------------------------------------------------------
# Part C: stream works on the WHOLE chain too
# ---------------------------------------------------------------
print("\n=== Part C: stream ===")
for piece in chain.stream({"term": "invoice"}):
    print(piece, end="", flush=True)
print()

# ---------------------------------------------------------------
# Part D: RunnableLambda (your own Python function as a step)
#         RunnableParallel (run several chains on the SAME input at once)
# ---------------------------------------------------------------
document = """This Agreement is made between ABC Traders and XYZ Logistics. XYZ will deliver goods
monthly for 12 months. ABC will pay INR 50,000 per month. Either party may end it with 60 days notice."""

clean = RunnableLambda(lambda text: " ".join(text.split()))  # remove extra spaces/newlines

summary_chain = ChatPromptTemplate.from_template("Summarize in 1 sentence:\n{doc}") | llm | StrOutputParser()
type_chain = (ChatPromptTemplate.from_template(
    "Reply with ONE word - invoice, contract, resume or policy:\n{doc}") | llm | StrOutputParser())

analyse = clean | (lambda doc: {"doc": doc}) | RunnableParallel(summary=summary_chain, doc_type=type_chain)

print("\n=== Part D: clean -> (summary AND type, in parallel) ===")
print(analyse.invoke(document))

# 👉 Interview: "LCEL composes Runnables with |. Every chain gets invoke/batch/stream
#    and parallelism for free, and every step shows up in LangSmith traces."
