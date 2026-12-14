# Contribuer à acaStrat

acaStrat est un logiciel **déterministe**. Le moteur de simulation est une bibliothèque Python pure. Il n'utilise aucun service externe et aucun modèle de langage. Les règles ci-dessous protègent cette propriété. Elles s'appliquent à toute modification.

## 1. Installer et lancer les tests

Prérequis : Python 3.12 ou plus récent, et [uv](https://docs.astral.sh/uv/).

```bash
uv sync                      # crée l'environnement et installe les dépendances
uv run pytest                # lance tous les tests
uv run acastrat simuler --scenario scenarios/test-minimal.yaml --periodes 4 --graine 1 --sortie sorties/essai
uv run acastrat rejouer --manifeste sorties/essai
```

`rejouer` recalcule la partie à partir du seul manifeste et vérifie que chaque état a la même empreinte.

## 2. Organisation du code

| Dossier | Contenu |
|---|---|
| `src/acastrat/engine/` | Moteur pur : registre, scénario, état, décisions, grand livre, modules M01 à M12, pipeline |
| `src/acastrat/engine/modules/` | Un fichier par module ; `__init__.py` porte la table des déclarations (étape, lectures, écritures) |
| `src/acastrat/outils/` | Ligne de commande (`simuler`, `rejouer`) |
| `scenarios/` | Scénarios de partie (YAML) |
| `tests/` | Tests unitaires, de propriétés (Hypothesis) et d'acceptation |
| `docs/` | Conception : GDD, fiches M01 à M12, graphe causal, registre des paramètres, modèle de données, architecture, ADR |

Le document de référence d'un module est sa fiche (`docs/06-specification-mathematique/`). Le code suit la fiche. Si le code doit s'en écarter, modifiez d'abord la fiche et notez la décision dans `docs/01-journal-grilling.md` ou dans un ADR.

## 3. Règles du moteur

### Déterminisme
- Toute source d'aléa passe par `Graines` (`engine/graines.py`) : un flux par (période, module) ou (période, bot). Les modules `random`, `time` et `datetime` sont interdits dans le moteur. Un test d'architecture le vérifie.
- Pas d'itération sur un ensemble (`set`) dont l'ordre influe sur un résultat. Triez les clés.
- Même entrée, même graine et même version empaquetée donnent le même état, à l'octet près. Entre deux plateformes, la tolérance est de 1e-9 (`08-modele-de-donnees.md` §8).

### Ordre d'exécution et propriété des données
- L'ordre canonique des étapes est celui de `05-graphe-causal.md` §2, déclaré dans `engine/modules/__init__.py`.
- Chaque sous-état a **un seul module propriétaire**, son seul écrivain (`engine/etat/sous_etats.py`).
- Un module lit, dans la période courante, uniquement les sous-états qu'il déclare lire, produits à une étape antérieure. Le pipeline refuse toute autre lecture ou écriture.
- Un module est une fonction pure `executer(contexte) -> Sortie`. Il ne modifie jamais un objet reçu. L'état est immuable.

### Paramètres
- Aucun nombre « magique » dans le code. Toute constante de modèle vient du registre `docs/07-registre-parametres.yaml`, avec sa classe (D, C, S, E, T, L), ses bornes et son statut.
- Un scénario peut surcharger les paramètres de classe S, E, T et L. Une surcharge de classe L exige une justification écrite. Les classes D et C ne se surchargent pas.

### Argent et comptabilité
- Tous les montants sont en **centimes entiers** (`engine/monnaie.py`), arrondis au pair. Une répartition au prorata utilise la méthode des plus forts restes.
- Toute dépense ou recette est une écriture du grand livre en partie double. Le compte de résultat en est dérivé, jamais calculé à part.

### Information des équipes
- Chaque champ d'état porte une étiquette de visibilité : `public`, `prive`, `exact_declare` ou `console`. Une équipe ne voit jamais un champ privé d'une autre entreprise, ni un champ `console`.
- Les bots ne lisent que l'information disponible pour leur entreprise (rapports et études achetées). Ils ne trichent pas.

## 4. Tests

- Une règle de calcul s'accompagne d'un test vérifiable à la main, avec des valeurs simples.
- Les invariants (conservation des montants, bornes, ordre des coupes) sont testés par propriétés avec Hypothesis.
- Un changement de modèle qui modifie les empreintes de référence doit être justifié dans le message de commit.

## 5. Langue et style

- Code, commentaires, messages d'erreur et documents en **français**. Les noms de variables suivent les fiches (symboles du registre).
- Messages d'erreur lisibles par un enseignant : ils désignent le champ en cause (par exemple `mix.F1-D-01.prix : doit être ≥ 0.01`).
- Une modification, un commit, avec un message qui dit ce qui change et pourquoi.

## 6. Dépendances

Le moteur n'importe que la bibliothèque standard, NumPy, SciPy et PyYAML. Les outils (`acastrat.outils`) peuvent aussi utiliser openpyxl (licence MIT) pour l'export Excel des rapports ; le moteur ne l'importe jamais. L'application en ligne (FastAPI, SQLite, interface React) est construite autour du moteur, jamais dedans. Pas de CDN, pas de service payant, pas de modèle de langage : acaStrat fonctionne hors ligne.
