# 🤖 Assistant commercial multi-agents — LangGraph · MCP · Langfuse

![tests](https://github.com/ritejdkhili3/multi-agent-mcp-langgraph/actions/workflows/tests.yml/badge.svg)

Une équipe d'agents IA répond aux questions d'une direction commerciale en croisant **les données de ventes** (SQL) et **les documents internes** (politiques, objectifs, règles).

> *« Quelle catégorie a le plus fort taux de retour, et faut-il déclencher une revue qualité ? »*
> → l'analyste calcule les taux en SQL, le chercheur trouve le seuil dans les règles internes, le rédacteur conclut avec les sources.

Les données sont **fictives** (entreprise imaginaire *NovaRetail*), générées par `data/seed_db.py`.

---

## Architecture

```mermaid
graph TD
    Q([Question]) --> S{Superviseur}
    S -->|chiffres| DA[Agent Data Analyst]
    S -->|règles / objectifs| DR[Agent Documentaire]
    DA --> S
    DR --> S
    S -->|infos suffisantes| W[Agent Rédacteur]
    W --> R([Réponse + sources])

    DA -. outils MCP .-> M[(Serveur MCP NovaRetail)]
    DR -. outils MCP .-> M
    M --- DB[(SQLite ventes)]
    M --- K[[Documents .md]]

    S & DA & DR & W -. traces .-> L[Langfuse]
```

| Brique | Rôle dans le projet |
|---|---|
| **LangGraph** | Orchestration : un superviseur décide à chaque étape quel agent appeler, avec un garde-fou contre les boucles (6 étapes max). |
| **MCP** (Model Context Protocol) | Les outils (SQL, recherche documentaire) sont exposés par un **serveur MCP indépendant**. Il est réutilisable tel quel par Claude Desktop, Cursor ou un autre client MCP. |
| **Langfuse** | Observabilité : chaque exécution est tracée (routage, appels d'outils, tokens, latence). Activé automatiquement si les clés sont présentes. |
| **LangChain** | Agents ReAct (`create_agent`) et connecteur LLM (OpenAI, Azure OpenAI ou toute API compatible, comme Ollama). |
| **Streamlit** | Interface de chat qui affiche le déroulé des agents. |

## Sécurité des outils

Un agent qui écrit du SQL doit être encadré :
- la base est ouverte en **lecture seule** (`mode=ro`) ;
- seules les requêtes `SELECT` / `WITH` sont acceptées, **une seule** à la fois ;
- les résultats sont limités à 200 lignes ;
- les erreurs SQL sont **renvoyées à l'agent** (il peut corriger sa requête) au lieu de faire planter le graphe ;
- la lecture de documents bloque les chemins du type `../`.

Ces règles sont couvertes par des tests (`tests/test_tools.py`).

## Tests sans clé API

`tests/test_graph.py` exécute **le graphe complet** avec un faux modèle qui suit un scénario écrit à l'avance. Les **vrais outils** sont appelés via le **vrai serveur MCP** lancé en stdio. On vérifie le routage, les appels d'outils et la réponse finale sans dépenser un seul token. Les tests tournent à chaque push via GitHub Actions.

```bash
python -m pytest -q      # 9 tests
```

## Lancer le projet

```bash
git clone https://github.com/ritejdkhili3/multi-agent-mcp-langgraph.git
cd multi-agent-mcp-langgraph
pip install -r requirements.txt
cp .env.example .env            # renseigner OPENAI_API_KEY (ou Azure / Ollama)
python -m data.seed_db          # crée la base de démonstration

# En ligne de commande
python -m app.cli "Y a-t-il des ventes à des particuliers avec plus de 5 % de remise ? Est-ce conforme ?"

# Interface de chat
streamlit run app/streamlit_app.py
```

**Langfuse (optionnel)** : crée un projet sur [Langfuse Cloud](https://cloud.langfuse.com) ou une instance auto-hébergée, puis ajoute `LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY` et `LANGFUSE_HOST` dans `.env`.

**Utiliser le serveur MCP seul**, par exemple dans Claude Desktop :
```json
{ "mcpServers": { "novaretail": { "command": "python", "args": ["-m", "mcp_server.server"], "cwd": "<chemin du projet>" } } }
```

## Structure

```
├── agents/
│   ├── graph.py        # graphe LangGraph : superviseur, agents, rédacteur + connexion MCP
│   ├── prompts.py      # rôle de chaque agent
│   ├── llm.py          # choix du modèle (OpenAI / Azure / compatible OpenAI)
│   └── tracing.py      # Langfuse
├── mcp_server/
│   ├── server.py       # serveur MCP (FastMCP, stdio)
│   └── tools.py        # logique des outils (SQL sécurisé, recherche documentaire)
├── knowledge/          # documents internes fictifs
├── data/seed_db.py     # génération de la base SQLite fictive
├── app/                # CLI + interface Streamlit
└── tests/              # tests des outils + test de bout en bout du graphe
```

## Pistes d'amélioration
- Remplacer la recherche par mots-clés par un **RAG vectoriel** (Qdrant / pgvector).
- Ajouter une étape **humain dans la boucle** (`interrupt`) avant les réponses sensibles.
- Évaluer automatiquement la qualité des réponses (jeu de questions + scores dans Langfuse).

---
**Ritej Dkhili** — AI & Data Engineer · [Portfolio](https://ritejdkhili3.github.io)
