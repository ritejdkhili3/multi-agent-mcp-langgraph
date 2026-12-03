"""Usage : python -m app.cli "Quelle catégorie a le plus fort taux de retour, et est-ce conforme aux règles ?" """
import asyncio
import sys

from dotenv import load_dotenv

from agents.graph import ask


def main() -> None:
    load_dotenv()
    question = " ".join(sys.argv[1:]) or "Quel est le chiffre d'affaires 2025 par catégorie, et l'objectif Informatique est-il atteint ?"
    result = asyncio.run(ask(question))
    print("\n--- Déroulé ---")
    for line in result["trace"]:
        print(" ", line)
    print("\n--- Réponse ---\n" + result["answer"])


if __name__ == "__main__":
    main()
