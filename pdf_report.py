"""
Générateur de rapports PDF pour la productivité des chantiers.
"""
from io import BytesIO
from datetime import datetime

from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

# Helvetica supporte les accents français (Latin-1)
# Pas besoin d'enregistrer de font custom pour é, è, à, etc.


def generer_rapport_pdf(records: list[dict]) -> BytesIO:
    """
    Génère un rapport PDF pour une liste d'enregistrements (tâches) d'une journée.
    Retourne un BytesIO contenant le PDF.
    """
    buffer = BytesIO()
    
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=0.5*cm,
        leftMargin=0.5*cm,
        topMargin=2*cm,
        bottomMargin=2*cm,
    )
    
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontSize=18,
        spaceAfter=6,
    )
    heading_style = ParagraphStyle(
        'CustomHeading',
        parent=styles['Heading2'],
        fontSize=12,
        spaceAfter=4,
    )
    
    if not records:
        return buffer

    elements: list = []

    # Déterminer la date du rapport (on prend la date du premier enregistrement)
    premiere_date = records[0].get("date_enregistrement", "")

    # Bandeau d'en-tête style Excel : titre, projet, date
    titre_principal = "SUIVI DE PRODUCTIVITÉ"
    nom_projet = "PROJET : BRISTOL HOTEL"
    date_affichee = (
        datetime.strptime(premiere_date, "%Y-%m-%d").strftime("%d/%m/%Y")
        if premiere_date
        else ""
    )

    header_data = [
        [titre_principal],
        [nom_projet],
        [date_affichee],
    ]

    header_table = Table(
        header_data,
        colWidths=[doc.width],
    )
    header_table.setStyle(
        TableStyle(
            [
                ("SPAN", (0, 0), (-1, 0)),
                ("SPAN", (0, 1), (-1, 1)),
                ("SPAN", (0, 2), (-1, 2)),
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2B4C7E")),
                ("BACKGROUND", (0, 1), (-1, 1), colors.HexColor("#9F8CC5")),
                ("TEXTCOLOR", (0, 0), (-1, 1), colors.white),
                ("ALIGN", (0, 0), (-1, 1), "CENTER"),
                ("VALIGN", (0, 0), (-1, 1), "MIDDLE"),
                ("FONTNAME", (0, 0), (-1, 1), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, 0), 16),
                ("FONTSIZE", (0, 1), (-1, 1), 12),
                ("BOTTOMPADDING", (0, 0), (-1, 2), 6),
                ("TOPPADDING", (0, 0), (-1, 2), 6),
                # Ligne de date : texte foncé sur fond blanc, aligné à gauche
                ("TEXTCOLOR", (0, 2), (-1, 2), colors.HexColor("#1A202C")),
                ("ALIGN", (0, 2), (-1, 2), "LEFT"),
                ("FONTNAME", (0, 2), (-1, 2), "Helvetica"),
                ("FONTSIZE", (0, 2), (-1, 2), 10),
                ("LEFTPADDING", (0, 2), (-1, 2), 4),
            ]
        )
    )
    elements.append(header_table)
    elements.append(Spacer(1, 0.5 * cm))

    # Tableau principal : une ligne par tâche
    # + lignes de section pour chaque niveau (S-SOL, RDC, R+1, R+2, etc.)

    header = [
        "Tâches effectuées",
        "Zone",
        "Effectif",
        "Quantité",
        "Unité",
        "Temps (h)",
        "Ratio",
        "Unité",
    ]

    data: list[list[str]] = [header]

    # Tri par niveau, puis par zone, puis par tâche
    records_tries = sorted(
        records,
        key=lambda r: (
            (r.get("niveau") or "").upper(),
            r.get("nom_zone", ""),
            r.get("nom_tache", ""),
        ),
    )

    niveau_courant: str | None = None

    for record in records_tries:
        niveau = (record.get("niveau") or "").strip()
        # Quand le niveau change, on insère une ligne de section
        if niveau and niveau != niveau_courant:
            data.append([niveau] + [""] * (len(header) - 1))
            niveau_courant = niveau

        productivite_val = record.get("productivite", 0)
        unite_prod = (record.get("unite_productivite", "") or "").replace("employé·h", "emp·h")
        row = [
            record.get("nom_tache", ""),
            record.get("nom_zone", ""),
            str(record.get("effectif", 0)),
            f"{record.get('quantite', 0)}",
            record.get("unite", ""),
            f"{record.get('heures_travaillees', 0)}",
            f"{productivite_val:.2f}",
            unite_prod,
        ]
        data.append(row)

    # Largeur totale disponible = largeur de page moins les marges
    total_width = doc.width
    # Ratios de largeur par colonne (somme = 1.0) adaptés pour une meilleure lisibilité
    col_ratios = [
        0.32,  # Tâches effectuées
        0.11,  # Zone
        0.07,  # Effectif
        0.09,  # Quantité
        0.07,  # Unité
        0.08,  # Temps (h)
        0.10,  # Ratio
        0.16,  # Unité ratio
    ]
    col_widths = [r * total_width for r in col_ratios]

    table = Table(data, colWidths=col_widths)

    # Style de base pour l'en-tête et le corps
    style_cmds: list[tuple] = [
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#CBD2E8")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.HexColor("#1A202C")),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, 0), 9),
        ("ALIGN", (0, 0), (-1, 0), "CENTER"),
        ("VALIGN", (0, 0), (-1, 0), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ("TEXTCOLOR", (0, 1), (-1, -1), colors.HexColor("#1A202C")),
        # Colonnes numériques (effectif, quantités, heures, ratio) centrées
        ("ALIGN", (2, 1), (6, -1), "CENTER"),
        ("ALIGN", (6, 1), (6, -1), "CENTER"),
        ("ALIGN", (7, 1), (7, -1), "CENTER"),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#A0AEC0")),
    ]

    # Appliquer un style spécial aux lignes de niveau (section)
    # et des bandes alternées sur les lignes de tâche
    for idx, row in enumerate(data[1:], start=1):
        if row[0] and all(c == "" for c in row[1:]):
            # Ligne de niveau : fusion sur toute la largeur, fond gris clair
            style_cmds.extend(
                [
                    ("SPAN", (0, idx), (-1, idx)),
                    ("BACKGROUND", (0, idx), (-1, idx), colors.HexColor("#E2E8F0")),
                    ("FONTNAME", (0, idx), (-1, idx), "Helvetica-Bold"),
                    ("ALIGN", (0, idx), (-1, idx), "LEFT"),
                ]
            )
        else:
            # Lignes de tâche : bandes alternées
            bg = colors.white if idx % 2 == 1 else colors.HexColor("#F1F5F9")
            style_cmds.append(("BACKGROUND", (0, idx), (-1, idx), bg))

    table.setStyle(TableStyle(style_cmds))
    elements.append(table)

    doc.build(elements)
    buffer.seek(0)
    return buffer
