# Suivi de productivité chantier

Application web en français (Python + Streamlit) pour enregistrer les tâches de chantier, calculer la productivité et générer des rapports PDF.

## Lancer l'application

**Avec le venv (recommandé)** — depuis le dossier du projet :

```powershell
.\.venv\Scripts\python.exe -m streamlit run App.py
```

**Sans venv** — après `pip install -r requirements.txt` :

```powershell
python -m streamlit run App.py
```

Ouvrez l’URL affichée dans le terminal (souvent http://localhost:8501).

## Erreur `ImportError: cannot import ... from 'PIL'` (Pillow)

ReportLab charge **Pillow** (`pip install pillow`). Si l’installation est incomplète (souvent sous Windows), le module natif `_imaging` manque et l’app plante au démarrage.

**À faire sur la machine de votre ami** (dans le dossier du projet, avec le même venv) :

```powershell
.\.venv\Scripts\python.exe -m pip uninstall -y pillow PIL
.\.venv\Scripts\python.exe -m pip install --upgrade pip wheel
.\.venv\Scripts\python.exe -m pip install -r requirements.txt --force-reinstall pillow
```

Ensuite relancer Streamlit. Si ça échoue encore : supprimer le dossier `.venv`, recréer l’environnement (`python -m venv .venv`), puis `pip install -r requirements.txt`.

Ne pas installer un paquet nommé **PIL** seul sur PyPI ; seul **pillow** est le bon paquet.

## Fonctionnalités

1. **Tableau de bord** — Page d'accueil : indicateurs clés, graphique des 14 derniers jours, répartition par type de travaux, dernières saisies et accès rapide aux modules.
2. **Saisie des données** — Formulaire : date, nom de la tâche, zone, effectif, quantité (avec unité : m², m, m³, etc.), heures travaillées. Calcul de la productivité = quantité / (effectif × temps), génération du rapport PDF.
3. **Rapports & productivité** — Liste des enregistrements, filtre par date, téléchargement du rapport PDF pour chaque enregistrement.
4. **Graphiques** — Visualisation de la productivité avec filtre par période : semaine, quinzaine, mois, trimestre.

## Données

Les enregistrements sont stockés dans une base SQLite locale : `productivite.db` (créée automatiquement au premier lancement).
