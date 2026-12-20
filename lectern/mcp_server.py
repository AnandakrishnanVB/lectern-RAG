import os
from pathlib import Path

from mcp.server.mcpserver import MCPServer

from lectern.db import connect
from lectern.search import list_documents, search

server = MCPServer("lectern")


def _connect():
    return connect(Path(os.environ["LECTERN_DATA_DIR"]))


@server.tool()
def search_notes(question: str, top_k: int = 5) -> list[dict]:
    """Search the user's indexed notes and return the passages most relevant to the question, each with its file path, page, and text. Use this whenever the user asks about their notes or documents."""
    conn = _connect()
    results = search(conn, question, top_k=top_k)
    conn.close()
    return results


@server.tool()
def list_docs() -> list[dict]:
    """List the documents the user has indexed, with their type, status, and chunk count. Use this to see what material is available."""
    conn = _connect()
    results = list_documents(conn)
    conn.close()
    return results


def run() -> None:
    server.run(transport="stdio")


if __name__ == "__main__":
    run()