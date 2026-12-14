# ADR-003 — SQLite en mode WAL, écrivain unique

- **Statut** : proposé (2026-12-14), à valider avec `09-architecture.md`.

## Contexte

Quelques dizaines d'utilisateurs, des écritures petites et peu fréquentes (enregistrements de formulaires), un gros lot d'écritures à chaque clôture de période. Aucune administration de base de données n'est acceptable pour un enseignant.

## Décision

- SQLite en mode **WAL** (lecteurs concurrents, un écrivain), avec synchronisation sûre.
- Toutes les écritures passent par un **écrivain unique** du serveur (file d'attente asynchrone). La clôture d'une période s'écrit en une seule transaction.
- L'accès aux données est isolé dans `app/persistance`, derrière une interface, pour permettre PostgreSQL en V2 sans toucher au reste.
- Les migrations de schéma sont versionnées et appliquées au démarrage, après une sauvegarde automatique.

## Alternatives examinées

- **PostgreSQL** : robuste mais exige une installation et un service ; rejeté pour la V1.
- **Fichiers JSON** : pas de transactions ni de requêtes ; rejeté.

## Conséquences

- Capacité très supérieure au besoin (des milliers d'écritures par seconde).
- Sauvegarde par simple copie de fichier (API de sauvegarde de SQLite, cohérente même serveur démarré).
