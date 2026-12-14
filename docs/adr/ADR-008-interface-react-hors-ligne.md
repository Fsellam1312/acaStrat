# ADR-008 — Interface React + TypeScript entièrement hors ligne

- **Statut** : proposé (2026-12-14), à valider avec `09-architecture.md`.

## Contexte

L'interface doit être riche (formulaires, tableaux de bord, cartes perceptuelles, cascades), fonctionner sans Internet, en français d'abord, et rester maintenable par des agents de développement.

## Décision

- React + TypeScript, compilés par **Vite** en fichiers statiques embarqués dans l'exécutable.
- **Tailwind** et composants accessibles **Radix** ; **ECharts** pour les graphiques ; **TanStack Query** pour la synchronisation avec l'API.
- Types de l'API générés à partir de la description OpenAPI du serveur.
- **Aucune ressource externe** : polices, icônes et cartes livrées localement ; une vérification de la compilation échoue si une URL externe apparaît dans les fichiers produits.
- Textes dans un catalogue de traduction (français en V1).

## Alternatives examinées

- **Rendu côté serveur (gabarits HTML)** : plus simple au début, mais insuffisant pour l'interactivité des tableaux de bord et des formulaires dépendants ; rejeté.
- **Vue ou Svelte** : équivalents techniques ; React est retenu pour la taille de l'écosystème de composants accessibles et de graphiques.

## Conséquences

- Chaîne de compilation Node nécessaire en développement uniquement, jamais chez l'enseignant.
