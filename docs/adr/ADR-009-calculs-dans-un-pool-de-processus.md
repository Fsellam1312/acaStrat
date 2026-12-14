# ADR-009 — Calculs lourds dans un pool de processus

- **Statut** : proposé (2026-12-14), à valider avec `09-architecture.md`.

## Contexte

Une simulation de période, la décomposition causale (jusqu'à environ 700 rejeux) et les décisions des bots experts sont gourmandes en calcul. Exécutées dans la boucle du serveur, elles bloqueraient l'interface de toute la classe.

## Décision

- Les calculs lourds s'exécutent dans un **`ProcessPoolExecutor`** (démarrage « spawn », compatible Windows), dimensionné au nombre de cœurs moins un.
- Les entrées et sorties des travaux sont sérialisées dans le format canonique (ADR-005) : un travail est rejouable et testable isolément.
- Les rejeux de la décomposition sont répartis sur les cœurs. Les tournois (`tools/`) utilisent le même mécanisme hors serveur.

## Alternatives examinées

- **Fils d'exécution (threads)** : limités par le verrou global de Python pour le code non vectorisé ; rejeté.
- **File de tâches externe (Celery, Redis)** : service supplémentaire ; disproportionné pour un poste unique.

## Conséquences

- Le serveur reste réactif pendant les calculs.
- Coût de démarrage des processus (quelques secondes sous Windows) : le pool est créé au lancement et conservé.
