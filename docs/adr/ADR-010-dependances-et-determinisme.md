# ADR-010 — Dépendances permissives, épinglées ; algorithmes sensibles implémentés en interne

- **Statut** : proposé (2026-12-14), à valider avec `09-architecture.md`.

## Contexte

Le produit doit être gratuit, redistribuable et déterministe. Une mise à jour de bibliothèque ne doit pas modifier silencieusement les résultats d'une partie.

## Décision

- **Licences** permissives uniquement pour ce qui est distribué : MIT, BSD, Apache 2.0, ainsi que PyInstaller (GPL avec exception pour le chargeur, qui autorise la distribution d'applications). Les outils de développement (Hypothesis, sous MPL 2.0) ne sont pas distribués.
- **Versions épinglées** avec un fichier de verrouillage (Python et Node). Toute mise à jour passe par la suite de rejeu (empreintes de référence).
- **Dépendances du moteur limitées** à NumPy et SciPy. Les algorithmes dont le résultat dépend de détails d'implémentation sont **implémentés en interne**, de façon déterministe, plutôt qu'importés d'une bibliothèque plus large qui pourrait les modifier :
  - le MDS non métrique (SMACOF) de l'étude E6 ;
  - le plan conjoint L16 ;
  - l'estimation par moindres carrés de l'analyse conjointe.
- Opérations de réduction (sommes) dans un ordre fixe ; aucun parallélisme à l'intérieur d'un calcul de période ; types float64 partout.

## Alternatives examinées

- **scikit-learn pour le MDS** : pratique, mais ajoute une dépendance lourde dont les mises à jour peuvent changer les résultats ; rejeté pour le moteur, utilisable dans les notebooks de calibration.
- **Arithmétique décimale ou en virgule fixe** : déterminisme parfait, mais lenteur incompatible avec 1 000 archétypes par segment ; rejeté.

## Conséquences

- Reproductibilité **au bit près** garantie pour une même version empaquetée (mêmes bibliothèques, même BLAS).
- Entre machines différentes, des écarts d'arrondi infimes restent possibles : la vérification utilise alors une tolérance (ADR-004). Les décisions discrètes proches d'un seuil (achèvement probabiliste d'un projet R&D) sont tirées sur une graine, pas sur une comparaison fragile.
