"""
Module de base de données pour le suivi de productivité des chantiers.
"""
import sqlite3
from datetime import datetime
from pathlib import Path

DB_PATH = Path(__file__).parent / "productivite.db"


def get_connection():
    """Crée et retourne une connexion à la base de données."""
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row  # Accès par nom de colonne
    return conn


def init_db():
    """Initialise la base de données avec les tables nécessaires."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS enregistrements (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date_enregistrement DATE NOT NULL,
            nom_tache TEXT NOT NULL,
            nom_zone TEXT NOT NULL,
            niveau TEXT,
            effectif INTEGER NOT NULL,
            quantite REAL NOT NULL,
            unite TEXT NOT NULL,
            heures_travaillees REAL NOT NULL,
            productivite REAL NOT NULL,
            unite_productivite TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    # Ajout de la colonne niveau si la table existe déjà sans cette colonne
    try:
        cursor.execute("ALTER TABLE enregistrements ADD COLUMN niveau TEXT")
    except Exception:
        # Colonne déjà présente : on ignore l'erreur
        pass
    conn.commit()
    conn.close()


def insert_enregistrement(
    date_enregistrement: str,
    nom_tache: str,
    nom_zone: str,
    niveau: str,
    effectif: int,
    quantite: float,
    unite: str,
    heures_travaillees: float,
) -> tuple[float, str, int]:
    """
    Insère un enregistrement et calcule la productivité.
    Retourne (productivite, unite_productivite, record_id).
    """
    if effectif <= 0 or heures_travaillees <= 0:
        raise ValueError("L'effectif et les heures travaillées doivent être supérieurs à 0.")
    
    productivite = quantite / (effectif * heures_travaillees)
    unite_productivite = f"{unite}/(employé·h)"
    
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO enregistrements 
        (date_enregistrement, nom_tache, nom_zone, niveau, effectif, quantite, unite, 
         heures_travaillees, productivite, unite_productivite)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        date_enregistrement,
        nom_tache,
        nom_zone,
        niveau,
        effectif,
        quantite,
        unite,
        heures_travaillees,
        productivite,
        unite_productivite,
    ))
    conn.commit()
    record_id = cursor.lastrowid
    conn.close()
    return productivite, unite_productivite, record_id


def get_enregistrements(filtre_periode: str = None, date_debut: str = None, date_fin: str = None):
    """
    Récupère tous les enregistrements avec filtres optionnels.
    filtre_periode: 'semaine', 'quinzaine', 'mois', 'trimestre'
    """
    conn = get_connection()
    cursor = conn.cursor()
    
    query = "SELECT * FROM enregistrements ORDER BY date_enregistrement DESC, created_at DESC"
    params = []
    
    if date_debut and date_fin:
        query = """
            SELECT * FROM enregistrements 
            WHERE date_enregistrement BETWEEN ? AND ?
            ORDER BY date_enregistrement DESC, created_at DESC
        """
        params = [date_debut, date_fin]
    
    cursor.execute(query, params)
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]


def get_enregistrement_by_id(record_id: int):
    """Récupère un enregistrement par son ID."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM enregistrements WHERE id = ?", (record_id,))
    row = cursor.fetchone()
    conn.close()
    return dict(row) if row else None


def get_plage_dates(periode: str, date_reference: datetime = None) -> tuple[str, str]:
    """
    Retourne (date_debut, date_fin) au format YYYY-MM-DD pour la période donnée.
    période: 'semaine', 'quinzaine', 'mois', 'trimestre'
    date_reference: date du jour si None.
    """
    from datetime import timedelta
    ref = date_reference or datetime.now()
    ref = ref.replace(hour=0, minute=0, second=0, microsecond=0)
    if periode == "semaine":
        debut = ref - timedelta(days=ref.weekday())
        fin = debut + timedelta(days=6)
    elif periode == "quinzaine":
        import calendar
        dernier_jour = calendar.monthrange(ref.year, ref.month)[1]
        jour = ref.day
        if jour <= 15:
            debut = ref.replace(day=1)
            fin = ref.replace(day=15)
        else:
            debut = ref.replace(day=16)
            fin = ref.replace(day=dernier_jour)
    elif periode == "mois":
        debut = ref.replace(day=1)
        import calendar
        dernier_jour = calendar.monthrange(ref.year, ref.month)[1]
        fin = ref.replace(day=dernier_jour)
    elif periode == "trimestre":
        trimestre = (ref.month - 1) // 3 + 1
        mois_debut = (trimestre - 1) * 3 + 1
        debut = ref.replace(month=mois_debut, day=1)
        mois_fin = trimestre * 3
        import calendar
        dernier_jour = calendar.monthrange(ref.year, mois_fin)[1]
        fin = ref.replace(month=mois_fin, day=dernier_jour)
    else:
        debut = ref - timedelta(days=365)
        fin = ref
    return debut.strftime("%Y-%m-%d"), fin.strftime("%Y-%m-%d")
