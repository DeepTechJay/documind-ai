"""
STEP 5 — A complete RAG chain (Retrieval-Augmented Generation).

Run:   python -m learning.lessons.phase4_rag.step5_rag_chain

Simple idea — an OPEN-BOOK EXAM:
    question -> find the relevant pages (retrieve) -> give pages + question to the LLM -> answer

    Without RAG: the LLM has never seen your company's documents -> it guesses (hallucinates).
    With RAG:    the LLM answers ONLY from your documents, and tells you the source.
"""

from langchain_chroma import Chroma
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import RunnablePassthrough

from app.llm import get_llm
from app.vectorstore import get_embeddings
from learning.lessons.common import sample_chunks

retriever = Chroma.from_documents(sample_chunks(), get_embeddings(), collection_name="rag_lesson").as_retriever(
    search_kwargs={"k": 3})


def format_docs(docs) -> str:
    """Put each chunk's source label next to its text, so the LLM can cite it."""
    return "\n\n".join(f"[{d.metadata['source']}, page {d.metadata['page']}]\n{d.page_content}" for d in docs)


prompt = ChatPromptTemplate.from_template("""Answer the question using ONLY the context below.
If the answer is not in the context, say "I don't know based on the documents." Do not guess.
End with the source in brackets.

<context>
{context}
</context>

Question: {question}""")

# The RAG chain, in LCEL:
#   {"context": question -> retriever -> format_docs,  "question": question unchanged}
#   -> prompt -> LLM -> text
rag_chain = (
    {"context": retriever | format_docs, "question": RunnablePassthrough()}
    | prompt
    | get_llm()
    | StrOutputParser()
)

questions = [
    "How many weeks of maternity leave do employees get?",
    "What is the penalty if XYZ Logistics delivers late?",
    "Who is the CEO of Sunrise Retail?",   # NOT in the documents -> should say "I don't know"
]
for q in questions:
    print(f"🙋 {q}")
    print(f"🤖 {rag_chain.invoke(q)}\n")

# --- Compare: the same question WITHOUT RAG ---
print("=== Without RAG (the LLM has never seen our documents) ===")
print("🤖", get_llm().invoke("What is the penalty if XYZ Logistics delivers late to Sunrise Retail?").text[:300])

# 👉 The 3rd question shows the most important RAG rule: say "I don't know" instead of inventing.
#    DocuMind's RAG agent (app/agents/specialists.py) is this chain, upgraded into an agent
#    that decides itself WHAT to search (and can search several times) + Phase 5 upgrades.
