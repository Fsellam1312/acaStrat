# ADR-004 — Les décisions sont la source de vérité ; les états sont un cache contrôlé par empreinte

- **Statut** : proposé (2026-12-14), à valider avec `09-architecture.md`.

## Contexte

La partie doit être reproductible, auditable et corrigible (erreur de saisie, annulation d'une simulation), et permettre des rejeux contrefactuels (M09, M11).

## Décision

- La source de vérité d'une session est : scénario, versions du moteur et du registre, graine maîtresse, décisions de chaque période, actions de la console (`08-modele-de-donnees.md` §1).
- Les états de période sont enregistrés comme **cache**, chacun avec une empreinte SHA-256 de sa sérialisation canonique (ADR-005). Au rejeu, l'empreinte recalculée doit être identique.
- Décisions, actions de console, écritures comptables et audit sont en **ajout seul**.

## Alternatives examinées

- **États seuls** (instantanés modifiables) : simple, mais sans rejeu fiable ni audit ; rejeté.
- **Event sourcing complet** (chaque clic est un événement) : granularité inutile ; on retient la granularité « version de formulaire » et « jeu de décisions ».

## Conséquences

- Annulation d'une simulation et correction d'une décision possibles sans incohérence.
- Une non-reproductibilité devient un défaut détectable (empreintes différentes).
- **Garantie de reproductibilité** : à l'identique pour une **même version empaquetée** de l'application. Entre machines ou versions de bibliothèques différentes, des écarts d'arrondi en virgule flottante sont possibles. La comparaison se fait alors avec une tolérance (écart relatif ≤ 1e-9) au lieu de l'égalité des empreintes (voir ADR-010).
