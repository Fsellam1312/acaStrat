# Rapport de calibration v0.1 — scénario de classe

> Date : 2026-12-15. Décision associée : **D33** (`01-journal-grilling.md`).
> Protocole : `10-protocole-calibration.md`. Outils : `tools/calibration/`.
> Portée : bloc 0 (monde de la période 0) pour un premier test en classe, et un premier relevé des critères d'équilibre (§6). Les blocs 1 à 10 ne sont pas traités ici.

## 1. Point de départ : le scénario de test

Le scénario `scenarios/test-minimal.yaml` sert aux tests du moteur ; ses montants n'ont jamais été calibrés. Mesuré en reconduction (personne ne change ses décisions), il ne convient pas à une classe :

| Mesure (période 1) | test-minimal | Cible (§3.2) |
|---|---|---|
| Écart d'indice entre entreprises | 569 à 1 572 (Entreprise 3 : 2,8 fois l'Entreprise 4) | ±10 % de la moyenne |
| Marge après coût de service | 75 à 80 % | 50 à 65 % |
| Budget de la période suivante | 9 à 31 M€ (Entreprise 3 au plafond) | entre plancher et plafond |

La baisse des ventes totales en reconduction (−20 % en 8 périodes) est voulue : les besoins des segments dérivent et les alternatives gratuites progressent, si bien qu'une entreprise immobile décroche.

## 2. Départ différencié : pourquoi il est reporté

Un premier essai a construit 5 entreprises aux marques différentes, avec un ajustement automatique de la notoriété initiale pour égaliser les entreprises. En reconduction, l'objectif est atteint (indices à ±5 % de la moyenne).

**Mais l'égalité à l'arrêt ne dit rien de l'égalité en jeu.** En tournoi en rotation (chaque stratégie passe par chaque place), les places qui possèdent une marque grands comptes gagnent 50 à 62 % des parties, et les autres presque jamais. Le segment Grands comptes vaut 3 à 4 fois plus par siège que le grand public et sa population double en 8 périodes ; toute stratégie active y fait croître sa marque. Trois cartes successives ont été essayées sans faire disparaître l'avantage.

Conclusion : un départ différencié équitable se mesure en tournoi, pas en reconduction. Il demande de calibrer d'abord les blocs 1 et 2 (choix, perceptions), puis de régler les positions en tournoi. Il est reporté.

## 3. Scénario retenu : `scenarios/classe-depart-identique.yaml`

Le cahier des charges prévoit un mode « départ identique » (Q19). C'est la seule garantie d'équité exacte, et elle suffit pour un premier test en classe.

| Élément | Valeur | Raison |
|---|---|---|
| Entreprises | 5 (Entreprise 1 à 5) ; places sans équipe tenues par des bots | Q19 |
| Marques de chaque entreprise | une marque grand public (raisonnement 5, ton 7, prudence 5, mémoire 48 k, sécurité 5 ; 170 €) et une marque professionnelle (7, 4, 7, 256 k, 8 ; 430 €) | Les deux marchés principaux sont couverts ; Étudiants, Indépendants et PME sont mal servis (opportunités visibles dans les études) |
| Noms | Alba, Brio, Cala, Dune, Eko (et « Pro ») | Les équipes se distinguent dans les rapports |
| Coût du calcul cloud réservé | 1,30 € par UC (test : 0,50) | Marge après coût de service ≈ 60 % |
| Coût d'exploitation du parc | 0,26 € par UC (test : 0,10) | Même rapport parc / cloud que le scénario de test |
| Budget initial | 12 M€ par entreprise (test : 15) | Cohérent avec le budget calculé en fin de période 1 (12,6 M€) |
| Autres paramètres de marché | ceux du scénario de test | Calibrés lors des incréments E2 à E10 (élasticités, diffusion, etc.) |

### Mesures en reconduction (période 1)

| Mesure | Valeur | Cible |
|---|---|---|
| Indice | 869 pour chaque entreprise | égalité |
| Chiffre d'affaires | 118 M€ par entreprise ; marché Dialoq ≈ 590 M€, 3,0 M de sièges | — |
| Marge après coût de service | 61 % | 50 à 65 % ✔ |
| Marketing / CA | 7 % | 15 à 30 % ✘ (voir §4) |
| Budget de la période suivante | 12,6 M€ | entre 5 et 30 M€ ✔ |

La marge monte à environ 79 % en période 8 : la génération de GPU de la période 5 et la baisse annuelle du coût du calcul (7 %) font baisser les coûts, et en reconduction les prix ne bougent pas.

### Élasticité-prix mesurée

Marchés tests contrôlés (§4.1) : l'Entreprise 1 change le prix de ses deux marques, les autres reconduisent.

| Variation de prix | Effet sur les sièges (P1 → P4) | Élasticité en P1 |
|---|---|---|
| −5 % | +17 % → +20 % | −3,4 |
| +5 % | −15 % → −18 % | −3,1 |
| +10 % | −28 % → −34 % | −2,8 |
| +20 % | −47 % → −71 % | −2,4 |

C'est dans la fourchette cible (−1,5 à −3,5), dans le haut, ce qui est logique entre cinq marques identiques.

## 4. Écart assumé : la part du marketing

La cible « 15 à 30 % du CA en marketing » (§3.2) est incompatible avec la règle de budget (20 % de la contribution nette, `m08.part_budget`, valeur fixée sur Markstrat). En régime permanent, si les dépenses S égalent le budget et la marge après coût de service vaut m, alors S = 0,2 · (m · CA − S), soit S = m · CA / 6. Avec m = 0,6, S = 10 % du CA au plus, dont le marketing n'est qu'une partie. La cible du protocole est donc corrigée à **5 à 10 % du CA** tant que la règle de budget reste celle de Markstrat.

## 5. Premier relevé des critères d'équilibre (§6)

Tournoi de 200 parties de 8 périodes, bots de niveau Normal, composition en rotation, scénario de départ identique :

| Place | Victoires | Rang moyen |
|---|---:|---:|
| Entreprise 1 | 20 % | 2,91 |
| Entreprise 2 | 22 % | 2,97 |
| Entreprise 3 | 20 % | 3,08 |
| Entreprise 4 | 17 % | 3,04 |
| Entreprise 5 | 20 % | 3,00 |

**Les places sont équitables.** Les stratégies ne le sont pas :

| Archétype (Normal) | Victoires | Indice moyen |
|---|---:|---:|
| Suiveur | 42 % | 1 616 |
| Volume | 46 % | 1 611 |
| Spécialiste | 8 % | 1 101 |
| Défenseur | 4 % | 950 |
| Prospecteur | 0 % | 194 |

| Critère | Mesure | Seuil | État |
|---|---|---|---|
| C3 pas de stratégie dominante | Volume 46 %, Suiveur 42 % | ≤ 40 % | ✘ |
| C6 hiérarchie des niveaux | Expert > Normal 90 à 95 % ; Normal > Facile 88 à 100 % | 60 à 80 % | ✘ (trop raide) |
| C8 pas d'emballement | rapport premier / dernier : 13 en médiane | 1,5 à 4 | ✘ |

Diagnostic du Prospecteur : il fixe ses prix 15 à 20 % au-dessus de concurrents identiques, perd 70 % de ses ventes en trois périodes, et la règle de budget (20 % de la contribution) réduit son budget au plancher. Il ne peut plus se relever. Entre marques identiques, la concurrence se fait d'abord par les prix ; l'archétype qui mise sur l'innovation n'a pas le temps d'en recueillir les fruits.

## 6. Ce que cela implique pour le premier test en classe

- **Utiliser `classe-depart-identique.yaml`.** Toutes les équipes partent à égalité stricte ; les écarts de résultats viennent uniquement des décisions.
- **Préférer des équipes humaines à toutes les places.** Les bots servent à compléter, mais leur équilibre n'est pas calibré (§5) : un bot Suiveur ou Volume de niveau Normal ou Expert sera un adversaire fort ; un bot Prospecteur sera faible.
- **Prévenir les étudiants** qu'une erreur lourde au premier tour (prix très au-dessus du marché, budget épuisé) se rattrape difficilement : c'est la règle de budget de Markstrat.

## 7. Suite de la calibration

1. Blocs 1 et 2 (choix et perceptions) : vérifier que l'innovation et le repositionnement paient dans un horizon de 8 périodes (critères C3, C4, C10).
2. Spirale budgétaire (C8, C9) : examiner un amortisseur (par exemple un plancher de budget relatif à la moyenne de l'industrie, ou le lissage du budget sur deux périodes). C'est une décision de conception, à soumettre.
3. Hiérarchie des niveaux (C6) : rendre les bots Normal et Facile moins dominés.
4. Départ différencié : reprendre la carte du §2 une fois les blocs 1 et 2 calibrés, en la réglant sur des tournois en rotation.
5. Variantes de scénario à 4 et 6 entreprises : mettre à l'échelle la population et les paramètres de niveau industrie (dépense digitale de référence, pression publicitaire de mi-effet).
