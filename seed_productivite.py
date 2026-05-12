from datetime import datetime

from database import init_db, insert_enregistrement, get_connection


RAW_DATA = """
02/03/2026;;;;Conditions météorologiques : Ensoleillé;;;;;;;;;;
Niveau;Tâches effectuées;Zone;;;;;Coefficient;;;;;;;
;;;Effectif;Quantité;Unité;Temps (h);;Ratio;;;;;;
S-SOL;;;;;;;;;;;;;;
;Maçonnerie (traçage + 1er rang);Zone 1 et 2;8;32;m2;7;;0,57;;;;;;
;Ferraillage dallage;Zone 4;5;95;m2;7;;2,71;;;;;;
RDC;;;;;;;;;;;;;;
;Décoffrage PH;Zone 3;3;22;m2;7;;1,05;;;;;;
R+1;;;;;;;;;;;;;;
;Maçonnerie;Zone 1;4;42;m2;7;;1,50;;;;;;

03/03/2026;;;;Conditions météorologiques : Nuageux;;;;;;;;;;
S-SOL;;;;;;;;;;;;;;
;Ferraillage dallage;Zone 4;6;105;m2;7;;2,50;;;;;;
RDC;;;;;;;;;;;;;;
;Injection cables PH;Zone 1 et 2;3;360;m2;7;;17,14;;;;;;
;Maçonnerie;Zone 4;24;75;m2;7;;2,23;;;;;;
R+1;;;;;;;;;;;;;;
;Maçonnerie;Zone 2;13;48;m2;7;;0,53;;;;;;

04/03/2026;;;;Conditions météorologiques : Ensoleillé;;;;;;;;;;
RDC;;;;;;;;;;;;;;
;Décoffrage PH;Zone 3;4;28;m2;7;;1,00;;;;;;
;Maçonnerie;Zone 1 et 2;26;82;m2;7;;2,26;;;;;;
R+2;;;;;;;;;;;;;;
;Coffrage PH;Zone 3;5;78;m2;7;;2,23;;;;;;
;Coffrage poutres;Zone 4;4;29;m2;7;;1,04;;;;;;

05/03/2026;;;;Conditions météorologiques : Vent;;;;;;;;;;
R+1;;;;;;;;;;;;;;
;Maçonnerie;Zone 1;5;45;m2;7;;1,29;;;;;;
R+2;;;;;;;;;;;;;;
;Décoffrage PH;Zone 1;6;100;m2;7;;2,38;;;;;;
R+3;;;;;;;;;;;;;;
;Pose cables;Zone 4;5;340;m2;7;;9,71;;;;;;

06/03/2026;;;;Conditions météorologiques : Nuageux;;;;;;;;;;
R+2;;;;;;;;;;;;;;
;Coffrage PH;Zone 3;6;90;m2;7;;2,14;;;;;;
R+3;;;;;;;;;;;;;;
;Ferraillage PH;Zone 4;11;500;m2;7;;6,49;;;;;;
;Ferraillage poutres;Zone 4;5;92;m2;7;;2,63;;;;;;

09/03/2026;;;;Conditions météorologiques : Ensoleillé;;;;;;;;;;
RDC;;;;;;;;;;;;;;
;Maçonnerie;Zone 1 et 2;25;88;m2;7;;2,01;;;;;;
R+1;;;;;;;;;;;;;;
;Maçonnerie;Zone 2;14;52;m2;7;;0,53;;;;;;
R+2;;;;;;;;;;;;;;
;Coffrage poutres;Zone 4;5;33;m2;7;;0,94;;;;;;

10/03/2026;;;;Conditions météorologiques : Nuageux;;;;;;;;;;
R+2;;;;;;;;;;;;;;
;Décoffrage PH;Zone 1;5;95;m2;7;;2,71;;;;;;
R+3;;;;;;;;;;;;;;
;Pose PTE;Zone 1;3;24;ml;7;;1,14;;;;;;
;Ferraillage PH;Zone 4;12;520;m2;7;;6,19;;;;;;

11/03/2026;;;;Conditions météorologiques : Ensoleillé;;;;;;;;;;
R+1;;;;;;;;;;;;;;
;Maçonnerie;Zone 1;6;55;m2;7;;1,31;;;;;;
R+2;;;;;;;;;;;;;;
;Coffrage PH;Zone 3;5;85;m2;7;;2,43;;;;;;
R+3;;;;;;;;;;;;;;
;Ferraillage poutres;Zone 4;6;100;m2;7;;2,38;;;;;;

12/03/2026;;;;Conditions météorologiques : Vent;;;;;;;;;;
RDC;;;;;;;;;;;;;;
;Maçonnerie;Zone 4;23;70;m2;7;;2,30;;;;;;
R+2;;;;;;;;;;;;;;
;Coffrage poutres;Zone 4;4;30;m2;7;;1,07;;;;;;
R+3;;;;;;;;;;;;;;
;Pose cables;Zone 4;5;350;m2;7;;10,00;;;;;;

13/03/2026;;;;Conditions météorologiques : Nuageux;;;;;;;;;;
R+1;;;;;;;;;;;;;;
;Maçonnerie;Zone 2;12;50;m2;7;;0,60;;;;;;
R+2;;;;;;;;;;;;;;
;Décoffrage PH;Zone 1;6;98;m2;7;;2,33;;;;;;
R+3;;;;;;;;;;;;;;
;Ferraillage PH;Zone 4;11;490;m2;7;;6,36;;;;;;

16/03/2026;;;;Conditions météorologiques : Ensoleillé;;;;;;;;;;
RDC;;;;;;;;;;;;;;
;Maçonnerie;Zone 1 et 2;24;85;m2;7;;2,03;;;;;;
R+1;;;;;;;;;;;;;;
;Maçonnerie;Zone 1;5;48;m2;7;;1,37;;;;;;
R+2;;;;;;;;;;;;;;
;Coffrage PH;Zone 3;6;92;m2;7;;2,19;;;;;;

17/03/2026;;;;Conditions météorologiques : Nuageux;;;;;;;;;;
R+2;;;;;;;;;;;;;;
;Coffrage poutres;Zone 4;5;34;m2;7;;0,97;;;;;;
R+3;;;;;;;;;;;;;;
;Pose PTE;Zone 1;3;26;ml;7;;1,24;;;;;;
;Ferraillage poutres;Zone 4;6;102;m2;7;;2,43;;;;;;

18/03/2026;;;;Conditions météorologiques : Vent;;;;;;;;;;
R+1;;;;;;;;;;;;;;
;Maçonnerie;Zone 2;13;54;m2;7;;0,59;;;;;;
R+2;;;;;;;;;;;;;;
;Décoffrage PH;Zone 1;5;90;m2;7;;2,57;;;;;;
R+3;;;;;;;;;;;;;;
;Pose cables;Zone 4;5;345;m2;7;;9,86;;;;;;

19/03/2026;;;;Conditions météorologiques : Ensoleillé;;;;;;;;;;
RDC;;;;;;;;;;;;;;
;Maçonnerie;Zone 4;22;72;m2;7;;2,14;;;;;;
R+2;;;;;;;;;;;;;;
;Coffrage PH;Zone 3;6;95;m2;7;;2,26;;;;;;
R+3;;;;;;;;;;;;;;
;Ferraillage PH;Zone 4;11;505;m2;7;;6,56;;;;;;

20/03/2026;;;;Conditions météorologiques : Nuageux;;;;;;;;;;
R+1;;;;;;;;;;;;;;
;Maçonnerie;Zone 1;5;46;m2;7;;1,31;;;;;;
R+2;;;;;;;;;;;;;;
;Coffrage poutres;Zone 4;4;28;m2;7;;1,00;;;;;;
R+3;;;;;;;;;;;;;;
;Ferraillage poutres;Zone 4;6;96;m2;7;;2,29;;;;;;
"""


def main() -> None:
    init_db()

    # Vider la table
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("DELETE FROM enregistrements")
    conn.commit()
    conn.close()

    current_date: str | None = None
    current_niveau: str | None = None

    for raw_line in RAW_DATA.splitlines():
        line = raw_line.strip()
        if not line:
            continue

        # Ligne de date + météo
        if "Conditions météorologiques" in line:
            date_str = line.split(";")[0]
            current_date = datetime.strptime(date_str, "%d/%m/%Y").strftime("%Y-%m-%d")
            continue

        # Ignorer les lignes d'entête
        if line.startswith("Niveau;") or line.startswith(";;;"):
            continue

        # Ligne de niveau (ex. \"S-SOL;;;;;;;;;;;;;;\")
        if ";" in line and not line.startswith(";"):
            current_niveau = line.split(";")[0]
            continue

        # Ligne de tâche (commence par \";\")
        if line.startswith(";") and current_date is not None:
            parts = line.split(";")
            if len(parts) < 7:
                continue
            nom_tache = parts[1].strip()
            nom_zone = parts[2].strip()
            try:
                effectif = int(parts[3])
                quantite = float(parts[4].replace(",", "."))
            except ValueError:
                continue
            unite = parts[5].strip()
            temps_str = parts[6].strip()
            try:
                heures = float(temps_str.replace(",", ".")) if temps_str else 7.0
            except ValueError:
                heures = 7.0

            insert_enregistrement(
                date_enregistrement=current_date,
                nom_tache=nom_tache,
                nom_zone=nom_zone,
                niveau=current_niveau or "",
                effectif=effectif,
                quantite=quantite,
                unite=unite,
                heures_travaillees=heures,
            )


if __name__ == "__main__":
    main()
    print("Base de données remplie avec les données de productivité.")

