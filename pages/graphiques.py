# Page 3 : Graphiques de productivité
import streamlit as st
import pandas as pd
import plotly.express as px
import sys
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from database import get_enregistrements, get_plage_dates


def render():
    st.markdown(
        "<p class='page-title'>Graphiques</p>",
        unsafe_allow_html=True,
    )

    records = get_enregistrements()
    if not records:
        st.info("Aucun enregistrement pour afficher des graphiques. Saisissez des données en page 1.")
        return

    # Filtre de période
    periode = st.selectbox(
        "Période",
        ["semaine", "quinzaine", "mois", "trimestre"],
        format_func=lambda x: {"semaine": "Par semaine", "quinzaine": "Par quinzaine", "mois": "Par mois", "trimestre": "Par trimestre"}[x],
    )
    date_ref = st.date_input("Date de référence (pour la période)", value=datetime.now().date())
    date_debut, date_fin = get_plage_dates(periode, datetime.combine(date_ref, datetime.min.time()))
    st.caption(f"Période affichée : du {date_debut} au {date_fin}")

    filtered = [r for r in records if date_debut <= r["date_enregistrement"] <= date_fin]
    if not filtered:
        st.warning("Aucune donnée sur cette période.")
        return

    df = pd.DataFrame(filtered)
    df["date_enregistrement"] = pd.to_datetime(df["date_enregistrement"])
    df["label"] = df["nom_tache"] + " (" + df["nom_zone"] + ")"

    # Thème sombre homogène avec l'app (fond et texte lisibles)
    layout_dark = dict(
        paper_bgcolor="rgba(30, 36, 48, 0.85)",
        plot_bgcolor="rgba(26, 32, 44, 0.6)",
        font=dict(family="DM Sans, sans-serif", color="#E2E8F0", size=12),
        title=dict(font=dict(color="#F7FAFC", size=16), x=0.02, xanchor="left"),
        showlegend=False,
        margin=dict(t=56, b=56, l=56, r=40),
        xaxis=dict(
            tickfont=dict(color="#A0AEC0"),
            title_font=dict(color="#CBD5E0"),
            gridcolor="rgba(226, 232, 240, 0.08)",
            zerolinecolor="rgba(226, 232, 240, 0.15)",
            linecolor="rgba(226, 232, 240, 0.2)",
        ),
        yaxis=dict(
            tickfont=dict(color="#A0AEC0"),
            title_font=dict(color="#CBD5E0"),
            gridcolor="rgba(226, 232, 240, 0.08)",
            zerolinecolor="rgba(226, 232, 240, 0.15)",
            linecolor="rgba(226, 232, 240, 0.2)",
        ),
    )

    # Graphique 1 : Productivité par date (barres)
    fig1 = px.bar(
        df,
        x="date_enregistrement",
        y="productivite",
        color="nom_zone",
        hover_data=["nom_tache", "effectif", "quantite", "unite", "heures_travaillees"],
        title="Productivité par jour",
        labels={"productivite": "Productivité", "date_enregistrement": "Date", "nom_zone": "Zone"},
    )
    fig1.update_layout(**layout_dark)
    fig1.update_xaxes(dtick="D1", tickformat="%d/%m")
    st.plotly_chart(fig1, use_container_width=True)

    # Graphique 2 : évolution — filtre par niveau, puis par tâche ou toutes
    st.markdown("#### Évolution de la productivité par tâche")
    df_evo = df.copy()
    df_evo["niveau_disp"] = df_evo["niveau"].fillna("").astype(str).str.strip()
    df_evo.loc[df_evo["niveau_disp"] == "", "niveau_disp"] = "(Sans niveau)"

    niveau_options = ["Tous les niveaux"] + sorted(df_evo["niveau_disp"].unique())
    vue_niveau = st.selectbox(
        "Limiter par niveau / étage",
        options=niveau_options,
        help="Choisissez un étage pour ne tracer que les tâches de ce niveau, ou « Tous les niveaux » pour tout comparer.",
    )

    if vue_niveau == "Tous les niveaux":
        df_scope = df_evo
    else:
        df_scope = df_evo[df_evo["niveau_disp"] == vue_niveau].copy()

    if df_scope.empty:
        st.warning("Aucune donnée pour ce niveau sur la période sélectionnée.")
    else:
        labels_scope = sorted(df_scope["label"].unique())
        vue_evolution = st.selectbox(
            "Puis afficher",
            options=["Toutes les tâches"] + labels_scope,
            help="« Toutes les tâches » : une courbe par tâche (et zone) dans le périmètre ci-dessus. Sinon une seule courbe jour par jour.",
        )

        df_line = df_scope.sort_values("date_enregistrement")
        if vue_evolution != "Toutes les tâches":
            df_line = df_line[df_line["label"] == vue_evolution].copy()

        df_plot = df_line.rename(columns={"niveau_disp": "Niveau"})
        titre_niveau = f" — {vue_niveau}" if vue_niveau != "Tous les niveaux" else ""

        if vue_evolution == "Toutes les tâches":
            fig2 = px.line(
                df_plot,
                x="date_enregistrement",
                y="productivite",
                color="label",
                markers=True,
                title=f"Évolution — toutes les tâches{titre_niveau} (passez la souris sur les points)",
                labels={"productivite": "Productivité", "date_enregistrement": "Date", "label": "Tâche (zone)"},
                hover_data=["Niveau", "nom_zone", "nom_tache", "effectif", "quantite", "unite", "heures_travaillees"],
            )
        else:
            fig2 = px.line(
                df_plot,
                x="date_enregistrement",
                y="productivite",
                markers=True,
                title=f"Évolution — {vue_evolution}{titre_niveau}",
                labels={"productivite": "Productivité", "date_enregistrement": "Date"},
                hover_data=["Niveau", "nom_zone", "nom_tache", "effectif", "quantite", "unite", "heures_travaillees"],
            )

        fig2.update_layout(**layout_dark)
        fig2.update_xaxes(dtick="D1", tickformat="%d/%m")
        st.plotly_chart(fig2, use_container_width=True)

    # Graphique 3 : suivi global par tâche (zones + niveaux combinés)
    st.markdown("#### Évolution globale par tâche")
    tache_globale = st.selectbox(
        "Filtrer la tâche",
        options=["Coffrage", "Coulage", "Ferraillage"],
        help="Regroupe toutes les zones et tous les niveaux pour la famille choisie.",
    )
    mot_cle = tache_globale.lower()
    mask_famille = df["nom_tache"].fillna("").astype(str).str.lower().str.contains(mot_cle, na=False)
    df_famille = df[mask_famille].copy()

    if df_famille.empty:
        st.info(f"Aucune donnée trouvée pour « {tache_globale} » sur cette période.")
    else:
        # Agrégation jour par jour sur la productivité d'origine (sans conversion).
        df_jour = (
            df_famille.groupby("date_enregistrement", as_index=False)["productivite"]
            .mean()
            .sort_values("date_enregistrement")
        )
        fig3 = px.line(
            df_jour,
            x="date_enregistrement",
            y="productivite",
            markers=True,
            title=f"Évolution globale — {tache_globale} (zones et niveaux combinés)",
            labels={
                "date_enregistrement": "Date",
                "productivite": "Productivité",
            },
        )
        fig3.update_layout(**layout_dark)
        fig3.update_xaxes(dtick="D1", tickformat="%d/%m")
        st.plotly_chart(fig3, use_container_width=True)

        # Affichage demandé en h.personne/m3 (inverse de m3/(personne.h)).
        df_h = df_famille.copy()
        df_h["quantite_num"] = pd.to_numeric(df_h["quantite"], errors="coerce")
        df_h["effectif_num"] = pd.to_numeric(df_h["effectif"], errors="coerce")
        df_h["heures_num"] = pd.to_numeric(df_h["heures_travaillees"], errors="coerce")
        unite_norm = df_h["unite"].fillna("").astype(str).str.lower().str.replace("³", "3", regex=False)
        mask_m3 = unite_norm.isin(["m3"])
        mask_valid = mask_m3 & (df_h["quantite_num"] > 0) & (df_h["effectif_num"] > 0) & (df_h["heures_num"] > 0)
        df_h = df_h[mask_valid].copy()

        if df_h.empty:
            st.caption("Moyenne h.personne/m3 indisponible : aucune ligne m3 valide dans ce filtre.")
        else:
            df_h["h_personne_par_m3"] = (df_h["effectif_num"] * df_h["heures_num"]) / df_h["quantite_num"]
            moyenne_hpm3 = df_h["h_personne_par_m3"].mean()
            st.metric("Productivité moyenne", f"{moyenne_hpm3:.2f} h.personne/m3")

    # Indicateurs résumés
    col1, col3 = st.columns(2)
    with col1:
        st.metric("Nombre d'enregistrements", len(filtered))
    with col3:
        st.metric("Période", f"{date_debut} → {date_fin}")
