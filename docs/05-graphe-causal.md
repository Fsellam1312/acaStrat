# 05 — Graphe causal du moteur

> Statut : **v0.1, à valider** (2026-12-14).
> Rôle : vue d'ensemble de **toutes les dépendances** entre les fiches M01 à M12, avec l'**ordre canonique** d'exécution d'une période, le **propriétaire unique** de chaque variable d'état et les **boucles de rétroaction** entre périodes, chacune avec son retard et sa borne.
> En cas de divergence, ce document fait foi pour l'ordre et les dépendances. Les fiches font foi pour les équations.
> Règle structurante : **T6**. Il n'y a aucune rétroaction à l'intérieur d'une période : le graphe d'une période est **acyclique**, et toute boucle passe par t+1.

## 1. Comment lire ce document

- **Nœud** : une fiche, ou une demi-fiche quand elle s'exécute en deux temps (M06a/M06b, M07a/M07b, M08a/M08b).
- **Arc intra-période** (→) : une sortie de t utilisée en t, toujours vers une étape ultérieure.
- **Arc inter-période** (⇢) : une sortie de t utilisée en t+1, par l'intermédiaire de l'**état**.
- **Décisions** : elles sont toutes connues à l'étape 0. Toute fiche peut les lire directement : ce ne sont pas des arcs entre fiches.

## 2. Ordre canonique d'une période

| Étape | Nœud | Fait | Lit (période t) | Lit (état de t−1) |
|---|---|---|---|---|
| 0 | **M08a** + validateurs (M04, M06, GDD §7) | Validation des décisions ; écrêtage des prix à ±30 % et anti-dumping (avec le coût unitaire estimé publié en t−1) ; plafond de 5 marques ; **coupes budgétaires** | décisions | budget B_t, coût unitaire estimé (M07) |
| 1 | **M10** | Indexation, dérive des idéaux et des importances, prix de référence, prix du calcul, événements, règles réglementaires actives | scénario, événements programmés | parts, prix payés, perceptions, pressions publicitaires |
| 2 | **M05** | Population M_{s,t}, éveil A (Codeq), potentiel P, attrait du gratuit V0 | M10 | ventes et usage par segment (M01), M^eff (M03), initiatives communautaires |
| 3 | **M06a** | Opérations de portefeuille (maintenir, modifier, lancer, retirer) ; marques actives et leur projet de base ; **statut de conformité** | décisions, M10 (seuils) | projets achevés |
| 4 | **M02** | Ancre objective, perception de base, décalage publicitaire, perception q, écart de promesse G, axes de carte | M06a, M10 (idéaux), décisions publicitaires de toutes les marques | B, Δ, notoriété moyenne ā (M03) |
| 5 | **M03** | Expositions, adstock, notoriété a, activation Act, pression G_b, M^eff, initiatives | M05 (M_{s,t}), M10 (coûts indexés), décisions | notoriété, stocks d'adstock, usage U (plancher), dépense digitale de l'industrie (congestion) |
| 6 | **M04** | Couverture par canal, prix nets | M03 (G_b), M10 (coûts indexés), décisions | couverture, ventes (pull), marges, part du direct, effectifs |
| 7 | **M07a** | Intensité de calcul, allocation du parc, réservation cloud, plafond K_b = 1,2 · Pl_b | M06a (I⁰, x_sec), M10 (prix du calcul), décisions | parc par génération, cumul d'expérience, CA de la division (plafond d'investissement) |
| 8 | **M01** | Considération, utilités, choix, rationnement, second choix, ventes S, ventes perdues L, demande D | M05, M06a (conformité), M02, M03, M04, M07a, M10 | état de fidélité H, écart de promesse G (M02) |
| 9 | **M07b** | Sièges servis, usage, facturation cloud, coûts de service, capacité inutilisée, amortissements, charge de capital ; livraison du parc pour t+1 | M01 | parc |
| 10 | **M06b** | Dépenses R&D, achèvement des projets (certain, probabiliste ou échec), études de faisabilité | décisions, M10 (inflation) | dépenses cumulées des projets |
| 11 | **M08b** | Grand livre, compte de résultat, amendes, budget de t+1, prêts, indice | M01, M04, M06a, M06b, M07b, M10, commandes d'études | grand livre, prêts |
| 12 | **M09** | Études commandées et syndiquées ; expérimentations E12 et E13 en rejeu pur | tout l'état de t (lecture seule), M08b (benchmark) | études passées (tableaux d'évolution) |
| 13 | **M11** | Rapports, décomposition causale (rejeux purs), analyse des écarts, coach, journal | tout (lecture seule) | rapports passés |
| 14 | **M12** | Décisions des bots pour t+1, pendant la fenêtre de décision | 𝓘_{f,t} uniquement (rapports et études) | croyances du bot |

**Modifications par rapport aux positions écrites initialement dans les fiches** (corrigées dans les fiches) :
1. **M05 passe de l'étape 6 à l'étape 2.** M03 utilise la population de l'année M_{s,t} pour calculer la pression par habitant. M05 ne dépend que de M10 et de l'état de t−1 : il peut donc s'exécuter juste après M10.
2. **Le statut de conformité** est calculé par M06a (étape 3), après les opérations de portefeuille, et lu par M01 (exclusion) et M08b (amende). Une modification de mise en conformité décidée pour t prend donc effet en t. M10 ne fait que publier les règles. L'arc « M06 → M10 » de la fiche M06 était à contresens de l'ordre d'exécution.
3. **La part de voix de M02** est calculée sur les budgets média **décidés** M_b de toutes les marques, et non sur M^eff (sortie de M03, qui s'exécute après M02). M^eff ne sert qu'à M05, en t+1.
4. **L'initiative « Communauté développeurs »** contribue à l'éveil de Codeq **en t+1**, comme M^eff, puisque M05 s'exécute avant M03.
5. **M08b** facture les études à partir des **commandes** (décisions), sans attendre M09 qui s'exécute après lui.

## 3. Graphe intra-période (acyclique)

```mermaid
flowchart LR
  DEC[/"Décisions t<br/>(étape 0 : validées, coupées)"/]
  ST[("État t−1")]
  M10["1 · M10<br/>environnement"]
  M05["2 · M05<br/>demande de catégorie"]
  M06a["3 · M06a<br/>portefeuille, conformité"]
  M02["4 · M02<br/>perceptions"]
  M03["5 · M03<br/>notoriété, activation"]
  M04["6 · M04<br/>couverture, prix nets"]
  M07a["7 · M07a<br/>capacité K"]
  M01["8 · M01<br/>choix, rationnement"]
  M07b["9 · M07b<br/>coûts du calcul"]
  M06b["10 · M06b<br/>achèvement R&D"]
  M08b["11 · M08b<br/>finance, budget, indice"]
  M09["12 · M09<br/>études"]
  M11["13 · M11<br/>rapports, coach"]

  ST --> M10 & M05 & M02 & M03 & M04 & M07a & M01 & M06b & M08b
  DEC --> M06a & M02 & M03 & M04 & M07a & M06b & M08b
  M10 -->|"idéaux, p̂, V0 (Φ), coûts indexés, prix calcul, règles"| M05 & M06a & M02 & M03 & M04 & M07a & M01 & M08b
  M05 -->|"M_{s,t}"| M03
  M05 -->|"P, V0"| M01
  M06a -->|"marques actives, x"| M02
  M06a -->|"I⁰, x_sec"| M07a
  M06a -->|"conformité"| M01 & M08b
  M02 -->|"q"| M01
  M03 -->|"a, Act"| M01
  M03 -->|"G_b"| M04
  M04 -->|"cov"| M01
  M04 -->|"prix nets"| M08b
  M07a -->|"K_b"| M01
  M01 -->|"S, L, D"| M07b & M08b
  M07b -->|"coûts"| M08b
  M06b -->|"dépenses R&D"| M08b
  M08b --> M09
  M01 & M02 & M03 & M04 --> M09
  M09 --> M11
  M08b --> M11
```

**Vérification d'acyclicité** : chaque arc va d'une étape de numéro inférieur vers une étape de numéro supérieur. Cette propriété sera testée dans le code : le registre des modules déclare ses lectures, et un test vérifie qu'aucun module ne lit une sortie de la période d'un module d'étape supérieure ou égale.

## 4. Arcs inter-période (par l'état)

| Variable d'état (t) | Propriétaire (seul écrivain) | Lecteurs en t+1 | Effet |
|---|---|---|---|
| H_{i,j} : répartition des archétypes selon la marque achetée | M01 | M01 (inertie) ; M09 (réachat) | Fidélité |
| S_{b,s}, U_{s} : ventes et usage par segment | M01 | M03 (plancher de notoriété), M05 (bouche-à-oreille Codeq), M04 (pull), M10 (poids Ψ, prix payés), M07 (cumul d'expérience réel, rapports) | Élan commercial |
| G_b : écart de promesse | M02 | M01 (érosion de l'inertie) | Coût de la sur-promesse |
| B, Δ : perception de base, décalage publicitaire | M02 | M02 | Mémoire des perceptions |
| a_{s,b} : notoriété, stocks d'adstock | M03 | M03 (oubli), M02 (frein de familiarité) | Mémoire de la communication |
| M^eff : dépense média effective, dépense digitale de l'industrie | M03 | M05 (demande primaire), M03 (congestion digitale) | Bien commun ; encombrement |
| cov_{b,c}, effectifs | M04 | M04 | Mémoire du réseau de distribution |
| M_s, A_s | M05 | M05 | Taille et maturité du marché |
| Projets, dépenses cumulées, marques et projets de base | M06 | M06, M02, M07 | Accumulation technologique |
| Parc par génération, VNC, cumul d'expérience | M07 | M07 | Accumulation de capital |
| Coût unitaire estimé publié | M07 | Validateur anti-dumping (étape 0) | Plancher de prix |
| Grand livre, budget B_{t+1}, prêts, CA | M08 | Étape 0 (budget, coupes), M07 (plafond d'investissement) | Contrainte financière |
| z̄, ω̄, p̂, IPC, prix du calcul | M10 | M10 et tous les lecteurs de M10 | Dérive de l'environnement |
| Études passées | M09 | M09 (tableaux d'évolution), équipes, bots | Mémoire de l'information |
| Croyances des bots | M12 | M12 | Apprentissage des bots |

**Invariant du propriétaire unique** : chaque variable d'état a **un seul module écrivain**. Les autres modules la lisent, sans jamais la modifier. Cet invariant structure le modèle de données (`08-modele-de-donnees.md`) et sera vérifié par un test.

## 5. Boucles de rétroaction entre périodes

Toute boucle de renforcement (R) doit avoir une **borne** explicite, faute de quoi elle peut créer une domination irréversible. Ce serait le risque R2 de l'analyse critique, celui d'une stratégie dominante.

| Id | Boucle | Type | Retard | Borne ou frein | Fiches |
|---|---|---|---|---|---|
| R1 | Ventes → usage → plancher de notoriété → considération → ventes | Renforcement | 1 période | Plancher limité à la part des clients ; oubli des non-clients | M01, M03 |
| R2 | Ventes → fidélité (H) → inertie γ → ventes | Renforcement | 1 | γ borné ; érosion par l'écart de promesse (G) et par une offre nettement supérieure (test : ≥ 50 % des clients perdus en 3 périodes) | M01, M02 |
| R3 | Usage Codeq → bouche-à-oreille → éveil A → potentiel → ventes | Renforcement | 1 | h_max = 0,5 ; A ≤ 1 (saturation) | M05, M01 |
| R4 | Ventes → pull → couverture → ventes | Renforcement | 1 | cov^max par canal ; attrition | M04, M01 |
| R5 | Contribution → budget t+1 → marketing → ventes → contribution | Renforcement | 1 | Budget = 20 % de la contribution, avec plancher et plafond ; rendements décroissants (Hill) de tous les leviers | M08, M03, M04 |
| R6 | Volume planifié → expérience → intensité ↓ → coût ↓ → marge et prix → volume | Renforcement | 0 (sur le plan) / 1 | Intensité plancher à 0,4 · I⁰ ; transfert d'expérience limité (0,3) ; générations de GPU qui rebattent les coûts | M07 |
| R7 | CA → plafond d'investissement → parc → coût → marge → CA | Renforcement | 1 | Plafond = max(K_min, 0,3 · CA) ; obsolescence ; charge de capital sur la capacité inutilisée | M07, M08 |
| R8 | Parts du leader → dérive des idéaux vers sa position (Ψ) → ventes du leader | Renforcement | 1 | υ = 0,03 ; Ψ^max = 0,1 point par an | M10 |
| R9 | Baisse générale des prix → prix de référence ↓ → pression sur les prix | Renforcement (guerre des prix) | 1 | ±15 % par an sur p̂ ; anti-dumping ; prix ≥ coût | M10, M04 |
| B1 | Sur-promesse publicitaire → écart G → fidélité ↓ | Équilibrage | 1 | — | M02, M01 |
| B2 | Décalage publicitaire Δ → retour vers la base | Équilibrage | 0 | Δ^max ; taux de retour r | M02 |
| B3 | Dépense digitale de l'industrie → congestion → coût par exposition ↑ | Équilibrage | 1 | — | M03 |
| B4 | Part du direct > 40 % → conflit de canal → attrition de la couverture des intermédiaires | Équilibrage | 1 | — | M04 |
| B5 | Clones → facteur de communauté (C-logit) → utilité ↓ | Équilibrage | 0 (calculé sur l'offre de la période) | — | M01 |
| B6 | Notoriété élevée → frein de familiarité → repositionnement plus lent | Équilibrage | 1 | — | M03, M02 |
| B7 | Capacité inutilisée → coût → contribution ↓ → incitation à réduire le plan | Équilibrage (via les décisions) | 1 | — | M07, M08 |

```mermaid
flowchart LR
  V(("Ventes t")) -->|R1| N["Notoriété t+1"] --> V2(("Ventes t+1"))
  V -->|R2| F["Fidélité t+1"] --> V2
  V -->|R3| A["Éveil Codeq t+1"] --> V2
  V -->|R4| C["Couverture t+1"] --> V2
  V --> CN["Contribution t"] -->|R5| B["Budget t+1"] --> V2
  P["Prix moyens t"] -->|R9| PR["Prix de référence t+1"] --> V2
  AD["Sur-promesse t"] -->|B1 −| F
```

**Test de stabilité** : pour chaque boucle de renforcement, un test de propriété vérifie que, partant d'un avantage initial de l'entreprise f, l'écart ne croît pas sans limite quand les concurrents jouent « Normal » (M12). Le seuil précis (par exemple, aucune part de marché supérieure à 60 % sur 8 tours dans plus de 5 % des tournois) sera fixé dans le protocole de calibration (`10-protocole-calibration.md`).

## 6. Matrice décisions → fiches

| Décision | Lue par | Effet dans la période |
|---|---|---|
| Prix conseillé | M04 (validation, prix nets), M01 (utilité), M08 | Oui |
| Plan de capacité, achat de parc, priorité | M07a (K, livraison en t+1), M07b, M08 | Oui (K), t+1 (parc) |
| Budget publicitaire, part de recherche, répartitions par segment et par média | M02 (part de voix, qualité du message), M03, M08 | Oui |
| Objectifs perceptuels | M02 | Oui |
| Initiatives | M03 (catalogue et coûts), M01 (réussite client), M04 (partenaires), M05 (communauté, en t+1), M08 | Oui, sauf l'éveil Codeq (t+1) |
| Effectifs commerciaux | M04, M08 | Oui (avec productivité de 50 % pour les recrues) |
| Bd^app, Bd^dir | M04 (visibilité), M03 (activation), M08 | Oui |
| Projets R&D, budgets, études de faisabilité, estimations | M06b, M08 ; estimation immédiate à la saisie | Achèvement utilisable en t+1 |
| Portefeuille (modifier, lancer, retirer) | M06a, puis toutes les fiches | Oui |
| Études commandées | M09, M08 | Résultats en fin de période |
| Journal, plan marketing | M11 | Aucun effet sur le marché |

## 7. Ce que le graphe implique pour le code

1. **Registre des modules** : chaque module déclare son étape, ses lectures (période t ou état t−1) et ses écritures. Un test vérifie l'acyclicité et l'invariant du propriétaire unique (§4).
2. **Rejeu pur** (utilisé par M09 E12/E13 et par M11) : on exécute les étapes 1 à 11 sur une **copie** de l'état, avec les mêmes graines, sans persistance.
3. **Graines** : un flux par (session, période, module) ; un flux supplémentaire par bot. Un rejeu réutilise les mêmes flux (nombres aléatoires communs).
4. **Points d'extension V2** (digital structurel, réseaux, freemium) : ils s'insèrent comme de nouveaux nœuds sans rompre l'ordre. Par exemple, un module d'enchères publicitaires entre M02 et M03.

## 8. Tests dérivés du graphe

- **Acyclicité** : construite à partir des déclarations du registre ; échec si un module lit une sortie de la période d'un module d'étape supérieure ou égale.
- **Propriétaire unique** : échec si deux modules écrivent la même variable d'état.
- **Retards** : pour chaque arc inter-période, une perturbation en t ne change aucune sortie en t du module lecteur, et change sa sortie en t+1.
- **Bornes des boucles** : un test par boucle de renforcement (§5).
- **Rejeu** : l'état après un rejeu pur est identique au bit près à l'état d'origine.
