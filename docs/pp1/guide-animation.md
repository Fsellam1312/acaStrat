# PP1 — Guide d'animation de la partie papier

Jalon PP1 du plan (`02-plan-de-developpement.md` §5) et du protocole de calibration (`10-protocole-calibration.md` §7) :
une partie de 6 à 8 tours, équipes humaines contre des entreprises virtuelles, décisions dans un classeur Excel,
rapports Excel. Objectif : mesurer la compréhension des règles et des rapports, la durée d'un tour, les décisions
jugées absurdes ou sans effet, le ressenti de justice et les questions posées. Journal : D29.

## 1. Avant la séance

**Poste de l'animateur** (Windows, sans réseau pendant la partie) :

```bash
# une fois : installer uv (https://docs.astral.sh/uv/), puis dans le dossier du dépôt
uv sync
uv run pytest tests/test_papier.py      # vérification rapide (≈ 1 minute)
```

**Choisir la composition.** Le scénario actuel (`scenarios/test-minimal.yaml`) compte 4 entreprises. Chaque entreprise
sans bot est une équipe humaine. Par exemple, 2 équipes humaines (F1, F4) contre 2 bots :

```bash
uv run acastrat papier preparer --scenario scenarios/test-minimal.yaml --periodes 6 --graine 7 ^
    --bots F2=volume:normal,F3=defenseur:normal --partie parties/pp1
```

Archétypes : `defenseur`, `prospecteur`, `suiveur`, `volume`, `specialiste`, `reactif` ; niveaux : `facile`,
`normal`, `expert`. Notez la graine : elle rend la partie rejouable à l'identique.

**À distribuer avant le tour 1**, pour chaque équipe F :
- `parties/pp1/rapports/F/rapport-periode-00.xlsx` : situation de départ ;
- `parties/pp1/periode-1/F.xlsx` : classeur de décisions de la période 1, prérempli ;
- le manuel (GDD, `04-game-design-document.md`, ou une fiche d'une page à préparer) et le questionnaire (`questionnaire.md`).

## 2. Déroulé d'un tour

| Étape | Qui | Durée cible |
|---|---|---|
| Lecture du rapport, discussion, décisions dans le classeur | équipes | 60 à 90 min (MBA, à partir du tour 3) ; plus aux tours 1 et 2 |
| Remise du classeur (clé USB, courriel, dossier partagé) | équipes | — |
| Dépôt des classeurs rendus dans `periode-<t>/`, **sous le même nom** (`F1.xlsx`…) | animateur | 2 min |
| `uv run acastrat papier tour --partie parties/pp1` | animateur | 10 à 30 s |
| Distribution de `rapports/F/rapport-periode-<tt>.xlsx` et de `periode-<t+1>/F.xlsx` | animateur | 2 min |

**Si la commande refuse un classeur**, rien n'est simulé : chaque erreur indique l'équipe, la feuille et la cellule
(par exemple « feuille « Cibles pub », marque F1-D-01 : la répartition totalise 90,0 % au lieu de 100 % »). Renvoyez
le classeur à l'équipe ou corrigez-le avec elle, puis relancez. Notez chaque erreur dans la grille d'observation :
c'est une mesure de la compréhension du formulaire.

**Événements et prêts.** Pour annoncer un événement ou accorder un prêt à la période t, créez
`periode-<t>/console.yaml` avant `papier tour`, par exemple :

```yaml
- {type: pret, entreprise: F4, montant: 5000000, taux: 0.08, duree: 3}
- {type: evenement, code: EV-REG, marche: dialoq, attribut: securite, seuil: 6, periode_effet: 4}
```

**Ce que l'animateur voit et les équipes ne voient pas** : `resultats/` (états complets, décomposition exacte,
raisonnement des bots dans `resultats/console/bots/`). Ne le projetez pas pendant la partie.

## 3. Règles du formulaire à rappeler au tour 1

- Les cellules blanches se saisissent, les grises informent. Un classeur rendu sans modification reconduit les décisions.
- Parts en pourcentage ; chaque répartition (cibles, médias) totalise 100 % par marque (tolérance d'arrondi : ±0,5 point,
  ramenée à 100 %).
- Prix : variation d'au plus ±30 % par période (au-delà, écrêtée) ; un prix sous le prix minimal affiché est refusé.
- Nouveau projet R&D : une ligne sur la feuille du marché, un nom jamais utilisé, des attributs dans les plages indiquées.
- Lancer une marque : projet achevé, puis ligne « lancer » du Portefeuille et lignes de la nouvelle marque
  (identifiant donné dans le Lisez-moi) dans Mix, Cibles pub, Médias et Force commerciale.
- Le dépassement de budget n'est pas refusé : le moteur coupe les dépenses dans l'ordre publié, et le rapport le dit.

## 4. Fin de partie et après la séance

- Après le dernier tour, `resultats/rapport.md` donne l'indice final et le classement.
- `uv run acastrat rejouer --manifeste parties/pp1/resultats` vérifie que la partie se rejoue à l'identique.
- Archivez tout le dossier `parties/pp1` (classeurs rendus, décisions relues `periode-<t>/F.yaml`, résultats).
- Faites remplir le questionnaire, consignez la grille d'observation, puis reportez les constats dans le rapport de
  calibration : chaque règle jugée injuste ou incomprise donne une décision du journal (correction ou explication
  dans le manuel), conformément au protocole §7.

## 5. Limites connues de cette version

- Le scénario est le scénario de test du moteur, non calibré : de nombreux paramètres sont marqués `a_calibrer` dans le
  registre (Phase 2). Certains résultats peuvent surprendre ; c'est précisément ce que PP1 doit repérer.
- En tournoi de bots, l'archétype Suiveur gagne trop souvent (82 % des parties) : l'équilibre n'est pas fait.
- Pas d'interface réseau : les classeurs circulent par fichier (Phase 3).
