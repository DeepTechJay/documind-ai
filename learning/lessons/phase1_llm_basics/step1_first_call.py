"""
STEP 1 — Your first LLM call.

Run:   python -m learning.lessons.phase1_llm_basics.step1_first_call

You will learn:
    - how to ask an LLM a question (.invoke)
    - what comes back (an AIMessage, not just text)
    - how many tokens it used
    - how easy it is to switch providers
"""

from app.llm import get_llm

question = "Explain what an invoice is in one simple sentence."

# ---------------------------------------------------------------
# Part A: Ask Groq
# ---------------------------------------------------------------
llm = get_llm()                 # get our LLM (Groq by default)
response = llm.invoke(question) # send the question, wait for the full answer

print("=== Part A: Groq ===")
print("🤖 Answer:", response.text)
print()

# The answer is not plain text. It's an AIMessage object with extra info inside.
print("📦 Answer type :", type(response).__name__)
print("🏷️  Model       :", response.response_metadata.get("model_name"))
print("🔢 Tokens used :", response.usage_metadata)
#   input_tokens  = your question
#   output_tokens = the answer
#   total_tokens  = both (this is what providers count for limits and pricing)

# ---------------------------------------------------------------
# Part B: Ask Gemini — SAME code, only the provider name changes
# ---------------------------------------------------------------
gemini = get_llm("gemini")
response = gemini.invoke(question)

print()
print("=== Part B: Gemini ===")
print("🤖 Answer:", response.text)
print("🔢 Tokens used :", response.usage_metadata)
