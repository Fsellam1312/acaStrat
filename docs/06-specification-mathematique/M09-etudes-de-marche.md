# M09 — Études de marché et asymétrie d'information

> Statut : **v0.2** (2026-12-15) : précisions de lecture des incréments E8 en §10 (journal D26) et E10 en §11 (journal D28, à valider).
> Décisions amont : journal Q23 (14 types + faisabilité et estimation R&D + coach), principe « chaque étude est une procédure statistique sur la population simulée » (`00-analyse-critique.md` §5) ; GDD §8.
> Équivalent Markstrat : catalogue de 14 études (enquête consommateurs, panels, échelles sémantiques, MDS, analyse conjointe, veilles concurrentielles, reporting médias, funnel, benchmark, expérimentations, prévision). **Différence** : ici, chaque résultat est **réellement estimé** à partir d'un échantillon tiré de la population du moteur. Erreurs, biais et intervalles de confiance émergent de la procédure.

## 1. Intention pédagogique

Objectifs servis : **A1** (trianguler les études), **A2** (valeur de l'information), **A3** (anticiper la dérive des besoins), **A4** (anticiper les concurrents), **E2** (mesurer le retour des dépenses : expérimentations contre attribution naïve), **G1** (hypothèses chiffrées).

Le mécanisme doit faire comprendre :
- qu'une donnée de marché est une **estimation**, avec une marge d'erreur ;
- que **déclaré** et **révélé** diffèrent (importance déclarée contre analyse conjointe ; intentions contre achats) ;
- qu'une **corrélation n'est pas une cause** : l'attribution naïve du reporting médias surestime le digital payant, alors que l'expérimentation mesure l'effet causal ;
- que l'information a un **coût** et une **valeur**, et que sa qualité est un avantage concurrentiel.

## 2. Principes généraux

### 2.1 Études « syndiquées »

Chaque étude est **générée chaque période pour l'industrie entière**, qu'elle soit achetée ou non, avec un flux aléatoire `SeedSequence(graine, "etudes", t, type, marché)`. Les acheteurs obtiennent l'accès au résultat. Conséquences :
- deux équipes (ou un bot) qui achètent la même étude voient **les mêmes chiffres**, comme pour une étude syndiquée réelle ;
- les tableaux d'**évolution** (par exemple les idéaux sur 3 périodes) reprennent les résultats des périodes passées, même non achetées à l'époque ;
- les bots ont accès exactement au même catalogue, aux mêmes conditions (M12).

### 2.2 Calendrier

Une étude est commandée au début de la période t, décrit la période t et est livrée avec le rapport de fin de période. La prévision de marché porte sur t+1 et t+5. Le rapport de la période 0 inclut gratuitement 4 études : enquête consommateurs, panel consommateurs, panel distributeurs, prévision de marché (comme dans Markstrat).

### 2.3 Tirage des répondants

```
1. Segment du répondant :  s ~ Catégorielle( M_{s,t} / Σ M )            (population du marché)
   ou ~ ( P_{s,t} / Σ P ) pour les études qui portent sur les acheteurs potentiels
2. Archétype :  i ~ Uniforme(1..N_s)                                      (population synthétique de M01)
3. Réponses :  valeurs de l'archétype + erreur de réponse individuelle + biais méthodologique éventuel
```

Les **erreurs de réponse** sont des paramètres de scénario (σ par type de question) : plus fortes pour les segments peu informés (μ_s faible, M01). Une marque n'est évaluée que par les répondants qui la **connaissent** (tirage de la notoriété), ce qui rend les mesures des marques peu connues plus imprécises.

### 2.4 Restitution

- Chaque proportion est publiée avec son **intervalle de confiance à 95 %** (méthode de Wilson). Chaque moyenne est publiée avec son erreur type.
- Les tailles d'échantillon sont publiées.
- Quatre études proposent un **échantillon renforcé** (taille × 4, erreur ÷ 2, coût × 2,5) : enquête consommateurs, panel consommateurs, échelles sémantiques, analyse conjointe.
- Une étude **sans objet** (par exemple la carte perceptuelle Codeq avec moins de 4 marques) n'est pas facturée.

## 3. Catalogue

Prix indicatifs par marché, indexés sur l'inflation (scénario) : l'ensemble du catalogue représente environ 5 à 8 % d'un budget moyen.

### E1 — Enquête consommateurs (n = 3 000)

| Mesure | Procédure |
|---|---|
| Notoriété assistée et spontanée par marque et par segment | Bernoulli(a_{s,b}) et Bernoulli(a^ν) (M03) pour chaque répondant et chaque marque |
| Intentions d'achat (premier choix parmi les marques, normalisées à 100 %) | Tirage du choix de l'archétype selon ses probabilités de M01 **avant contrainte de capacité** ; les répondants qui choisiraient « aucun » sont exclus de la normalisation, comme dans Markstrat |
| Habitudes d'achat par canal | Tirage du canal selon π_{s,c} |

Biais : aucun en V1, hormis l'écart structurel intentions / achats (ruptures, normalisation).

### E2 — Panel consommateurs (n = 800 acheteurs)

| Mesure | Procédure |
|---|---|
| Parts de marché en volume par segment et au total | Tirage multinomial parmi les **achats réalisés** S_{b,s} (après capacité) |
| Ventes de la catégorie par segment | Ventes totales publiques × proportions de segments estimées |
| **Taux de réachat** par marque (fidélité) | Proportion des acheteurs de b en t−1 qui rachètent b en t (état H de M01) |

### E3 — Étude funnel (n = 1 500)

Par marque et par segment : notoriété → considération (connaît, trouve dans son canal, prix sous son prix de réserve) → préférence (meilleure utilité parmi les marques considérées) → intention → achat → fidélité (réachat) → recommandation. La recommandation est la probabilité qu'un client recommande la marque, fonction croissante de l'adéquation (utilité de la marque achetée) et décroissante de l'écart de promesse G (M02). Chaque étape est une proportion estimée sur l'échantillon.

### E4 — Panel distributeurs (audit d'environ 400 points par canal)

| Mesure | Procédure |
|---|---|
| Couverture par marque et par canal | Binomiale(n_c, cov_{b,c}) sur un échantillon de partenaires, de comptes ou de positions de classement |
| Ventes et parts par canal | Ventes réalisées par canal, avec une erreur de mesure faible (σ ≈ 2 %) |
| Taille des canaux (nombre d'entités) | Exact |

### E5 — Échelles sémantiques (n = 600)

| Mesure | Procédure |
|---|---|
| Perception moyenne de chaque marque sur chaque attribut (1–7) | Répondants qui connaissent la marque : q_{b,k} + erreur individuelle, arrondie à l'entier de l'échelle, puis moyennée |
| Idéal moyen par segment et par attribut | z_{i,k} + erreur, arrondi, puis moyenné |
| **Importance déclarée** des attributs (1–10) | Transformation monotone de ω_{i,k} + erreur ; **biais de désirabilité sociale** : la sécurité et la conformité sont surdéclarées de +δ_SD |
| Évolution des idéaux sur 3 périodes | Résultats syndiqués des périodes passées |
| Relation caractéristique physique → perception | Nuage (x_{b,k}, perception moyenne estimée) des marques commercialisées |

### E6 — Carte perceptuelle (MDS, n = 200)

1. Chaque répondant évalue la dissimilarité d'un sous-ensemble de paires de marques qu'il connaît. La dissimilarité est la distance pondérée par ses propres importances dans l'espace perçu (prix inclus) + erreur, sur une échelle ordinale à 9 points.
2. Agrégation en matrice moyenne de dissimilarités.
3. **MDS non métrique** à 3 dimensions (SMACOF, Kruskal 1964 ; `random_state` dérivé de la graine, nombre d'initialisations fixé).
4. **Rotation de Procrustes** vers les axes de référence nommés (M02 §4.7), mise à l'échelle −10 / +10.
5. **Points idéaux des segments** : idéaux moyens estimés (comme en E5) projetés sur les axes par les saturations estimées (*property fitting*).
6. Tableau d'**influence des caractéristiques physiques sur les axes** : corrélations estimées entre x_{b,k} et les coordonnées des marques.

Disponible quand le marché compte **au moins 4 marques** ; sinon non facturée.

### E7 — Analyse conjointe (n = 300)

1. Attributs testés : le **prix** et les **3 attributs les plus importants en moyenne sur le marché** (importance réelle ω̄, et non déclarée), 4 niveaux chacun, répartis dans la plage faisable (comme dans Markstrat).
2. Plan orthogonal L16 (4⁴) : 16 profils décrits par leurs caractéristiques **physiques**, donc perçus à leur valeur objective f_k(x).
3. Chaque répondant classe les 16 profils selon l'utilité de son archétype (M01, sans notoriété ni canal) + une perturbation de Gumbel.
4. Estimation par segment des utilités partielles par moindres carrés sur les rangs (méthode classique), puis remise à l'échelle 0–100 par attribut ; importance relative = étendue de l'attribut / somme des étendues.

Pédagogie : l'**importance révélée** du prix et de la sécurité diffère de l'importance déclarée (E5). L'optimum réel se situe souvent **entre** deux niveaux testés.

### E8 — Veille publicitaire concurrentielle

Budgets publicitaires estimés par entreprise, par marque et par segment = valeur réelle × bruit log-normal (σ ≈ 10 %). Dimensions des objectifs perceptuels communiqués : exactes. Qualité du message : catégorie (faible / moyenne / forte) déduite de Qm (M02) avec un bruit de classement.

### E9 — Veille commerciale concurrentielle

ETP estimés par entreprise, par marque et par canal (réel × bruit, σ ≈ 10 %) ; budgets digitaux commerciaux estimés (σ ≈ 15 %).

### E10 — Reporting médias (n = 1 000 pour les habitudes)

| Mesure | Procédure |
|---|---|
| Habitudes médias par segment | Tirages Bernoulli(H_{s,c}) sur l'échantillon |
| Part de voix par segment et par catégorie de média | Expositions réelles (M03) avec erreur de mesure (σ ≈ 5 %) |
| **« ROMI » estimé par catégorie de média** | **Attribution au dernier contact** : la contribution de la marque est répartie au prorata des contacts du dernier mois avant achat, pondérés par l'activation. Cette méthode **surestime volontairement** le digital payant et sous-estime la construction de marque. La fiche de l'étude le signale. |

### E11 — Benchmark de l'industrie

Pour chaque entreprise : chiffre d'affaires, coût de service, publicité, force commerciale, digital commercial, études, R&D, nombre de projets achevés, contribution, capacité du parc. Données exactes, arrondies, issues des « rapports annuels » (comme dans Markstrat).

### E12 — Expérimentation publicitaire (marché test)

Pour chaque marque de l'acheteur : **simulation contrefactuelle** de la période t avec un budget publicitaire de la marque augmenté de +Δ_E (≈ 25 %), toutes les autres décisions inchangées. Le moteur est rejoué sans effet de bord : variations de notoriété, de part de marché et de contribution de la marque, × une erreur d'extrapolation du marché test (σ ≈ 15 %). C'est l'**estimation causale** qui corrige l'attribution naïve de E10.

### E13 — Expérimentation force commerciale (marché test)

Même procédure avec les ETP de la marque augmentés de +Δ_E par canal : variations de couverture, de part de marché et de contribution.

### E14 — Prévision de marché

Projection M05 (`projeter(1)` et `projeter(5)`) par segment, à décisions figées, × erreur (σ ≈ 5 % à 1 an, 15 % à 5 ans). Sur **Codeq**, s'ajoute un **biais d'optimisme** (+20 à +40 %, décroissant quand le marché mûrit), car les estimations reposent sur des intentions déclarées, comme dans Markstrat.

### Hors catalogue (fiche M06)

Étude de faisabilité R&D (exacte, t+1) et estimation immédiate (biaisée, instantanée, limitée à 5 par période).

## 4. Synthèse : ce que chaque étude apprend et ses pièges

| Étude | Répond à | Piège pédagogique |
|---|---|---|
| E1 Enquête | Qui me connaît ? Qui veut m'acheter ? | Intentions ≠ achats ; intentions normalisées |
| E2 Panel consommateurs | Qui achète quoi ? Qui me reste fidèle ? | Taille d'échantillon limitée par segment |
| E3 Funnel | Où perd-on les clients ? | Les étapes interagissent |
| E4 Panel distributeurs | Où suis-je disponible ? | Couverture ≠ visibilité |
| E5 Échelles sémantiques | Comment suis-je perçu ? Que veulent les segments ? | Importance déclarée biaisée |
| E6 Carte perceptuelle | Vue d'ensemble concurrentielle | Axes estimés ; petite taille d'échantillon |
| E7 Conjointe | Que valorisent vraiment les clients ? | 4 niveaux : optimum entre deux niveaux |
| E8–E9 Veilles | Que font les concurrents ? | Estimations bruitées |
| E10 Médias | Où sont mes cibles ? Quelle part de voix ? | ROMI corrélationnel, biaisé |
| E11 Benchmark | Comment se comparent les structures de coûts ? | Agrégats seulement |
| E12–E13 Expérimentations | Que rapporte un euro de plus ? | Extrapolation d'un marché test |
| E14 Prévision | Quelle taille demain ? | Hypothèse « rien ne change » ; optimisme sur Codeq |

## 5. Paramètres

| Paramètre | Sens | Classe |
|---|---|---|
| Tailles d'échantillon (3 000 ; 800 ; 1 500 ; 600 ; 200 ; 300 ; 1 000) | — | S (ordres de grandeur repris de Markstrat quand ils existent) |
| σ des erreurs de réponse par type de question, et par segment via μ_s | — | E |
| δ_SD (désirabilité sociale) | biais de déclaration | L (existence) / E (valeur) |
| σ des estimations de veille et des expérimentations, Δ_E | — | E |
| Biais d'optimisme Codeq | — | S / E |
| Prix des études, option d'échantillon renforcé | — | S |

## 6. Interactions et ordre d'exécution

Position : **étape 12** (ordre canonique : `05-graphe-causal.md` §2), après la simulation du marché (M01–M07) et la finance (M08, utilisée par le benchmark) et avant la production des rapports (M11). M09 **lit** l'état du moteur et **n'écrit rien** dans l'état du marché. Les expérimentations E12 et E13 appellent le moteur en mode **contrefactuel pur** : copie de l'état, aucune persistance, mêmes graines hors modification testée. Les coûts, connus dès les commandes, sont imputés par M08 à l'étape 11.

## 7. Garanties d'asymétrie d'information (non-fuite)

1. **Aucune sortie d'équipe** (rapport, étude, export, API) ne contient une variable interne brute. Tout chiffre est soit public par conception (ventes totales, prix, caractéristiques des marques commercialisées), soit le résultat d'un estimateur documenté sur un échantillon.
2. Les **sorties sont typées** : chaque champ d'une étude est déclaré avec son estimateur. Un test refuse tout champ non déclaré.
3. **Test automatisé de non-fuite** : pour chaque étude, sur plusieurs graines, les résultats ne sont jamais identiques aux valeurs internes correspondantes (sauf champs déclarés exacts) et leurs erreurs suivent la distribution théorique.
4. Les **bots** (M12) passent par la même API d'information que les équipes humaines.

## 8. Tests

- **Couverture des intervalles** : sur 2 000 graines, les intervalles de confiance à 95 % contiennent la vraie valeur 94 à 96 % du temps (proportions sans biais voulu).
- **Biais voulus** : écart moyen égal au paramètre (désirabilité sociale, optimisme, attribution) à ±10 %.
- **Échantillon renforcé** : l'erreur type est divisée par environ 2.
- **MDS** : avec au moins 5 marques, la corrélation de Procrustes entre configuration estimée et perceptions réelles projetées est supérieure à 0,9 dans plus de 90 % des graines.
- **Conjointe** : l'ordre d'importance estimé coïncide avec l'ordre réel pour plus de 80 % des segments × graines.
- **Expérimentations** : le signe de l'effet est correct dans plus de 95 % des cas ; aucun effet de bord sur l'état.
- **Syndication** : deux acheteurs reçoivent des résultats identiques ; achat ou non-achat ne change pas l'état du marché.
- **Déterminisme** : même graine → études identiques au bit près.

## 9. Visibilité

M09 **est** la couche de visibilité : elle définit ce que les équipes peuvent savoir. La console enseignant affiche, pour chaque étude, la valeur estimée **et** la vraie valeur, pour le débriefing (« vous avez pris cette décision sur une estimation à ±4 points »).

## 10. Précisions de lecture (incrément E8)

Choix d'implémentation qui complètent la fiche (journal D26).

**Exécution.** Les études sont calculées **à la demande**, hors du pipeline, à partir de l'historique des états (`Historique`) : l'étape 12 ne modifie pas l'état. Les études gratuites de la période 0 sont E1, E2, E4 et E14 sur chaque marché ; sur un marché sans marque, elles sont « sans objet ». Les graines suivent le flux `etudes:<type>:<marché>[:renforce]`, si bien que deux acheteurs d'une même étude reçoivent le même résultat (syndication).

**Visibilité de l'état.** Les ventes par segment (`EtatMarche.ventes`) sont réservées à la console : les équipes ne les voient qu'à travers le panel E2. Les ventes par canal de ses propres marques (`ventes_canal`) sont privées.

**Estimateurs retenus.**
- **E3** : la considération tient compte du prix de réservation et de la couverture ; la recommandation vaut logistique(μ (V − V₀)) × (1 − ϑ G).
- **E5** : importance déclarée = 1 + 9 (1 − e^{−ω}) + erreur, plus δ_SD sur les attributs « socialement valorisés » (biais de désirabilité sociale).
- **E6** : les répondants jugent les distances dans l'espace des axes nommés (M02), sur une échelle commune en 9 points (d / 20). La carte est obtenue par **SMACOF métrique** sur δ − 1, puis alignée par Procrustes sur les axes calculés à partir des perceptions estimées. Avec 8 marques en 3 dimensions, la version non métrique dégénère : 79 % des cartes au-dessus de 0,9 de corrélation, contre 100 % en métrique (médiane 0,985).
- **E7** : prix et 3 attributs les plus importants (ω̄ pondéré par la population), 4 niveaux, plan orthogonal L16(4⁵). Les utilités partielles sont estimées par **logit ordonné « éclaté »** (rank-ordered logit) par maximum de vraisemblance, puis ramenées sur 0–100. Les moindres carrés sur les rangs compressaient les grands effets : 75 % d'ordres d'importance corrects, contre 96 % avec le logit.
- **E10** : probabilité de contact = 1 − e^{−H}. L'attribution au dernier contact utilise les poids de conversion, ceux du digital étant multipliés par (1 + biais), avec un biais de 0,5. Le ROMI n'est publié que pour les marques de l'acheteur.
- **E12, E13** : rejeu contrefactuel de la période avec +Δ appliqué aux décisions retenues, mêmes graines (nombres aléatoires communs) ; bruit lognormal σ = 0,15 par marque.
- **E14** : projection de M05 à t + 1 et t + 5 avec l'environnement figé ; sur Codeq, biais d'optimisme b (1 − notoriété moyenne).

**Reporté.** La console « valeur vraie / valeur estimée » est reportée au tableau de bord enseignant. Une étude « sans objet » est encore facturée par M08.


## 11. Précisions de lecture (incrément E10)

Journal D28, à valider. Sur un marché **sans marque** (Codeq avant les lancements), il n'y a ni perception, ni achat, ni distribution à mesurer : E1 à E4 et E6 à E13 sont sans objet. **E5 mesure les seuls besoins** : idéaux et importances déclarées des segments, avec leur évolution, tirés de la même population d'archétypes que M01 (`terrain_des_besoins`) ; les tableaux de perceptions sont vides. E11 (benchmark) et E14 (prévision, biaisée sur Codeq) restent disponibles. Une équipe peut ainsi préparer son entrée : prévoir la taille (E14), connaître les besoins (E5), puis concevoir son projet R&D.

## Références

- Agresti, A., & Coull, B. A. (1998). Approximate is better than "exact" for interval estimation of binomial proportions. *The American Statistician*, 52(2) ; Wilson, E. B. (1927), pour l'intervalle de Wilson.
- Kruskal, J. B. (1964). Nonmetric multidimensional scaling: a numerical method. *Psychometrika*, 29(2) ; de Leeuw, J. (1977), pour l'algorithme SMACOF.
- Green, P. E., & Srinivasan, V. (1990). Conjoint analysis in marketing: new developments with implications for research and practice. *Journal of Marketing*, 54(4).
- Fisher, R. J. (1993). Social desirability bias and the validity of indirect questioning. *Journal of Consumer Research*, 20(2).
- Lewis, R. A., & Rao, J. M. (2015). The unfavorable economics of measuring the returns to advertising. *Quarterly Journal of Economics*, 130(4), sur les limites de l'attribution et l'intérêt des expérimentations.
- Larréché, J.-C., & Gatignon, H. *Markstrat Participant Handbook* (édition Digital 2023), chap. IV §3 (catalogue de référence).
