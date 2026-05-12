-- À exécuter manuellement (VS Code + extension SQLite, ou sqlite3 en ligne de commande).
-- Base : productivite.db à la racine du projet.
-- Efface toutes les lignes de suivi ; la structure de la table reste.

DELETE FROM enregistrements;

-- Remet le compteur d’ID auto à 1 pour les prochains enregistrements (SQLite) :
DELETE FROM sqlite_sequence WHERE name = 'enregistrements';
