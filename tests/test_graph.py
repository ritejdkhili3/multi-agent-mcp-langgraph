"""Test de bout en bout SANS clé API : un faux modèle joue un scénario écrit à l'avance,
mais les outils sont les vrais outils MCP (le serveur est lancé en stdio)."""
import asyncio

from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage

from agents.graph import ask


class ScriptedLLM(GenericFakeChatModel):
    def bind_tools(self, tools, **kwargs):
        return self


def test_full_multi_agent_run_with_real_mcp_tools():
    script = iter([
        AIMessage('{"next": "data_analyst", "reason": "calculer le taux de retour par catégorie"}'),
        AIMessage("", tool_calls=[{
            "name": "run_sql", "id": "c1",
            "args": {"query": "SELECT p.categorie, ROUND(100.0*AVG(v.retourne),1) AS taux "
                              "FROM ventes v JOIN produits p ON p.id=v.produit_id GROUP BY 1 ORDER BY 2 DESC"},
        }]),
        AIMessage("Téléphonie a le taux de retour le plus élevé."),
        AIMessage('{"next": "doc_researcher", "reason": "seuil de revue qualité"}'),
        AIMessage("", tool_calls=[{"name": "search_docs", "id": "c2", "args": {"query": "taux de retour revue qualité"}}]),
        AIMessage("Seuil : 8 % [regles_retours.md]."),
        AIMessage('{"next": "writer", "reason": "infos suffisantes"}'),
        AIMessage("Réponse finale : la Téléphonie dépasse le seuil de 8 %, une revue qualité est nécessaire."),
    ])
    result = asyncio.run(ask("Quelle catégorie a le plus de retours ?", llm=ScriptedLLM(messages=script), callbacks=[]))

    assert result["answer"].startswith("Réponse finale")
    assert [f["agent"] for f in result["findings"]] == ["data_analyst", "doc_researcher"]
    assert any("run_sql" in t for t in result["trace"])
    assert any("search_docs" in t for t in result["trace"])


def test_supervisor_falls_back_to_writer_on_bad_json():
    script = iter([AIMessage("je ne sais pas"), AIMessage("Réponse prudente.")])
    result = asyncio.run(ask("?", llm=ScriptedLLM(messages=script), callbacks=[]))
    assert result["answer"] == "Réponse prudente."
    assert result["findings"] == []
