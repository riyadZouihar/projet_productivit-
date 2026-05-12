# Page 1 : Saisie des données
import streamlit as st
from datetime import datetime, date
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from database import init_db, insert_enregistrement, get_enregistrements
from pdf_report import generer_rapport_pdf

UNITES_COURANTES = ["m²", "m", "m³", "ml", "unité", "t", "kg", "L", "pièce", "autre"]

NIVEAUX = [
    "SSOL",
    "RDC",
    "R+1",
    "R+2",
    "R+3",
    "R+4",
    "Rooftop (Lower level)",
    "Rooftop (Higher level)",
]

ZONES = [
    "Zone 1",
    "Zone 2",
    "Zone 3",
    "Zone 4",
]

TACHES_PRINCIPALES = [
    "Coffrage PH",
    "Ferraillage PH",
    "Finitions coffrage",
    "Finitions ferraillage",
    "Coulage PH",
    "Décoffrage PH",
    "Pose et coupure des câbles",
    "Finitions de la pose des câbles",
    "Traçage des câbles",
    "Injection des câbles",
    "Tirage des câbles",
    "Coffrage élévations (poteaux /voiles)",
    "Coulage élévations(poteaux/voiles)",
    "Décoffrage élévations",
    "Coffrage des poutres PH",
    "Coulage des poutres PH",
    "Décoffrage des poutres PH",
    "Coffrage d’escalier",
    "Coffrage ascenseur",
    "Pose des PTE",
    "Pose du garde corps",
    "Traçage de la maçonnerie",
    "1er rang de maçonnerie",
    "Maçonnerie",
    "Réseau sous dallage",
    "Coulage du dallage",
    "Autre tâche",
]


def render():
    init_db()
    title = "Saisie des données"
    st.markdown(
        f"<p class='page-title'>{title}</p><p class='page-subtitle'></p>",
        unsafe_allow_html=True,
    )

    with st.container():
        st.markdown("---")
        col_info, col_prod = st.columns([1, 1])

        with col_info:
            st.markdown("#### Identification")
            date_saisie = st.date_input(
                "Date de la tâche",
                value=date.today(),
                format="DD/MM/YYYY",
            )
            niveau = st.selectbox("Niveau / étage", NIVEAUX, index=0)
            nom_tache_choix = st.selectbox("Nom de la tâche", TACHES_PRINCIPALES, index=0)
            if nom_tache_choix == "Autre tâche":
                nom_tache = st.text_input("Précisez le nom de la tâche")
            else:
                nom_tache = nom_tache_choix
            nom_zone = st.selectbox("Zone", ZONES, index=0)

        with col_prod:
            st.markdown("#### Production")
            effectif = st.number_input(
                "Effectif (nombre d'employés)",
                min_value=1,
                max_value=500,
                value=5,
                step=1,
            )
            quantite = st.number_input(
                "Quantité travaillée",
                min_value=0.0,
                value=0.0,
                step=0.5,
                format="%.2f",
            )
            unite_choix = st.selectbox("Unité", UNITES_COURANTES, index=0)
            if unite_choix == "autre":
                unite_saisie = st.text_input("Précisez l'unité", placeholder="Ex. panneau, m² façade")
                unite = (unite_saisie or "unité").strip()
            else:
                unite = unite_choix
            heures_travaillees = st.number_input(
                "Heures travaillées pour cette tâche",
                min_value=0.1,
                value=8.0,
                step=0.5,
                format="%.1f",
            )

    st.markdown("---")
    col_actions = st.columns([1, 1])
    with col_actions[0]:
        save_clicked = st.button("Enregistrer la tâche", type="secondary", use_container_width=True)
    with col_actions[1]:
        generate_clicked = st.button("Générer le rapport du jour", type="primary", use_container_width=True)

    # Enregistrer une seule tâche
    if save_clicked:
        if not nom_tache or not nom_zone:
            st.error("Veuillez renseigner le nom de la tâche et de la zone.")
        elif quantite <= 0:
            st.error("La quantité doit être supérieure à 0.")
        else:
            try:
                date_str = date_saisie.strftime("%Y-%m-%d")
                productivite, unite_productivite, record_id = insert_enregistrement(
                    date_enregistrement=date_str,
                    nom_tache=nom_tache.strip(),
                    nom_zone=nom_zone.strip(),
                    niveau=niveau.strip(),
                    effectif=int(effectif),
                    quantite=float(quantite),
                    unite=unite,
                    heures_travaillees=float(heures_travaillees),
                )
                st.success(
                    f"Tâche enregistrée. Productivité : **{productivite:.2f} {unite_productivite}**"
                )
            except ValueError as e:
                st.error(str(e))

    # Générer le rapport pour toutes les tâches de la journée sélectionnée
    if generate_clicked:
        date_str = date_saisie.strftime("%Y-%m-%d")
        enregistrements_jour = get_enregistrements(date_debut=date_str, date_fin=date_str)
        if not enregistrements_jour:
            st.warning("Aucune tâche enregistrée pour cette date, le rapport ne peut pas être généré.")
        else:
            pdf_buffer = generer_rapport_pdf(enregistrements_jour)
            st.download_button(
                "Télécharger le rapport PDF du jour",
                data=pdf_buffer.getvalue(),
                file_name=f"rapport_productivite_{date_str}.pdf",
                mime="application/pdf",
                type="primary",
                use_container_width=True,
            )
