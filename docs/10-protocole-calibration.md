# 10 — Protocole de calibration et d'équilibrage

> Statut : **v0.1, à valider** (2026-12-14).
> Entrées :
> - `07-registre-parametres.yaml` (178 paramètres, dont 57 valeurs à fixer, et les cibles) ;
> - `05-graphe-causal.md` (boucles et bornes) ;
> - `02-plan-de-developpement.md` §6 (Phase 2, critères de go G1) ;
> - fiches M01 à M12 (§8, tests) ;
> - M12 (bots et chasseurs d'exploits).
>
> But : transformer le registre en un **scénario de référence validé**, et définir les **critères chiffrés** qui autorisent le passage à la Phase 3 (plateforme). Un jeu « calibré » est un jeu dont les mécanismes se comportent comme les marchés réels en ordre de grandeur, où aucune stratégie ne domine, et dont les résultats restent explicables.

## 1. Principes

1. **Les cibles de la littérature sont des contrôles, pas des entrées.** On ne recopie pas une élasticité publiée dans un coefficient. On règle les coefficients pour que l'élasticité **mesurée sur le moteur** tombe dans la fourchette publiée (`00-analyse-critique.md` §3.1).
2. **Ordre de priorité en cas de conflit** :
   1. cohérence et faits stylisés ;
   2. équilibre du jeu ;
   3. lisibilité pédagogique ;
   4. ordres de grandeur de la littérature.
   
   Tout écart assumé à la littérature est documenté, comme le rythme de diffusion de Codeq (M05).
3. **Calibrer par blocs, dans l'ordre causal** (`05` §2) : on règle d'abord ce dont les autres dépendent, et on fige chaque bloc avant de passer au suivant. On revient en arrière seulement si un bloc aval échoue à cause d'un bloc amont.
4. **Moins de paramètres libres, plus de robustesse.** Une analyse de sensibilité (§4.3) identifie les paramètres influents. Les autres restent à leur valeur par défaut et passent au statut `fixe`.
5. **Les bots ne remplacent pas les humains.** Les tournois établissent l'équilibre entre stratégies programmées ; les parties tests humaines (§7) vérifient la compréhension, la durée et le ressenti de justice.
6. **Tout est tracé** : chaque changement de valeur du registre donne lieu à une entrée dans le rapport de calibration (§8), avec sa justification et les résultats avant et après.

## 2. Ce qui doit être fixé

| Nature | Exemples | Méthode |
|---|---|---|
| **Données de scénario (S)** | tailles de segments, profils d'idéaux et d'importances, habitudes médias, niveaux de prix et de coûts, positions initiales des marques, trajectoires de l'environnement | **Conception** argumentée (§3), puis vérification par les cibles |
| **Coefficients d'équilibrage (E)** | ω_prix, γ, θ (clones), oubli, réponse de la couverture, q (Bass), effets des initiatives | **Ajustement** sur les cibles (§4.2) |
| **Paramètres de littérature (L)** | taux d'apprentissage, asymétrie de prix, coût du capital | Gardés dans leurs bornes ; modifiés seulement avec justification |
| **Paramètres dérivés (D)** | V0^ref, CN^ref | Calculés à l'initialisation |

## 3. Bloc 0 : le monde de la période 0

C'est le travail de conception du scénario de référence, avant tout ajustement numérique.

### 3.1 Décision à prendre : niveau des prix en euros (Q24)

| Option | Description | Pour | Contre |
|---|---|---|---|
| **A. Ordres de grandeur réels** (recommandée) | Prix annuels par siège plausibles au regard du marché réel : quelques centaines d'euros par an en grand public, davantage en entreprise | Crédibilité immédiate pour des étudiants qui connaissent les abonnements à 20 € par mois ; le raisonnement sur les prix se transpose à la réalité | Les étudiants peuvent ancrer leurs décisions sur les prix réels plutôt que sur les études du jeu ; il faut donc que les préférences du scénario restent cohérentes avec ces ordres de grandeur |
| **B. Échelle fictive annoncée** | Niveaux arbitraires, mais cohérents entre eux, explicitement présentés comme fictifs dans le manuel | Aucun ancrage extérieur | Moins crédible ; risque de confusion avec l'euro réel |

**Décision (D13) : option A.** Le manuel précise que les prix sont plausibles mais que seules les études du jeu renseignent sur ce marché fictif.

### 3.2 Cohérence économique de la période 0

Le scénario de référence est construit pour que la période 0 respecte les ordres de grandeur suivants. Ce sont des hypothèses de conception, **à vérifier** auprès de sources sectorielles au moment de la calibration :
- **Marge après coût de service** (CAvM / CA) d'une marque Dialoq moyenne : 50 à 65 %. Les services d'IA ont des marges brutes inférieures au logiciel classique (70–80 %) à cause du coût d'inférence.
- **Dépenses marketing** (publicité, force commerciale, digital) : 5 à 10 % du CA d'une marque établie. La cible initiale (15 à 30 %) est incompatible avec la règle de budget de 20 % de la contribution nette : en régime permanent, les dépenses budgétées ne dépassent pas m · CA / 6, soit 10 % du CA pour une marge m de 60 % (D33).
- **Budget de la division** (20 % de la contribution nette) compris entre son plancher et son plafond pour la grande majorité des entreprises : le plancher et le plafond doivent rester des garde-fous et non la règle (critère C4).
- **Différenciation initiale** : les 10 marques Dialoq (5 entreprises × 2) couvrent les 5 segments de façon imparfaite. Au moins un segment est mal servi (une opportunité visible dans les études de la période 0), et au moins deux marques se chevauchent (une cannibalisation à gérer).
- **Positions de départ équivalentes en valeur** : en mode « départ différencié », aucune entreprise n'a un indice de période 0 qui s'écarte de plus de ±10 % de la moyenne.

### 3.3 Variantes de scénario

Pour vérifier la robustesse, on construit, en plus du scénario de référence :
- **V1 « marché sensible au prix »** : grand public et étudiants plus gros, gratuit plus attractif ;
- **V2 « marché B2B »** : PME et grands comptes dominants, réglementation plus stricte ;
- **V3 « Codeq rapide »** : diffusion plus rapide, coût de la R&D Codeq plus faible ;
- **100 perturbations** du scénario de référence : tirage quasi aléatoire (Sobol) de ±20 % sur les paramètres S.

## 4. Méthodes

### 4.1 Mesures sur le moteur : marchés tests contrôlés

Le moteur est déterministe : une mesure se fait en comparant deux exécutions de la même période qui ne diffèrent que par la variable étudiée, avec les mêmes graines (nombres aléatoires communs).

| Mesure | Procédure |
|---|---|
| Élasticité-prix propre | Prix d'une marque ±5 %, tout le reste inchangé ; élasticité en arc des ventes en sièges ; moyenne sur les marques du scénario, périodes 1 à 3 |
| Élasticité publicitaire de court terme | Budget média d'une marque +10 % ; effet sur les ventes de la période |
| Élasticité publicitaire de long terme | Même hausse pendant une période ; effet cumulé sur 3 périodes |
| Élasticité de la force commerciale | Effectifs d'une marque +10 % ; effet sur les ventes (Albers et al. 2010) |
| Effet des clones | Deux marques identiques contre une seule, toutes choses égales |
| Perte face à un concurrent supérieur | Lancement d'une marque nettement plus proche de l'idéal du segment ; part des clients perdus en 3 périodes |
| Vitesse de repositionnement | Campagne cohérente de niveau moyen : déplacement de la perception par an |
| Diffusion Codeq | Période du pic d'adoption, sous hypothèse de lancements aux tours 2 et 3 |

### 4.2 Ajustement : méthode des moments simulés

Pour chaque bloc, on cherche les coefficients E qui minimisent :

```
J(θ) = Σ_m  w_m · ( (mesure_m(θ) − cible_m) / largeur_m )²
```

- La somme porte sur les cibles du bloc ; `largeur_m` est la demi-largeur de la fourchette cible.
- Les mesures sont moyennées sur le scénario de référence et ses variantes.
- Les bornes du registre sont des contraintes dures.
- Exploration initiale par une grille quasi aléatoire (Sobol, `scipy.stats.qmc`), puis affinage par une optimisation sans gradient (évolution différentielle ou Nelder–Mead, SciPy).
- Une cible est **atteinte** quand la mesure est dans la fourchette pour le scénario de référence **et** pour au moins 80 % des perturbations.

### 4.3 Analyse de sensibilité globale

- **Indices de Sobol** (premier ordre et total, estimateur de Saltelli) sur les indicateurs clés : parts, indice final, écart entre le premier et le dernier, rentabilité de l'entrée sur Codeq.
- Un paramètre dont l'indice total est inférieur à 1 % sur tous les indicateurs est **figé** à sa valeur par défaut.
- Un paramètre qui domine à lui seul un indicateur (indice total > 50 %) est examiné : c'est souvent le signe d'un mécanisme trop puissant ou mal borné.

### 4.4 Tournois et analyse empirique du méta-jeu

- **Tournois** : des parties complètes (8 tours) entre bots M12, avec des affectations d'archétypes et de niveaux tirées au hasard, sur le scénario de référence et ses variantes.
- **Méta-jeu** (analyse empirique de la théorie des jeux, Wellman 2006) : à partir des résultats, on estime la matrice des gains moyens de chaque archétype face aux compositions d'adversaires, puis on calcule les équilibres de ce méta-jeu (dynamique du réplicateur). Un jeu sain a un équilibre **mixte**, où plusieurs archétypes coexistent.
- **Chasse aux exploits** :
  - on lance les bots chasseurs d'exploits (M12 §4.8) ;
  - on explore par **recherche locale** une famille de politiques paramétrées (par exemple, prix relatif, part du budget en publicité, taille du parc, nombre de marques) pour trouver des stratégies qui battent les bots Expert.
  
  Tout exploit trouvé est analysé. On corrige le **mécanisme** (borne, rendement décroissant, coût) plutôt que de simplement retoucher une valeur.

**Volume de calcul** : environ 1 000 parties par campagne de tournoi. Sans décomposition causale ni rapports formatés, une partie prend quelques secondes ; une campagne tient donc dans environ une heure sur le PC de référence, en parallèle sur ses cœurs.

## 5. Ordre de calibration par blocs

| Bloc | Fiches | Paramètres ajustés | Cibles principales |
|---|---|---|---|
| 0 | Scénario | données S (§3) | cohérence économique de la période 0 |
| 1 | M01 | ω_prix, β, μ^R, σ^R, γ, ϑ, θ, μ_s | élasticité-prix −1,5 à −3,5 (réf. −2,62) ; clones 1,2 à 1,4 ; ≥ 50 % de clients perdus en 3 périodes face à un concurrent supérieur ; convergence N = 1 000 |
| 2 | M02, M03 | u_0, φ_max, r, Δ^max, oubli, ρ_s, encombrement, activation, initiatives | élasticité publicitaire de court terme 0,05 à 0,2, et environ 2 fois plus à long terme ; repositionnement de 0,5 à 1 point par an pour une campagne cohérente moyenne ; chaque initiative utile dans un contexte et inutile dans un autre |
| 3 | M04 | réponse de la couverture, attrition | élasticité de la force commerciale 0,2 à 0,4 (réf. 0,31) |
| 4 | M05 | q, p, x_0, pénétration de référence, κ | pic de diffusion de Codeq aux tours 5–6 ; croissance de Dialoq conforme aux tendances du scénario |
| 5 | M06, M07 | budgets de base, coût de la nouveauté, C_floor, prix du parc | mise à jour Dialoq 0,3 à 2 M€ ; premier Codeq 5 à 10 M€ ; seuil de rentabilité du parc 65 à 70 % d'utilisation |
| 6 | M08 | plancher et plafond du budget, croissance de référence de l'indice | budget entre plancher et plafond dans ≥ 80 % des cas (entreprise × période) |
| 7 | M09 | erreurs de réponse, biais, prix des études | couverture des intervalles de confiance à 95 % entre 94 et 96 % ; biais voulus à ±10 % ; catalogue complet = 5 à 8 % d'un budget moyen |
| 8 | M10 | chronologie des événements du scénario | réglementation et génération de GPU anticipables par une équipe attentive (bot Normal conforme à temps dans ≥ 90 % des parties) |
| 9 | M12 | paramètres des bots | hiérarchie des niveaux (§6, C6) ; cohérence des archétypes |
| 10 | Ensemble | retouches limitées, sur les paramètres influents | critères d'équilibre (§6) |

## 6. Critères de go G1 (passage à la Phase 3)

Les critères portent sur le scénario de référence et, quand c'est indiqué, sur ses variantes. Les seuils sont des propositions de départ, à confirmer lors des premières campagnes.

| Id | Critère | Seuil |
|---|---|---|
| **C1** | Faits stylisés | 100 % de la suite de tests des fiches verte |
| **C2** | Cibles de la littérature | Toutes atteintes (§4.2), écarts assumés documentés |
| **C3** | Pas de stratégie dominante | Sur ≥ 1 000 parties à compositions aléatoires, aucun archétype ne termine premier dans plus de 40 % des parties (20 % = hasard avec 5 entreprises) |
| **C4** | Diversité des stratégies gagnantes | Au moins 3 archétypes dans le support de l'équilibre du méta-jeu ; au moins 3 archétypes atteignent chacun le premier quartile dans ≥ 10 % des parties ; le classement des archétypes **change** entre au moins deux variantes de scénario |
| **C5** | Exploits | Aucune stratégie de chasse ne dépasse l'indice médian des bots Expert de plus de 15 % dans plus de 25 % des parties |
| **C6** | Le jeu récompense la compétence | Expert bat Normal, et Normal bat Facile, dans 60 à 80 % des parties à archétypes égaux ; le bot Reconduction (ne rien changer) et l'archétype Réactif (incohérent) finissent dans la moitié basse dans ≥ 80 % des parties |
| **C7** | L'information a de la valeur | Un bot Normal qui achète ses études bat le même bot sans étude dans ≥ 60 % des parties ; le bot Expert qui utilise l'analyse conjointe et les expérimentations bat celui qui n'utilise que les importances déclarées et l'attribution naïve dans ≥ 60 % des parties |
| **C8** | Pas d'emballement | Aucune part de marché > 60 % au tour 8 dans plus de 5 % des parties (boucles de renforcement, `05` §5) ; rapport entre l'indice final du premier et celui du dernier compris entre 1,5 et 4 en médiane |
| **C9** | Pas de spirale structurelle | Un bot Normal n'a pas une contribution nette négative 3 périodes de suite dans plus de 5 % des parties |
| **C10** | Arbitrages réels | Chacun des 9 arbitrages (`03-objectifs-pedagogiques.md`) a au moins un contexte où chaque option est la meilleure. Par exemple : le parc propre l'emporte sur le cloud avec une demande forte et stable, et perd avec une demande incertaine ou à l'approche d'une nouvelle génération de GPU |
| **C11** | Codeq | L'entrée est rentable sur 8 tours pour au moins une date d'entrée ; l'avantage du pionnier existe, mais un entrant aux tours 4–5 mieux positionné mène Codeq au tour 8 dans ≥ 20 % des parties où il entre |
| **C12** | Performance | Objectifs chiffrés de `09-architecture.md` §1 tenus |

Après chaque campagne, un tableau de bord de calibration présente tous les critères avec leur valeur, leur seuil et leur évolution.

## 7. Parties tests humaines

| Jalon | Participants | Ce qu'on mesure |
|---|---|---|
| **PP1, partie papier** (fin de Phase 1) | Vous et 2 ou 3 collègues, contre des bots ; décisions dans un classeur Excel, rapports exportés | Compréhension des règles et des rapports ; durée d'un tour ; décisions jugées absurdes ou sans effet ; ressenti de justice ; questions posées |
| **PP2, partie à blanc** (fin de Phase 3) | 30 clients simulés + quelques humains, sur routeur de voyage | Robustesse : coupure du Wi-Fi, arrêt brutal, mise en veille ; temps de réponse |
| **Pilote** (Phase 4) | Une classe de Master, 6 à 8 tours | Questionnaire : compréhension, charge, intérêt, justice perçue. Comparaison des journaux de décisions aux objectifs pédagogiques. Capacité des équipes à expliquer leurs résultats (concordance avec la décomposition causale) |

**Critères humains** (complètent G1 au moment du pilote) :
- durée d'un tour de décision de 60 à 90 minutes pour une équipe MBA à partir du tour 3 ;
- au moins 80 % des participants jugent les résultats « explicables » ;
- aucune règle n'est jugée injuste par plus de 20 % des participants sans être corrigée ou expliquée dans le manuel.

Les retours sont consignés dans le journal de décisions, et la spécification est amendée avant l'étape suivante.

## 8. Artefacts et traçabilité

- **Notebooks et scripts** de calibration dans `tools/calibration/`. Ils utilisent l'interface publique du moteur (`09` §4) et ne modifient jamais le moteur.
- **Rapport de calibration** `docs/calibration/rapport-vX.Y.md` à chaque campagne :
  - paramètres modifiés (avant, après, justification) ;
  - mesures et cibles ;
  - critères G1 ;
  - exploits trouvés et corrections apportées.
- **Registre** : le statut des paramètres évolue de `a_calibrer` à `indicatif`, puis à `fixe`. Le scénario de référence est versionné (`scenarios/reference.yaml`, v1.0 au passage de G1).
- **Empreintes de référence** : à chaque version du scénario, les parties de référence (§12 de `09`) sont régénérées et leurs empreintes figées.
- **Gel** : après G1, une modification du registre ou du scénario exige de relancer les critères C1 à C9.

## 9. Risques de la calibration

| Risque | Parade |
|---|---|
| Surajustement aux bots (les humains jouent autrement) | Parties tests humaines ; variantes de scénario ; bots variés et non scriptés |
| Cibles contradictoires | Ordre de priorité (§1) ; examen du mécanisme plutôt que compromis numérique |
| Trop de paramètres libres | Sensibilité globale (§4.3) ; paramètres peu influents figés |
| Équilibre fragile (vrai pour un scénario seulement) | Critères évalués sur les variantes et les perturbations |
| Correction d'un exploit qui en crée un autre | Relance complète des critères après toute correction de mécanisme |
| Temps de calcul | Mode tournoi sans rapports ; parallélisme ; campagnes la nuit |

## Références

- Gouriéroux, C., & Monfort, A. (1996). *Simulation-Based Econometric Methods*. Oxford University Press (méthode des moments simulés).
- Saltelli, A., et al. (2008). *Global Sensitivity Analysis: The Primer*. Wiley (indices de Sobol).
- Wellman, M. P. (2006). Methods for empirical game-theoretic analysis. *Proceedings of AAAI-06*.
- Bijmolt, T. H. A., van Heerde, H. J., & Pieters, R. G. M. (2005). New empirical generalizations on the determinants of price elasticity. *Journal of Marketing Research*, 42(2).
- Sethuraman, R., Tellis, G. J., & Briesch, R. A. (2011). How well does advertising work? Generalizations from meta-analysis of brand advertising elasticities. *Journal of Marketing Research*, 48(3).
- Albers, S., Mantrala, M. K., & Sridhar, S. (2010). Personal selling elasticities: a meta-analysis. *Journal of Marketing Research*, 47(5).
- Sultan, F., Farley, J. U., & Lehmann, D. R. (1990). A meta-analysis of applications of diffusion models. *Journal of Marketing Research*, 27(1).
