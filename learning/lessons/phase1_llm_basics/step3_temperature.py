"""
STEP 3 — Temperature: the creativity knob.

Run:   python -m learning.lessons.phase1_llm_basics.step3_temperature

You will learn:
    - temperature 0   -> focused, the same answer every time
    - temperature 1.5 -> creative, different answers each time
    - when to use which
"""

from app.config import settings
from app.llm import get_llm, split_names

prompt = "Suggest ONE creative name for an AI app that reads documents. Reply with only the name."

# We use the first BACKUP Groq model from .env (Qwen): it shows the temperature effect very clearly.
# (gpt-oss is a "reasoning" model: it thinks first, so its answers vary less.)
MODEL = split_names(settings.groq_fallback_models)[0]

for temp in [0, 1.5]:
    llm = get_llm("groq", temperature=temp, model=MODEL)
    print(f"\n=== temperature = {temp} (asked 4 times) ===")
    for i in range(4):
        print(f"  {i + 1}.", llm.invoke(prompt).text.strip())

# 👉 What you should notice:
#   temperature 0   -> the SAME name 4 times
#   temperature 1.5 -> a DIFFERENT name almost every time
#
# How it works (simple version):
#   For every next word, the LLM has a list of options with chances, e.g.
#       "Docu" 60%   "Page" 20%   "Lexi" 10%   ...
#   Temperature 0   -> always pick the top option
#   High temperature -> sometimes pick the less likely options -> variety
#
# In DocuMind:
#   extracting an invoice amount -> temperature 0 (we want facts, not creativity)
#   writing a friendly summary   -> a little higher is OK
