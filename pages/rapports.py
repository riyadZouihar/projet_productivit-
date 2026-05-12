# Page 2 : Rapports et productivité
import streamlit as st
import pandas as pd
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from database import get_enregistrements, get_enregistrement_by_id
from pdf_report import generer_rapport_pdf


def render():
    st.markdown(
        "<p class='page-title'>Rapports & productivité</p>",
        unsafe_allow_html=True,
    )

    records = get_enregistrements()
    if not records:
        st.info("Aucun enregistrement pour le moment. Utilisez la page **Saisie des données** pour en ajouter.")
        return

    # Filtres optionnels
    col_filtre, _ = st.columns([1, 2])
    with col_filtre:
        dates = sorted(set(r["date_enregistrement"] for r in records), reverse=True)
        date_filtre = st.selectbox("Filtrer par date", ["Toutes"] + dates)

    if date_filtre != "Toutes":
        records = [r for r in records if r["date_enregistrement"] == date_filtre]

    # Tableau récapitulatif
    df = pd.DataFrame([
        {
            "Date": r["date_enregistrement"],
            "Tâche": r["nom_tache"],
            "Zone": r["nom_zone"],
            "Effectif": r["effectif"],
            "Quantité": f"{r['quantite']} {r['unite']}",
            "Heures": r["heures_travaillees"],
            "Productivité": f"{r['productivite']:.2f} {r['unite_productivite']}",
            "id": r["id"],
        }
        for r in records
    ])
    colonnes_affichage = [c for c in df.columns if c != "id"]
    st.dataframe(df[colonnes_affichage], use_container_width=True, hide_index=True)

    st.markdown("---")
    st.markdown("#### Télécharger un rapport PDF")

    # Rapport par jour (toutes les tâches de la date filtrée)
    dates_distinctes = sorted({r["date_enregistrement"] for r in records}, reverse=True)
    if len(dates_distinctes) == 1:
        date_rapport = dates_distinctes[0]
        pdf_buffer = generer_rapport_pdf(records)
        st.download_button(
            "Télécharger le rapport PDF du jour",
            data=pdf_buffer.getvalue(),
            file_name=f"rapport_productivite_{date_rapport}.pdf",
            mime="application/pdf",
            type="primary",
            use_container_width=True,
        )
    else:
        st.caption("Filtrez par une date précise pour générer le rapport PDF de la journée.")
