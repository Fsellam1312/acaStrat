# ADR-006 — Codes d'équipe, cookies signés, console limitée au poste local

- **Statut** : proposé (2026-12-14), à valider avec `09-architecture.md`.

## Contexte

En classe, sur un réseau local sans HTTPS possible, il faut une authentification simple pour les étudiants, sans compte nominatif (RGPD), qui empêche toutefois d'accéder aux données d'une autre équipe ou à la console.

## Décision

- **Étudiants** : code de session + **code d'équipe** aléatoire (8 caractères, alphabet sans ambiguïté) + pseudonyme. Le serveur délivre un jeton signé (HMAC) dans un cookie `HttpOnly`, `SameSite=Strict`, lié à la session et à l'entreprise. Les tentatives sont limitées ; les codes sont renouvelables depuis la console.
- **Enseignant** : mot de passe (haché avec un algorithme lent). La console n'est **accessible que depuis 127.0.0.1** par défaut ; l'ouverture au réseau est une option explicite, signalée en permanence.
- Les écritures exigent un en-tête personnalisé (protection contre les requêtes intersites).

## Alternatives examinées

- **Comptes étudiants nominatifs** : contraire au principe de données minimales ; inutile en classe. Rejeté pour la V1.
- **HTTPS avec certificat autosigné** : avertissements de navigateur anxiogènes sur chaque appareil ; rejeté.

## Conséquences

- Pas de données sensibles en transit ; l'absence de HTTPS est acceptée.
- En V2 (Internet), la brique est remplacée par des comptes enseignants et des invitations, derrière HTTPS.
