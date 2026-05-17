"""Graphiques réutilisables (coulage, thème sombre)."""
from __future__ import annotations

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

LAYOUT_DARK = dict(
    paper_bgcolor="rgba(30, 36, 48, 0.85)",
    plot_bgcolor="rgba(26, 32, 44, 0.6)",
    font=dict(family="DM Sans, sans-serif", color="#E2E8F0", size=12),
    title=dict(font=dict(color="#F7FAFC", size=14), x=0.02, xanchor="left"),
    showlegend=False,
    margin=dict(t=48, b=48, l=48, r=24),
    xaxis=dict(
        tickfont=dict(color="#A0AEC0"),
        title_font=dict(color="#CBD5E0"),
        gridcolor="rgba(226, 232, 240, 0.08)",
    ),
    yaxis=dict(
        tickfont=dict(color="#A0AEC0"),
        title_font=dict(color="#CBD5E0"),
        gridcolor="rgba(226, 232, 240, 0.08)",
    ),
)


def filter_famille(df: pd.DataFrame, mot_cle: str) -> pd.DataFrame:
    mask = df["nom_tache"].fillna("").astype(str).str.lower().str.contains(mot_cle.lower(), na=False)
    return df[mask].copy()


def evolution_globale_figure(
    df_famille: pd.DataFrame,
    famille: str,
    height: int = 340,
    agregation: str = "jour",
):
    """Courbe productivité moyenne — par jour ou par mois (toutes zones / niveaux)."""
    if df_famille.empty:
        return None, None

    df_plot = df_famille.copy()
    df_plot["date_enregistrement"] = pd.to_datetime(df_plot["date_enregistrement"])

    if agregation == "mois":
        df_plot["periode"] = df_plot["date_enregistrement"].dt.to_period("M").dt.to_timestamp()
        df_agg = (
            df_plot.groupby("periode", as_index=False)["productivite"]
            .mean()
            .sort_values("periode")
        )
        x_col = "periode"
        x_label = "Mois"
        titre_suffix = " — moyenne mensuelle"
        tickformat = "%m/%Y"
        dtick = None
        hover_cols = None
    elif agregation == "tous_mois":
        # Chaque enregistrement, axe X = mois, axe Y = productivité
        df_plot = df_plot.sort_values("date_enregistrement")
        df_plot["mois"] = df_plot["date_enregistrement"].dt.to_period("M").dt.to_timestamp()
        df_agg = df_plot
        x_col = "mois"
        x_label = "Mois"
        titre_suffix = " — tous les enregistrements"
        tickformat = "%m/%Y"
        dtick = "M1"
        hover_cols = ["date_enregistrement", "nom_tache", "nom_zone", "niveau"]
    else:
        df_agg = (
            df_plot.groupby("date_enregistrement", as_index=False)["productivite"]
            .mean()
            .sort_values("date_enregistrement")
        )
        x_col = "date_enregistrement"
        x_label = "Date"
        titre_suffix = ""
        tickformat = "%d/%m"
        dtick = "D1"
        hover_cols = None

    fig = px.line(
        df_agg,
        x=x_col,
        y="productivite",
        markers=True,
        title=f"Évolution globale — {famille} (zones et niveaux combinés){titre_suffix}",
        labels={x_col: x_label, "productivite": "Productivité"},
        hover_data=hover_cols,
    )
    fig.update_layout(**LAYOUT_DARK, height=height)
    fig.update_xaxes(tickformat=tickformat)
    if dtick:
        fig.update_xaxes(dtick=dtick)
    return fig, df_famille


def moyenne_h_personne_m3(df_famille: pd.DataFrame) -> float | None:
    """Indicateur h.personne/m³ pour lignes en m³ valides."""
    df_h = df_famille.copy()
    df_h["quantite_num"] = pd.to_numeric(df_h["quantite"], errors="coerce")
    df_h["effectif_num"] = pd.to_numeric(df_h["effectif"], errors="coerce")
    df_h["heures_num"] = pd.to_numeric(df_h["heures_travaillees"], errors="coerce")
    unite_norm = df_h["unite"].fillna("").astype(str).str.lower().str.replace("³", "3", regex=False)
    mask_m3 = unite_norm.isin(["m3"])
    mask_valid = (
        mask_m3
        & (df_h["quantite_num"] > 0)
        & (df_h["effectif_num"] > 0)
        & (df_h["heures_num"] > 0)
    )
    df_h = df_h[mask_valid]
    if df_h.empty:
        return None
    df_h["h_personne_par_m3"] = (df_h["effectif_num"] * df_h["heures_num"]) / df_h["quantite_num"]
    return float(df_h["h_personne_par_m3"].mean())


def coulage_dashboard_figure(df_coul: pd.DataFrame, height: int = 460):
    """
    Graphique coulage lisible : chaque enregistrement (couleur = zone),
    tendance = moyenne mensuelle. Axe X gradué par mois.
    """
    df = df_coul.copy()
    df["date_enregistrement"] = pd.to_datetime(df["date_enregistrement"])
    df = df.sort_values("date_enregistrement")
    if "niveau" not in df.columns:
        df["niveau"] = ""
    df["niveau"] = df["niveau"].fillna("").astype(str)

    df["mois"] = df["date_enregistrement"].dt.to_period("M").dt.to_timestamp()
    df_mois = (
        df.groupby("mois", as_index=False)
        .agg(productivite=("productivite", "mean"), nb=("productivite", "count"))
        .sort_values("mois")
    )

    fig = go.Figure()

    hover_tpl = (
        "<b>%{customdata[0]}</b><br>"
        "Zone : %{customdata[1]}<br>"
        "Niveau : %{customdata[2]}<br>"
        "Tâche : %{customdata[3]}<br>"
        "Qté : %{customdata[4]} %{customdata[5]}<br>"
        "Effectif : %{customdata[6]} · %{customdata[7]} h<br>"
        "Productivité : %{y:.2f}<extra></extra>"
    )

    for zone in sorted(df["nom_zone"].astype(str).unique()):
        dz = df[df["nom_zone"].astype(str) == zone]
        fig.add_trace(
            go.Scatter(
                x=dz["date_enregistrement"],
                y=dz["productivite"],
                mode="markers",
                name=str(zone),
                marker=dict(size=10, opacity=0.9, line=dict(width=1, color="rgba(255,255,255,0.35)")),
                customdata=list(
                    zip(
                        dz["date_enregistrement"].dt.strftime("%d/%m/%Y"),
                        dz["nom_zone"].astype(str),
                        dz["niveau"],
                        dz["nom_tache"].astype(str),
                        dz["quantite"].astype(str),
                        dz["unite"].astype(str),
                        dz["effectif"].astype(str),
                        dz["heures_travaillees"].astype(str),
                    )
                ),
                hovertemplate=hover_tpl,
            )
        )

    fig.add_trace(
        go.Scatter(
            x=df_mois["mois"],
            y=df_mois["productivite"],
            mode="lines+markers",
            name="Moyenne mensuelle",
            line=dict(color="#E8A090", width=3),
            marker=dict(size=11, color="#C45C3E", line=dict(width=2, color="#fff")),
            hovertemplate=(
                "Mois : %{x|%m/%Y}<br>Moyenne : %{y:.2f}<br>"
                "Nb saisies : %{customdata[0]}<extra></extra>"
            ),
            customdata=df_mois[["nb"]].values,
        )
    )

    y_min = df["productivite"].min()
    y_max = df["productivite"].max()
    y_pad = (y_max - y_min) * 0.12 if y_max > y_min else 0.5

    layout = {
        **LAYOUT_DARK,
        "height": height,
        "title": dict(
            text="Évolution globale — Coulage (tous les enregistrements)",
            font=dict(color="#F7FAFC", size=15),
            x=0.02,
            xanchor="left",
        ),
        "showlegend": True,
        "legend": dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1,
            font=dict(color="#CBD5E0", size=11),
            bgcolor="rgba(0,0,0,0)",
        ),
        "margin": dict(t=72, b=56, l=56, r=24),
        "hovermode": "closest",
    }
    fig.update_layout(**layout)
    fig.update_xaxes(
        title_text="Mois",
        tickformat="%m/%Y",
        dtick="M1",
        tickangle=-35,
        rangeslider=dict(visible=True, thickness=0.06, bgcolor="rgba(30,36,48,0.5)"),
        gridcolor="rgba(226, 232, 240, 0.12)",
    )
    fig.update_yaxes(
        title_text="Productivité",
        range=[max(0, y_min - y_pad), y_max + y_pad],
        gridcolor="rgba(226, 232, 240, 0.12)",
    )
    return fig


def coulage_dashboard_bundle(df: pd.DataFrame) -> tuple:
    """Retourne (figure, moyenne_hpm3, nb_lignes) pour le coulage."""
    df_coul = filter_famille(df, "coulage")
    if df_coul.empty:
        return None, None, 0
    fig = coulage_dashboard_figure(df_coul)
    moy = moyenne_h_personne_m3(df_coul)
    return fig, moy, len(df_coul)
