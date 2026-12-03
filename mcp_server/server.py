"""Serveur MCP : expose la base de ventes et la base documentaire comme outils.

Lancement autonome (stdio) : python -m mcp_server.server
N'importe quel client MCP (Claude Desktop, Cursor, ce projet...) peut s'y connecter.
"""
from mcp.server.fastmcp import FastMCP

from mcp_server import tools

mcp = FastMCP("novaretail")


@mcp.tool()
def list_tables() -> str:
    """Liste les tables de la base de ventes."""
    return tools.list_tables()


@mcp.tool()
def describe_table(table: str) -> str:
    """Donne les colonnes et quelques lignes d'exemple d'une table."""
    return tools.describe_table(table)


@mcp.tool()
def run_sql(query: str) -> str:
    """Exécute une requête SQL SELECT (lecture seule, SQLite) et renvoie le résultat."""
    return tools.run_sql(query)


@mcp.tool()
def search_docs(query: str) -> str:
    """Recherche des passages dans les documents internes (politiques, objectifs, règles)."""
    return tools.search_docs(query)


@mcp.tool()
def read_doc(name: str) -> str:
    """Lit un document interne complet à partir de son nom de fichier."""
    return tools.read_doc(name)


if __name__ == "__main__":
    mcp.run(transport="stdio")
