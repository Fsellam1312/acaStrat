# ADR-001 — Moteur en bibliothèque Python pure ; serveur seule source de vérité

- **Statut** : proposé (2026-12-14), à valider avec `09-architecture.md`.

## Contexte

Le moteur doit être déterministe, testable, utilisable par le serveur, les tests, les notebooks de calibration et les tournois de bots. Il ne doit pas pouvoir être manipulé par les étudiants.

## Décision

- Le moteur (`engine/`) est une bibliothèque Python (NumPy, SciPy) de **fonctions pures**, sans entrée-sortie, sans dépendance au serveur ni à la base.
- Le serveur est l'unique source de vérité : le navigateur n'envoie que des intentions de décision, validées côté serveur. Le moteur ne s'exécute jamais dans le navigateur.

## Alternatives examinées

- **Tout en TypeScript (Node)** : un seul langage et un moteur exécutable dans le navigateur. Rejeté, car la calibration, la statistique et les tournois sont nettement plus productifs en Python, et exécuter le moteur côté client irait contre la non-manipulation.
- **Moteur couplé au serveur** (logique dans les routes) : rejeté, car il serait intestable isolément et impossible à rejouer.

## Conséquences

- Deux langages (Python, TypeScript) ; le contrat est gardé par les types générés depuis OpenAPI.
- Un test d'imports interdit toute dépendance de `engine` vers `app`.
