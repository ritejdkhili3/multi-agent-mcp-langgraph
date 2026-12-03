"""Interface de chat : streamlit run app/streamlit_app.py"""
import asyncio
import sys
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from agents.graph import ask  # noqa: E402

load_dotenv()
st.set_page_config(page_title="NovaRetail · Assistant multi-agents", page_icon="🤖")
st.title("🤖 Assistant commercial multi-agents")
st.caption("LangGraph · MCP · Langfuse — données fictives de l'entreprise NovaRetail")

EXEMPLES = [
    "Quelle catégorie a le plus fort taux de retour, et faut-il déclencher une revue qualité ?",
    "Le chiffre d'affaires 2025 de l'Informatique atteint-il 45 % du total, comme dans les objectifs ?",
    "Y a-t-il des ventes à des particuliers avec plus de 5 % de remise ? Est-ce conforme ?",
]

if "history" not in st.session_state:
    st.session_state.history = []

with st.sidebar:
    st.subheader("Exemples")
    for ex in EXEMPLES:
        if st.button(ex, use_container_width=True):
            st.session_state.pending = ex

for item in st.session_state.history:
    st.chat_message("user").write(item["question"])
    with st.chat_message("assistant"):
        with st.expander("Déroulé des agents"):
            st.write("\n".join(f"- {t}" for t in item["trace"]))
        st.write(item["answer"])

question = st.chat_input("Pose une question à l'équipe d'agents…") or st.session_state.pop("pending", None)
if question:
    st.chat_message("user").write(question)
    with st.chat_message("assistant"), st.spinner("Les agents travaillent…"):
        result = asyncio.run(ask(question))
        with st.expander("Déroulé des agents", expanded=True):
            st.write("\n".join(f"- {t}" for t in result["trace"]))
        st.write(result["answer"])
    st.session_state.history.append({"question": question, "trace": result["trace"], "answer": result["answer"]})
