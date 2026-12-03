"""Génère une base SQLite de démonstration (données fictives de l'entreprise NovaRetail).

Usage : python -m data.seed_db
"""
import random
import sqlite3
from datetime import date, timedelta
from pathlib import Path

DB_PATH = Path(__file__).parent / "ventes.db"

REGIONS = ["Île-de-France", "Auvergne-Rhône-Alpes", "Occitanie", "Hauts-de-France", "Nouvelle-Aquitaine"]
CATEGORIES = {
    "Informatique": [("Ordinateur portable", 899), ("Écran 27 pouces", 249), ("Clavier mécanique", 89)],
    "Téléphonie": [("Smartphone", 649), ("Écouteurs sans fil", 129), ("Chargeur rapide", 29)],
    "Maison": [("Aspirateur robot", 349), ("Machine à café", 199), ("Lampe connectée", 39)],
}
SEGMENTS = ["Particulier", "PME", "Grand compte"]


def build(db_path: Path = DB_PATH, seed: int = 42) -> Path:
    rng = random.Random(seed)
    if db_path.exists():
        db_path.unlink()
    con = sqlite3.connect(db_path)
    cur = con.cursor()
    cur.executescript(
        """
        CREATE TABLE produits (id INTEGER PRIMARY KEY, nom TEXT, categorie TEXT, prix_unitaire REAL);
        CREATE TABLE clients (id INTEGER PRIMARY KEY, nom TEXT, segment TEXT, region TEXT);
        CREATE TABLE ventes (
            id INTEGER PRIMARY KEY, date TEXT, client_id INTEGER, produit_id INTEGER,
            quantite INTEGER, remise_pct REAL, montant REAL, retourne INTEGER,
            FOREIGN KEY(client_id) REFERENCES clients(id),
            FOREIGN KEY(produit_id) REFERENCES produits(id)
        );
        """
    )
    produits = []
    for cat, items in CATEGORIES.items():
        for nom, prix in items:
            produits.append((len(produits) + 1, nom, cat, prix))
    cur.executemany("INSERT INTO produits VALUES (?,?,?,?)", produits)

    clients = [(i, f"Client {i:03d}", rng.choice(SEGMENTS), rng.choice(REGIONS)) for i in range(1, 201)]
    cur.executemany("INSERT INTO clients VALUES (?,?,?,?)", clients)

    start = date(2025, 1, 1)
    ventes = []
    for i in range(1, 5001):
        d = start + timedelta(days=rng.randint(0, 699))
        client = rng.choice(clients)
        produit = rng.choice(produits)
        qte = rng.randint(1, 10 if client[2] == "Grand compte" else 3)
        remise = rng.choice([0, 0, 0, 5, 10, 15]) if client[2] != "Particulier" else rng.choice([0, 0, 5])
        montant = round(qte * produit[3] * (1 - remise / 100), 2)
        retourne = 1 if rng.random() < (0.09 if produit[2] == "Téléphonie" else 0.04) else 0
        ventes.append((i, d.isoformat(), client[0], produit[0], qte, remise, montant, retourne))
    cur.executemany("INSERT INTO ventes VALUES (?,?,?,?,?,?,?,?)", ventes)
    con.commit()
    con.close()
    return db_path


if __name__ == "__main__":
    print(f"Base créée : {build()}")
