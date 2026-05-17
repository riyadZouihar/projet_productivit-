# Suivi de productivité chantier - Application principale
import streamlit as st
from pathlib import Path

from database import init_db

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

# Navigation (tableau de bord = page d'accueil par défaut)
PAGES = [
    "Tableau de bord",
    "Saisie des données",
    "Rapports & productivité",
    "Graphiques",
]

if "nav_page" not in st.session_state:
    st.session_state.nav_page = PAGES[0]

st.sidebar.markdown("## Suivi Productivité")
st.sidebar.markdown("---")
page = st.sidebar.radio(
    "Navigation",
    PAGES,
    index=PAGES.index(st.session_state.nav_page),
    label_visibility="collapsed",
)
st.session_state.nav_page = page
st.sidebar.markdown("---")

# Router vers la page choisie
if page == "Tableau de bord":
    from pages import accueil
    accueil.render()
elif page == "Saisie des données":
    from pages import saisie
    saisie.render()
elif page == "Rapports & productivité":
    from pages import rapports
    rapports.render()
else:
    from pages import graphiques
    graphiques.render()
