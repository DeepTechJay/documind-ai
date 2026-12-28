"""
STEP 3 — Look INSIDE the specialist agents: every tool call they make.

Run:   python -m learning.lessons.phase8_multi_agent.step3_inside_an_agent
Needs documents loaded first:   python -m scripts.load_samples

In the chat graph, only each agent's FINAL answer is kept (to keep the history clean).
Here we run two agents directly and print their whole "thinking" trace:
    🔎 RAG agent: which search queries it chose (and filters)
    🔢 SQL agent: the schema it read and the SQL it WROTE ITSELF
"""

from app.agents.specialists import build_rag_agent, build_sql_agent
from app.database import init_db

init_db()


def trace(agent, question: str) -> None:
    print(f"\n{'=' * 70}\n🙋 {question}")
    result = agent.invoke({"messages": [("user", question)]})
    for msg in result["messages"][1:]:
        if getattr(msg, "tool_calls", None):
            for call in msg.tool_calls:
                print(f"🤖 calls {call['name']}({call['args']})")
        elif type(msg).__name__ == "ToolMessage":
            print(f"🔧 result: {msg.content[:250].strip()}{'...' if len(msg.content) > 250 else ''}")
        else:
            print(f"🤖 FINAL: {msg.text}")


trace(build_rag_agent(), "What happens if XYZ Logistics delivers late, and how can we end the contract?")
trace(build_sql_agent(), "Which vendors do we owe money to, and how much each? Sort by amount.")

# 👉 Notice the SQL agent: it called get_database_schema FIRST, then wrote a real SQL query
#    (with SUM / GROUP BY / ORDER BY). This is called Text-to-SQL. The run_sql_query tool only
#    allows SELECT, so the agent can never change or delete data.
