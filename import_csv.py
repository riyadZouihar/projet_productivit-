"""
Importe deux fichiers CSV dans productivite.db.

Fichier tâches — colonnes attendues :
  date_enregistrement, nom_tache, nom_zone, niveau, quantite, unite

Fichier effectif — colonnes attendues :
  date_enregistrement, effectif

Modes d'appariement effectif ↔ tâches (même date) :

1) Effectif « par ligne » (format Bristol) : la cellule effectif contient des nombres
   séparés par | dans le même ordre que les lignes de tâches du jour.
   Ex. 7|13|5|… pour la 1ʳᵉ, 2ᵉ, 3ᵉ tâche du 2026-03-02.
   Plusieurs lignes CSV effectif pour une même date : les listes | sont concaténées
   dans l'ordre des lignes du fichier effectif.

2) Effectif unique par jour : un seul nombre (sans |) — ce nombre est appliqué à
   chaque tâche de ce jour (comportement historique).

Les lignes dont nom_tache est vide ou « effectif » (placeholder) sont ignorées.

Colonne optionnelle dans le CSV tâches : heures_travaillees (sinon --heures-defaut).

Usage :
  python import_csv.py --taches daily_reports_bristol.csv --effectif bristol_effectif.csv
  python import_csv.py --taches taches.csv --effectif effectif_jour.csv --sep ";" --heures-defaut 8
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

from database import init_db, insert_enregistrement

REQUIRED_TASK_COLS = [
    "date_enregistrement",
    "nom_tache",
    "nom_zone",
    "niveau",
    "quantite",
    "unite",
]
REQUIRED_EFF_COLS = ["date_enregistrement", "effectif"]


def _normalize_column_names(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df.columns = [str(c).strip() for c in df.columns]
    return df


def _to_iso_date(series: pd.Series) -> pd.Series:
    # format='mixed' évite les NaT erronés quand la colonne mélange formats (pandas 2.x).
    parsed = pd.to_datetime(series, dayfirst=True, errors="coerce", format="mixed")
    if parsed.isna().all():
        parsed = pd.to_datetime(series, errors="coerce", format="mixed")
    return parsed.dt.strftime("%Y-%m-%d")


def _parse_effectif_cell(val) -> list[float] | None:
    """Nombre simple ou liste séparée par |. Chaîne vide → None."""
    if val is None or (isinstance(val, float) and pd.isna(val)):
        return None
    s = str(val).strip()
    if not s:
        return None
    parts = [p.strip() for p in s.split("|")] if "|" in s else [s]
    out: list[float] = []
    for p in parts:
        if not p:
            continue
        try:
            out.append(float(p.replace(",", ".")))
        except ValueError:
            return None
    return out if out else None


def _is_task_row(row: pd.Series) -> bool:
    t = str(row.get("nom_tache", "")).strip()
    if not t:
        return False
    if t.lower() == "effectif":
        return False
    return True


def _build_effectif_lists_by_date(eff: pd.DataFrame) -> dict[str, list[float]]:
    """Pour chaque date, liste plate des effectifs (lignes CSV concaténées)."""
    out: dict[str, list[float]] = {}
    for _, row in eff.iterrows():
        d = row["date_enregistrement"]
        if pd.isna(d):
            continue
        lst = _parse_effectif_cell(row["effectif"])
        if lst is None:
            continue
        out.setdefault(str(d), []).extend(lst)
    return out


def _align_effectifs(
    effectifs: list[float],
    n_tasks: int,
    date_str: str,
) -> tuple[list[float] | None, list[str]]:
    """
    Un seul nombre (sans |) → répété pour chaque tâche du jour.
    Liste de nombres → même longueur que les tâches, ou tronquée / incomplète (avertissement).
    """
    warns: list[str] = []
    if n_tasks == 0:
        return [], warns
    if not effectifs:
        return None, warns
    if len(effectifs) == 1:
        return [effectifs[0]] * n_tasks, warns
    if len(effectifs) == n_tasks:
        return effectifs, warns
    if len(effectifs) > n_tasks:
        warns.append(
            f"{date_str} : {len(effectifs)} effectifs pour {n_tasks} tâche(s) — "
            f"les {len(effectifs) - n_tasks} derniers effectifs sont ignorés."
        )
        return effectifs[:n_tasks], warns
    warns.append(
        f"{date_str} : {len(effectifs)} effectifs pour {n_tasks} tâche(s) — "
        f"seules les {len(effectifs)} premières tâches sont importées (effectifs manquants pour la fin)."
    )
    return effectifs, warns


def main() -> int:
    parser = argparse.ArgumentParser(description="Import CSV → base productivité")
    parser.add_argument(
        "--taches",
        type=Path,
        required=True,
        help="CSV des tâches (date_enregistrement, nom_tache, nom_zone, niveau, quantite, unite)",
    )
    parser.add_argument(
        "--effectif",
        type=Path,
        required=True,
        help="CSV effectif (date_enregistrement, effectif : nombre ou n1|n2|n3…)",
    )
    parser.add_argument(
        "--sep",
        type=str,
        default=",",
        help="Séparateur CSV (défaut ,). Utilisez ; pour Excel français.",
    )
    parser.add_argument(
        "--heures-defaut",
        type=float,
        default=7.0,
        help="Heures travaillées si absentes du CSV tâches (défaut 7.0)",
    )
    parser.add_argument(
        "--encoding",
        type=str,
        default="utf-8-sig",
        help="Encodage des fichiers (défaut utf-8-sig pour BOM Excel)",
    )
    args = parser.parse_args()

    if not args.taches.is_file():
        print(f"Fichier introuvable : {args.taches}", file=sys.stderr)
        return 1
    if not args.effectif.is_file():
        print(f"Fichier introuvable : {args.effectif}", file=sys.stderr)
        return 1

    tasks = _normalize_column_names(
        pd.read_csv(args.taches, sep=args.sep, encoding=args.encoding)
    )
    eff = _normalize_column_names(
        pd.read_csv(args.effectif, sep=args.sep, encoding=args.encoding)
    )

    missing_t = [c for c in REQUIRED_TASK_COLS if c not in tasks.columns]
    if missing_t:
        print(f"CSV tâches : colonnes manquantes {missing_t}", file=sys.stderr)
        return 1
    missing_e = [c for c in REQUIRED_EFF_COLS if c not in eff.columns]
    if missing_e:
        print(f"CSV effectif : colonnes manquantes {missing_e}", file=sys.stderr)
        return 1

    tasks["date_enregistrement"] = _to_iso_date(tasks["date_enregistrement"])
    eff["date_enregistrement"] = _to_iso_date(eff["date_enregistrement"])

    if tasks["date_enregistrement"].isna().any():
        bad = tasks.loc[tasks["date_enregistrement"].isna()]
        print(
            f"Attention : {len(bad)} ligne(s) avec date invalide dans le CSV tâches (ignorées).",
            file=sys.stderr,
        )
        tasks = tasks.dropna(subset=["date_enregistrement"])

    if eff["date_enregistrement"].isna().any():
        bad_e = eff.loc[eff["date_enregistrement"].isna()]
        print(
            f"Attention : {len(bad_e)} ligne(s) avec date invalide dans le CSV effectif (ignorées).",
            file=sys.stderr,
        )
        eff = eff.dropna(subset=["date_enregistrement"])

    eff_by_date = _build_effectif_lists_by_date(eff)

    tasks = tasks[tasks.apply(_is_task_row, axis=1)].copy()

    tasks["quantite"] = pd.to_numeric(
        tasks["quantite"].astype(str).str.replace(",", ".", regex=False),
        errors="coerce",
    ).fillna(0.0)

    if "heures_travaillees" in tasks.columns:
        tasks["heures_travaillees"] = pd.to_numeric(
            tasks["heures_travaillees"].astype(str).str.replace(",", ".", regex=False),
            errors="coerce",
        )
    else:
        tasks["heures_travaillees"] = args.heures_defaut

    init_db()

    ok = 0
    skipped = 0
    errors: list[str] = []
    align_warns: list[str] = []

    dates_order: list[str] = []
    seen_d: set[str] = set()
    for _, row in tasks.iterrows():
        d = row["date_enregistrement"]
        if d not in seen_d:
            seen_d.add(d)
            dates_order.append(d)

    for d in dates_order:
        day = tasks[tasks["date_enregistrement"] == d]
        n = len(day)
        if n == 0:
            continue

        raw_eff = eff_by_date.get(d, [])
        aligned, warns = _align_effectifs(raw_eff, n, d)
        align_warns.extend(warns)

        if aligned is None:
            skipped += n
            errors.append(f"{d} : aucun effectif (ou cellule vide) pour {n} tâche(s).")
            continue

        n_pair = len(aligned)
        if n_pair < n:
            skipped += n - n_pair

        for (_, row), effectif_val in zip(day.iterrows(), aligned):
            eff_int = int(round(float(effectif_val)))
            h = row["heures_travaillees"]
            if pd.isna(h):
                h = args.heures_defaut
            h = float(h)

            q = float(row["quantite"])
            niveau = "" if pd.isna(row["niveau"]) else str(row["niveau"]).strip()
            nom_zone = "" if pd.isna(row["nom_zone"]) else str(row["nom_zone"]).strip()
            unite = str(row["unite"]).strip() if not pd.isna(row["unite"]) else "-"
            if not unite:
                unite = "-"

            try:
                insert_enregistrement(
                    date_enregistrement=d,
                    nom_tache=str(row["nom_tache"]).strip(),
                    nom_zone=nom_zone,
                    niveau=niveau,
                    effectif=eff_int,
                    quantite=q,
                    unite=unite,
                    heures_travaillees=h,
                )
                ok += 1
            except ValueError as e:
                skipped += 1
                errors.append(f"{d} — {row.get('nom_tache', '')!r} : {e}")

    for w in align_warns:
        print(w, file=sys.stderr)

    print(f"Import terminé : {ok} enregistrement(s) inséré(s), {skipped} ligne(s) ignorée(s).")
    if errors:
        print("Détails :", file=sys.stderr)
        for msg in errors[:80]:
            print(f"  - {msg}", file=sys.stderr)
        if len(errors) > 80:
            print(f"  ... et {len(errors) - 80} autre(s) message(s).", file=sys.stderr)

    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
