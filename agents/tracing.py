"""Observabilité avec Langfuse : activée seulement si les clés sont présentes."""
import os


def langfuse_callbacks() -> list:
    if not (os.getenv("LANGFUSE_PUBLIC_KEY") and os.getenv("LANGFUSE_SECRET_KEY")):
        return []
    from langfuse.langchain import CallbackHandler

    # LANGFUSE_HOST (ou LANGFUSE_BASE_URL) pointe vers Langfuse Cloud ou une instance auto-hébergée.
    return [CallbackHandler()]


def flush() -> None:
    if os.getenv("LANGFUSE_PUBLIC_KEY"):
        from langfuse import get_client

        get_client().flush()
