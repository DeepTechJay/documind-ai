"""
mcp_server.py — share DocuMind's tools with ANY AI app, using MCP.

Simple idea:
    MCP (Model Context Protocol) = a standard "plug" for AI tools. Like USB-C:
    build the tool ONCE as an MCP server, and any MCP client can use it —
    Claude Desktop, Cursor, VS Code, or any LangChain/LangGraph agent (via langchain-mcp-adapters).

    Without MCP: every AI app needs its own custom code to use our tools.
    With MCP:    one server, works everywhere.

Run it (clients usually start it for you):
    python -m app.mcp_server

It talks over "stdio" (standard input/output): the client starts this program
and they exchange JSON messages through its input and output.
"""

from mcp.server.fastmcp import FastMCP

from app.agents import tools
from app.agents.chat_graph import ask
from app.database import init_db

mcp = FastMCP("documind", log_level="WARNING")  # WARNING = hide the noisy "Processing request" lines


@mcp.tool()
def search_documents(query: str, doc_type: str | None = None) -> str:
    """Search the text of the company's business documents (contracts, policies, resumes, invoices).
    Optionally filter by doc_type: invoice, contract, resume or policy."""
    return tools.search_documents.invoke({"query": query, "doc_type": doc_type})


@mcp.tool()
def get_database_schema() -> str:
    """Show the tables and columns of the DocuMind database (invoices, contracts, documents)."""
    return tools.get_database_schema.invoke({})


@mcp.tool()
def run_sql_query(query: str) -> str:
    """Run one read-only SQL SELECT query on the DocuMind database."""
    return tools.run_sql_query.invoke({"query": query})


@mcp.tool()
def list_documents() -> str:
    """List all documents in DocuMind with their id, name, type and status."""
    return tools.list_documents.invoke({})


@mcp.tool()
def ask_documind(question: str) -> str:
    """Ask DocuMind's full multi-agent system a question about the company's documents."""
    return ask(question, thread_id="mcp")["answer"]


if __name__ == "__main__":
    init_db()
    mcp.run()  # default transport = stdio
