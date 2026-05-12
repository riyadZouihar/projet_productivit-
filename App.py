# Suivi de productivité chantier - Application principale
import streamlit as st
from pathlib import Path

from database import init_db, get_enregistrements

# Configuration de la page
st.set_page_config(
    page_title="Productivité Chantier",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Charger les styles personnalisés
CSS_PATH = Path(__file__).parent / "assets" / "style.css"
if CSS_PATH.exists():
    with open(CSS_PATH, "r", encoding="utf-8") as f:
        st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)

# Initialiser la base de données
init_db()

# Sidebar : navigation par sections
st.sidebar.markdown("## Suivi Productivité")
st.sidebar.markdown("---")
page = st.sidebar.radio(
    "Navigation",
    ["Saisie des données", "Rapports & productivité", "Graphiques"],
    label_visibility="collapsed",
)
st.sidebar.markdown("---")

# Router vers la page choisie
if page == "Saisie des données":
    from pages import saisie
    saisie.render()
elif page == "Rapports & productivité":
    from pages import rapports
    rapports.render()
else:
    from pages import graphiques
    graphiques.render()
