# ADR-005 — Sérialisation canonique des états (JSON + tableaux NumPy), sans pickle

- **Statut** : proposé (2026-12-14), à valider avec `09-architecture.md`.

## Contexte

Les états de période doivent être stockés, hachés de façon stable, exportés et réimportés sur une autre machine, sans risque de sécurité ni dépendance fragile à une version de Python.

## Décision

- Conteneur par état : une archive ZIP (bibliothèque standard) contenant :
  - un fichier `etat.json` canonique : clés triées, flottants en représentation exacte la plus courte, aucun espace superflu ;
  - un fichier `.npy` par grand tableau NumPy (float64, ordre C).
- L'empreinte est calculée sur la concaténation ordonnée des contenus, et non sur l'archive, dont les métadonnées (dates) varient.
- Le même format sert à l'export d'une session.

## Alternatives examinées

- **pickle** : rejeté, car il exécute du code au chargement (risque à l'import d'un fichier) et il est fragile d'une version à l'autre.
- **Parquet / Arrow** : performant, mais ajoute une dépendance lourde à l'exécutable pour un volume faible ; rejeté en V1.
- **JSON seul** : trop volumineux pour l'état de fidélité (archétypes × marques) ; rejeté.

## Conséquences

- Format lisible et inspectable avec des outils ordinaires.
- Un test vérifie l'aller-retour sans perte et la stabilité de l'empreinte.
