"""
STEP 1 — MCP: use DocuMind's tools through the MCP "plug".

Run:   python -m learning.lessons.phase11_extras.step1_mcp_client
Needs documents loaded:   python -m scripts.load_samples

Simple idea:
    MCP (Model Context Protocol) = USB-C for AI tools.
      - MCP SERVER = the device that offers tools   -> our app/mcp_server.py
      - MCP CLIENT = the laptop that uses them       -> this script (or Claude Desktop, Cursor, VS Code...)

    The client STARTS the server as a small background program ("stdio" transport)
    and asks: "what tools do you have?". Then it hands those tools to an agent.
    The agent does not know (or care) that the tools live in another program.
"""

import asyncio
import os
import sys

from langchain.agents import create_agent
from langchain_mcp_adapters.client import MultiServerMCPClient

from app.llm import get_llm


async def main():
    # 1. Tell the client HOW to start our MCP server: "python -m app.mcp_server"
    client = MultiServerMCPClient({
        "documind": {
            "transport": "stdio",
            "command": sys.executable,         # the Python of our venv
            "args": ["-m", "app.mcp_server"],
            "env": dict(os.environ),           # pass our settings to the server program
        }
    })

    # 2. Ask the server for its tools (they become normal LangChain tools)
    tools = await client.get_tools()
    print("🔌 Tools offered by the MCP server:")
    for t in tools:
        print(f"   - {t.name}: {t.description.splitlines()[0]}")

    # 3. Give the tools to an agent, exactly like local tools
    agent = create_agent(
        get_llm(),
        tools=[t for t in tools if t.name != "ask_documind"],  # keep it simple: only the basic tools
        system_prompt="You answer questions about company documents. Use the tools. Be short.",
    )
    question = "How many invoices are unpaid, and what is the notice period in the XYZ Logistics contract?"
    print(f"\n🙋 {question}")
    result = await agent.ainvoke({"messages": [("user", question)]})

    for msg in result["messages"]:
        for call in getattr(msg, "tool_calls", []) or []:
            print(f"   🔧 agent called MCP tool: {call['name']}({call['args']})")
    print(f"\n🤖 {result['messages'][-1].text}")


asyncio.run(main())  # MCP clients are "async" (they wait for another program), so we use asyncio

# 👉 Same server, other clients: Claude Desktop / Cursor can use DocuMind by adding this to their
#    MCP config (see learning/docs/12_extras.md):
#      "documind": {"command": "<repo>/.venv/Scripts/python.exe", "args": ["-m", "app.mcp_server"],
#                   "cwd": "<repo>"}
