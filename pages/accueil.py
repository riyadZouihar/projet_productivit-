# Page d'accueil : tableau de bord
import streamlit as st
import pandas as pd
from datetime import datetime
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from database import get_enregistrements, get_plage_dates
from chart_utils import coulage_dashboard_bundle


def _go_to(page_name: str) -> None:
    st.session_state.nav_page = page_name
    st.rerun()


def render():
    st.markdown(
        """
        <div class="dashboard-hero">
          <p class="page-title">Bienvenue Kaoutar</p>
          <p class="page-subtitle">
            Le tableau de bord de votre chantier.
          </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    records = get_enregistrements()
    today = datetime.now().date()
    today_str = today.strftime("%Y-%m-%d")

    if not records:
        st.info(
            "Aucune donnée enregistrée pour le moment. Commencez par saisir une tâche "
            "depuis le module **Saisie des données**."
        )
        if st.button("Aller à la saisie", type="primary", use_container_width=False):
            _go_to("Saisie des données")
        return

    df = pd.DataFrame(records)
    df["date_enregistrement"] = pd.to_datetime(df["date_enregistrement"])
    df["date_str"] = df["date_enregistrement"].dt.strftime("%Y-%m-%d")

    date_debut_sem, date_fin_sem = get_plage_dates("semaine", datetime.combine(today, datetime.min.time()))
    mask_sem = (df["date_str"] >= date_debut_sem) & (df["date_str"] <= date_fin_sem)
    df_sem = df[mask_sem]

    mask_today = df["date_str"] == today_str
    df_today = df[mask_today]

    derniere_date = df["date_str"].max()
    prod_moyenne = df["productivite"].mean()

    # --- KPIs ---
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        st.metric("Enregistrements totaux", len(df))
    with c2:
        st.metric("Cette semaine", len(df_sem))
    with c3:
        st.metric("Aujourd'hui", len(df_today))
    with c4:
        st.metric("Productivité moyenne", f"{prod_moyenne:.2f}")

    st.markdown("---")

    # --- Graphique + synthèse ---
    col_chart, col_side = st.columns([2, 1])

    fig_coul, moy_hpm3, nb_coul = coulage_dashboard_bundle(df)

    with col_chart:
        st.markdown("#### Évolution globale — Coulage")
        
        if fig_coul is None:
            st.info("Aucune tâche de coulage enregistrée.")
        else:
            st.plotly_chart(fig_coul, use_container_width=True)
            st.caption(f"{nb_coul} enregistrement(s) coulage sur l'historique complet.")

    with col_side:
        st.markdown("#### Synthèse coulage")
        if moy_hpm3 is not None:
            st.metric("Productivité moyenne", f"{moy_hpm3:.2f} h.personne/m³")
        else:
            st.caption("Moyenne h.personne/m³ indisponible (aucune ligne coulage en m³ valide).")
        nb_zones_coul = (
            df[df["nom_tache"].fillna("").astype(str).str.lower().str.contains("coulage", na=False)][
                "nom_zone"
            ].nunique()
        )
        st.metric("Zones actives (coulage)", nb_zones_coul)
        st.metric("Dernière saisie", derniere_date or "—")
        st.caption(f"Historique global : {df['date_str'].min()} → {df['date_str'].max()}")

    st.markdown("---")



    # --- Accès rapide ---
    st.markdown("#### Accès rapide")
    q1, q2, q3 = st.columns(3)
    with q1:
        st.markdown(
            '<div class="dash-nav-card"><p class="dash-nav-title">Saisie</p>'
            '<p class="dash-nav-desc">Enregistrer une nouvelle tâche de chantier.</p></div>',
            unsafe_allow_html=True,
        )
        if st.button("Ouvrir la saisie", key="nav_saisie", use_container_width=True):
            _go_to("Saisie des données")
    with q2:
        st.markdown(
            '<div class="dash-nav-card"><p class="dash-nav-title">Rapports</p>'
            '<p class="dash-nav-desc">Consulter les données et exporter le PDF du jour.</p></div>',
            unsafe_allow_html=True,
        )
        if st.button("Voir les rapports", key="nav_rapports", use_container_width=True):
            _go_to("Rapports & productivité")
    with q3:
        st.markdown(
            '<div class="dash-nav-card"><p class="dash-nav-title">Graphiques</p>'
            '<p class="dash-nav-desc">Analyser les tendances par période, zone et niveau.</p></div>',
            unsafe_allow_html=True,
        )
        if st.button("Voir les graphiques", key="nav_graphiques", use_container_width=True):
            _go_to("Graphiques")

    st.markdown("---")

    # --- Dernières saisies ---
    st.markdown("#### Dernières saisies")
    df_recent = df.sort_values("created_at", ascending=False).head(8)
    st.dataframe(
        pd.DataFrame(
            {
                "Date": df_recent["date_str"],
                "Tâche": df_recent["nom_tache"],
                "Zone": df_recent["nom_zone"],
                "Niveau": df_recent["niveau"].fillna(""),
                "Productivité": df_recent.apply(
                    lambda r: f"{r['productivite']:.2f} {r['unite_productivite']}", axis=1
                ),
            }
        ),
        use_container_width=True,
        hide_index=True,
    )
