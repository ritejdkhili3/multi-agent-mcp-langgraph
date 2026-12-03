"""Fonctions métier exposées par le serveur MCP (testables sans MCP)."""
import os
import re
import sqlite3
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = Path(os.getenv("DB_PATH", ROOT / "data" / "ventes.db"))
KNOWLEDGE_DIR = Path(os.getenv("KNOWLEDGE_DIR", ROOT / "knowledge"))
MAX_ROWS = 200

_FORBIDDEN = re.compile(r"\b(insert|update|delete|drop|alter|create|attach|detach|pragma|replace|vacuum)\b", re.I)


def _connect() -> sqlite3.Connection:
    if not DB_PATH.exists():
        from data.seed_db import build

        build(DB_PATH)
    # Ouverture en lecture seule : l'agent ne peut rien modifier.
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)


def list_tables() -> str:
    with _connect() as con:
        rows = con.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name").fetchall()
    return ", ".join(r[0] for r in rows)


def describe_table(table: str) -> str:
    if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", table):
        return "Erreur : nom de table invalide."
    with _connect() as con:
        cols = con.execute(f"PRAGMA table_info({table})").fetchall()
        if not cols:
            return f"Erreur : la table '{table}' n'existe pas."
        sample = con.execute(f"SELECT * FROM {table} LIMIT 3").fetchall()
    header = "\n".join(f"- {c[1]} ({c[2]})" for c in cols)
    return f"Table {table} :\n{header}\nExemples : {sample}"


def run_sql(query: str) -> str:
    q = query.strip().rstrip(";")
    if ";" in q:
        return "Erreur : une seule requête à la fois."
    if not re.match(r"^\s*(select|with)\b", q, re.I) or _FORBIDDEN.search(q):
        return "Erreur : seules les requêtes SELECT en lecture sont autorisées."
    try:
        with _connect() as con:
            cur = con.execute(q)
            cols = [d[0] for d in cur.description]
            rows = cur.fetchmany(MAX_ROWS + 1)
    except sqlite3.Error as e:
        return f"Erreur SQL : {e}"
    truncated = len(rows) > MAX_ROWS
    lines = [" | ".join(cols)] + [" | ".join(str(v) for v in r) for r in rows[:MAX_ROWS]]
    if truncated:
        lines.append(f"... (résultat tronqué à {MAX_ROWS} lignes)")
    return "\n".join(lines)


def _norm(text: str) -> list[str]:
    text = unicodedata.normalize("NFKD", text.lower())
    text = "".join(c for c in text if not unicodedata.combining(c))
    return [t for t in re.findall(r"[a-z0-9]+", text) if len(t) > 2]


def search_docs(query: str, k: int = 3) -> str:
    terms = set(_norm(query))
    scored = []
    for path in sorted(KNOWLEDGE_DIR.glob("*.md")):
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line.strip().startswith("-"):
                continue
            score = len(terms & set(_norm(line)))
            if score:
                scored.append((score, path.name, line.strip("- ").strip()))
    scored.sort(key=lambda x: -x[0])
    if not scored:
        return "Aucun passage trouvé."
    return "\n".join(f"[{name}] {text}" for _, name, text in scored[:k])


def read_doc(name: str) -> str:
    path = (KNOWLEDGE_DIR / name).resolve()
    if path.parent != KNOWLEDGE_DIR.resolve() or not path.exists():
        docs = ", ".join(p.name for p in KNOWLEDGE_DIR.glob("*.md"))
        return f"Document introuvable. Documents disponibles : {docs}"
    return path.read_text(encoding="utf-8")
