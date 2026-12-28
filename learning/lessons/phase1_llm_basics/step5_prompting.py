"""
STEP 5 — Prompt engineering: the same task, asked 4 different ways.

Run:   python -m learning.lessons.phase1_llm_basics.step5_prompting

Task (a real DocuMind job): "What type of document is this?"
    -> invoice / contract / resume / policy

You will learn 4 techniques:
    1. Zero-shot        -> just ask
    2. Few-shot         -> show examples first
    3. Role + rules     -> give a role, clear rules, and a fixed output format
    4. Step-by-step     -> ask it to think first, then answer
"""

from langchain_core.messages import HumanMessage, SystemMessage

from app.llm import get_llm

llm = get_llm()

# A tricky document: it talks about money AND has an agreement, but it's really a contract.
document = """
This Agreement is made between ABC Traders and XYZ Logistics.
XYZ Logistics will deliver goods every month for 12 months.
ABC Traders will pay Rs. 50,000 per month within 30 days of each delivery.
Either party may end this Agreement with 60 days written notice.
"""

# ---------------------------------------------------------------
# 1. Zero-shot: just ask. Works, but the answer format is unpredictable.
# ---------------------------------------------------------------
prompt_1 = f"What type of document is this?\n{document}"
print("=== 1. Zero-shot ===")
print(llm.invoke(prompt_1).text, "\n")

# ---------------------------------------------------------------
# 2. Few-shot: show examples so it copies the pattern.
# ---------------------------------------------------------------
prompt_2 = f"""Classify the document as: invoice, contract, resume, or policy.

Document: "Invoice No. 4521. Amount due: Rs. 12,000. Due date: 5 March."
Type: invoice

Document: "John Smith. Skills: Python, SQL. Experience: 3 years at Infosys."
Type: resume

Document: "{document.strip()}"
Type:"""
print("=== 2. Few-shot ===")
print(llm.invoke(prompt_2).text, "\n")

# ---------------------------------------------------------------
# 3. Role + rules + output format (+ delimiters around the document).
#    The <document> tags clearly separate OUR instructions from THEIR text.
#    This also helps a little against prompt injection (Phase 10).
# ---------------------------------------------------------------
messages_3 = [
    SystemMessage(
        "You are a document classification expert at a company.\n"
        "Rules:\n"
        "- Allowed types: invoice, contract, resume, policy\n"
        "- Reply with ONLY the type, in lowercase, nothing else."
    ),
    HumanMessage(f"<document>\n{document}\n</document>"),
]
print("=== 3. Role + rules + format ===")
print(llm.invoke(messages_3).text, "\n")

# ---------------------------------------------------------------
# 4. Step-by-step ("chain of thought"): think first, then answer.
#    Helps on tricky cases, and shows WHY it decided.
# ---------------------------------------------------------------
prompt_4 = f"""Classify this document as: invoice, contract, resume, or policy.
First, list 2-3 clues you notice. Then give the final answer on the last line as:
FINAL: <type>

<document>
{document}
</document>"""
print("=== 4. Step-by-step ===")
print(llm.invoke(prompt_4).text)

# 👉 Notice: technique 3 gives a clean one-word answer that CODE can use.
#    That's why real apps (like DocuMind) use roles, rules and fixed formats.
#    In Phase 2 we'll go one step further: "structured output" (guaranteed format).
