# acaStrat

Simulation de stratégie marketing pour l'enseignement supérieur (Master, MBA). Des équipes dirigent chacune une entreprise d'assistants IA sur deux marchés fictifs, Dialoq et Codeq, pendant plusieurs périodes.

- **Moteur déterministe** : même scénario, mêmes décisions, même graine, même résultat. Chaque partie se rejoue et s'audite.
- **Gratuit et hors ligne** : un exécutable sur le PC de l'enseignant, les étudiants jouent dans leur navigateur sur le réseau local.
- **Aucun modèle de langage** dans le fonctionnement du produit.

## État d'avancement

La conception est dans `docs/` : analyse critique, journal des décisions, GDD, spécification mathématique M01 à M12, registre des paramètres, modèle de données, architecture, ADR.

Le développement suit les incréments de `docs/02-plan-de-developpement.md`. L'incrément **E1** (squelette du moteur) est en place : registre, scénario, graines, état immuable, grand livre, ordre d'exécution, contrôle des décisions, coupes budgétaires, budget de la période suivante, commandes `simuler` et `rejouer`.

## Démarrage rapide

```bash
uv sync
uv run pytest
uv run acastrat simuler --scenario scenarios/test-minimal.yaml --periodes 4 --graine 1 --sortie sorties/essai
uv run acastrat rejouer --manifeste sorties/essai
```

Voir `CONTRIBUTING.md` pour les règles de développement.
