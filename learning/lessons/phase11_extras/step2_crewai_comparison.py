"""
STEP 2 — CrewAI: another way to build multi-agent apps (compare with LangGraph).

Run:   python -m learning.lessons.phase11_extras.step2_crewai_comparison
Needs: pip install -r learning/requirements.txt   (CrewAI is a lesson-only package)
Tip: if Groq says "rate limit", run with Gemini:
       LLM_PROVIDER=gemini python -m learning.lessons.phase11_extras.step2_crewai_comparison

Simple idea:
    LangGraph = YOU draw the flowchart (nodes, edges, state). Full control.
    CrewAI    = you describe a TEAM: roles ("Analyst", "Writer"), goals and tasks,
                and CrewAI runs them in order. Less code, less control.

    Like cooking:
      LangGraph = you write the exact recipe, step by step.
      CrewAI    = you hire a chef and a waiter and tell them their jobs.
"""

import os

os.environ.setdefault("CREWAI_TELEMETRY_OPT_OUT", "true")  # don't send usage data to CrewAI
os.environ.setdefault("OTEL_SDK_DISABLED", "true")

from crewai import LLM, Agent, Crew, Task  # noqa: E402  (must come after the settings above)

from app.config import DATA_DIR, settings  # noqa: E402
from app.documents import full_text, load_document  # noqa: E402

# CrewAI has its own LLM class (not LangChain's). Groq speaks the same "language" as OpenAI's API,
# so we use CrewAI's OpenAI connector and just point it at Groq's address. (Still free!)
if settings.llm_provider == "gemini":
    llm = LLM(model=f"gemini/{settings.gemini_model}", api_key=settings.google_api_key)
else:
    llm = LLM(model=settings.groq_model, provider="openai", base_url="https://api.groq.com/openai/v1",
              api_key=settings.groq_api_key, temperature=0)

contract = full_text(load_document(DATA_DIR / "samples" / "contract_xyz_logistics.pdf"))

# 1. The TEAM: each agent = a role + a goal + a backstory (personality)
analyst = Agent(
    role="Contract Analyst",
    goal="Find the risky clauses in a contract",
    backstory="You are a careful legal analyst at a small company.",
    llm=llm,
)
writer = Agent(
    role="Business Writer",
    goal="Explain contract risks to a busy manager in plain English",
    backstory="You write short, clear emails.",
    llm=llm,
)

# 2. The TASKS: what each agent must do. The writer automatically receives the analyst's output.
find_risks = Task(
    description=f"List the 3 most important risks/obligations in this contract:\n\n{contract}",
    expected_output="3 bullet points, each with the clause and why it matters",
    agent=analyst,
)
write_email = Task(
    description="Write a 5-line email to the manager summarising these risks.",
    expected_output="A short email",
    agent=writer,
)

# 3. The CREW runs the tasks in order (sequential process)
crew = Crew(agents=[analyst, writer], tasks=[find_risks, write_email])
result = crew.kickoff()
print("\n================ FINAL EMAIL ================")
print(result.raw)

# 👉 Interview answer — "LangGraph or CrewAI?"
#    CrewAI: quick prototypes of role-based teams.
#    LangGraph: production apps that need exact control, memory (checkpointers),
#    human approval (interrupt) and streaming. That's why DocuMind uses LangGraph.
