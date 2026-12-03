"""Graphe multi-agents LangGraph : un superviseur qui route entre des agents spécialisés.

    question ─► supervisor ─┬─► data_analyst  (outils MCP : SQL) ──┐
                  ▲         ├─► doc_researcher (outils MCP : docs) ─┤
                  └─────────┴──────────────────────────────────────┘
                            └─► writer ─► réponse finale
"""
import json
import operator
import re
import sys
from pathlib import Path
from typing import Annotated, TypedDict

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from langchain_core.tools import BaseTool
from langgraph.graph import END, START, StateGraph
from langchain.agents import create_agent

from agents import prompts

ROOT = Path(__file__).resolve().parent.parent
WORKERS = {
    "data_analyst": (prompts.DATA_ANALYST, {"list_tables", "describe_table", "run_sql"}),
    "doc_researcher": (prompts.DOC_RESEARCHER, {"search_docs", "read_doc"}),
}
MAX_STEPS = 6


class State(TypedDict):
    question: str
    findings: Annotated[list[dict], operator.add]  # travail de chaque agent
    trace: Annotated[list[str], operator.add]  # journal lisible (routage + appels d'outils)
    next: str
    reason: str
    steps: int
    answer: str


def _context(state: State) -> str:
    if not state["findings"]:
        return "(rien pour l'instant)"
    return "\n\n".join(f"### {f['agent']}\n{f['content']}" for f in state["findings"])


def _parse_route(text: str) -> tuple[str, str]:
    match = re.search(r"\{.*\}", text, re.S)
    try:
        data = json.loads(match.group(0)) if match else {}
    except json.JSONDecodeError:
        data = {}
    nxt = data.get("next", "writer")
    if nxt not in (*WORKERS, "writer"):
        nxt = "writer"
    return nxt, data.get("reason", "")


def build_graph(llm: BaseChatModel, tools: list[BaseTool]):
    def supervisor(state: State) -> dict:
        steps = state.get("steps", 0) + 1
        if steps > MAX_STEPS:  # garde-fou contre les boucles
            return {"next": "writer", "reason": "nombre maximal d'étapes atteint", "steps": steps,
                    "trace": ["superviseur → writer (limite d'étapes)"]}
        msg = llm.invoke([
            SystemMessage(prompts.SUPERVISOR),
            HumanMessage(f"Question : {state['question']}\n\nTravail déjà fait :\n{_context(state)}"),
        ])
        nxt, reason = _parse_route(msg.content)
        return {"next": nxt, "reason": reason, "steps": steps, "trace": [f"superviseur → {nxt} : {reason}"]}

    def make_worker(name: str):
        system, allowed = WORKERS[name]
        agent = create_agent(llm, [t for t in tools if t.name in allowed], system_prompt=system)

        async def worker(state: State) -> dict:
            task = (f"Question : {state['question']}\n\nTravail déjà fait :\n{_context(state)}"
                    f"\n\nTa tâche : {state.get('reason') or 'réponds à la partie de la question qui te concerne'}")
            result = await agent.ainvoke({"messages": [HumanMessage(task)]})
            calls = [f"{name} 🔧 {c['name']}({json.dumps(c['args'], ensure_ascii=False)})"
                     for m in result["messages"] if isinstance(m, AIMessage) for c in m.tool_calls]
            return {"findings": [{"agent": name, "content": result["messages"][-1].content}], "trace": calls}

        return worker

    def writer(state: State) -> dict:
        msg = llm.invoke([
            SystemMessage(prompts.WRITER),
            HumanMessage(f"Question : {state['question']}\n\nTravail des agents :\n{_context(state)}"),
        ])
        return {"answer": msg.content, "trace": ["writer ✍️ réponse finale"]}

    g = StateGraph(State)
    g.add_node("supervisor", supervisor)
    for name in WORKERS:
        g.add_node(name, make_worker(name))
        g.add_edge(name, "supervisor")
    g.add_node("writer", writer)
    g.add_edge(START, "supervisor")
    g.add_conditional_edges("supervisor", lambda s: s["next"], [*WORKERS, "writer"])
    g.add_edge("writer", END)
    return g.compile()


def mcp_connection() -> dict:
    return {
        "novaretail": {
            "command": sys.executable,
            "args": ["-m", "mcp_server.server"],
            "transport": "stdio",
            "cwd": str(ROOT),
        }
    }


async def load_mcp_tools() -> list[BaseTool]:
    from langchain_mcp_adapters.client import MultiServerMCPClient

    return await MultiServerMCPClient(mcp_connection()).get_tools()


async def ask(question: str, llm: BaseChatModel | None = None, callbacks: list | None = None) -> dict:
    from agents.llm import get_llm
    from agents.tracing import flush, langfuse_callbacks

    graph = build_graph(llm or get_llm(), await load_mcp_tools())
    config = {"callbacks": callbacks if callbacks is not None else langfuse_callbacks(),
              "run_name": "novaretail-multi-agent", "recursion_limit": 40}
    result = await graph.ainvoke({"question": question, "findings": [], "trace": [], "steps": 0}, config)
    flush()
    return result
