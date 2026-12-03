from mcp_server import tools


def test_list_tables():
    assert tools.list_tables() == "clients, produits, ventes"


def test_run_sql_select():
    out = tools.run_sql("SELECT COUNT(*) AS n FROM ventes")
    assert out.splitlines() == ["n", "5000"]


def test_run_sql_refuses_writes():
    for q in ["DELETE FROM ventes", "SELECT 1; DROP TABLE ventes", "UPDATE ventes SET montant=0"]:
        assert tools.run_sql(q).startswith("Erreur")
    assert tools.run_sql("SELECT COUNT(*) FROM ventes").splitlines()[1] == "5000"  # rien n'a bougé


def test_run_sql_error_is_returned_not_raised():
    assert tools.run_sql("SELECT colonne_inexistante FROM ventes").startswith("Erreur SQL")


def test_describe_table_rejects_injection():
    assert tools.describe_table("ventes; DROP TABLE ventes").startswith("Erreur")


def test_search_docs_finds_policy():
    out = tools.search_docs("remise maximum particulier")
    assert "[politique_remises.md]" in out and "5 %" in out


def test_read_doc_blocks_path_traversal():
    assert tools.read_doc("../mcp_server/tools.py").startswith("Document introuvable")
