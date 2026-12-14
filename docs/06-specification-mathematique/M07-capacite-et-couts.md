# M07 — Capacité de calcul, parc GPU et coûts de service

> Statut : **v0.1, à valider** (2026-12-14).
> Décisions amont : journal Q7 (cloud + parc propre), Q21 (parc commun aux deux marchés, plan par marque), Q10 (rythme rapide mais borné), T2 (intensité de calcul), T3 (optimisation / distillation), T4 (courbe d'expérience contre progrès exogène) ; GDD §7.
> Équivalent Markstrat : planification de la production (ajustement automatique à ±20 %), coût de transfert, courbe d'expérience. **Écart assumé** : la capacité est non stockable (pas de stock reporté) et un parc propre peut être acheté.

## 1. Intention pédagogique

Objectifs servis : **D1** (prévoir la demande et dimensionner la capacité), **D2** (acheter ou louer : charge de capital, obsolescence), **D3** (économie unitaire : coût par siège, courbe d'expérience, optimisation), **E1** (l'investissement pèse sur la contribution, donc sur le budget suivant).

Le mécanisme doit faire comprendre :
- qu'une **capacité non stockable** se paie qu'on l'utilise ou non (comme les sièges d'avion) : sous-dimensionner perd des ventes, sur-dimensionner perd de la marge ;
- l'arbitrage **coût fixe bas contre flexibilité** : le parc propre est moins cher à pleine utilisation mais rigide, livré avec un an de délai et rendu obsolète par le progrès technique ; le cloud est plus cher mais flexible ;
- que le coût unitaire dépend des **choix produit** (plus de raisonnement ou de mémoire = plus de calcul) et de l'**expérience accumulée** ;
- la **rentabilité du capital** : un actif doit rapporter plus que son coût du capital.

## 2. Comportement observable attendu

- Chaque marque a un **plan de capacité** en sièges-année. Les ventes réelles peuvent dépasser le plan de 20 % au plus ; au-delà, les ventes sont perdues. Si la demande est inférieure au plan, la réservation cloud est réduite, mais jamais en dessous de 80 % : la capacité réservée non utilisée est payée.
- La capacité du **parc propre** sert d'abord les marques dans l'ordre de priorité choisi par l'équipe, puis le cloud prend le relais. Un parc inutilisé coûte quand même (amortissement, charge de capital, exploitation minimale).
- Le parc acheté en t est disponible en t+1, pour 3 ans.
- Le **coût par siège** baisse avec l'expérience (environ −20 % par doublement des sièges cumulés), et chute pour tout le monde quand une nouvelle génération de GPU arrive (le cloud devient moins cher ; le vieux parc devient relativement coûteux).
- Plus de raisonnement, de mémoire, d'autonomie ou de précision coûte plus de calcul par siège. Un haut niveau de sécurité ou de conformité ajoute un surcoût d'infrastructure par siège.
- Le groupe n'autorise pas des investissements illimités : un plafond annuel d'investissement s'applique.

## 3. Variables

### 3.1 Unités

| Unité | Sens |
|---|---|
| **UC** (unité de calcul) | quantité de calcul à performance constante, mesurée en « GPU-heures normalisées ». Les générations de GPU successives fournissent plus d'UC par euro. |
| Siège-année | unité vendue (Q2) |

### 3.2 Décisions

| Décision | Unité | Contraintes |
|---|---|---|
| Pl_b : plan de capacité de la marque b | sièges-année | ≥ 0 ; Pl = 0 interdit toute vente |
| Ordre de priorité des marques sur le parc propre | permutation | par défaut : allocation au prorata des besoins |
| A_t : achat de parc propre | UC / an | coût A_t · prix_parc_t ≤ plafond d'investissement Kcap_t |

### 3.3 Entrées

| Variable | Source |
|---|---|
| I^0_b : intensité de calcul de base du projet R&D de la marque (UC / siège-année, pour 100 000 premiers sièges) | M06 |
| x_{b,sec} : niveau de sécurité (Dialoq) ou de conformité (Codeq) | M06 |
| D_b : demande non contrainte | M01 |
| c^res_t (cloud réservé), prix_parc_t, opex_g (exploitation par génération) | M10 (trajectoires, générations GPU) |
| r^grp : coût du capital du groupe | scénario (M10) |
| CA_{t−1} : chiffre d'affaires de la division | M08 |

### 3.4 Sorties

| Variable | Usage |
|---|---|
| K_b = 1,2 · Pl_b : plafond de sièges servables | M01 §4.6 |
| S_b : sièges servis ; L_b : ventes perdues pour capacité | M01, M08, rapports |
| Coût de service par marque (calcul utilisé + engagement cloud non utilisé + surcoût sécurité) | M08 |
| Coût de capacité inutilisée du parc (niveau division) | M08 |
| Amortissement, charge de capital, investissement | M08, indice (rentabilité du capital) |
| Coût unitaire estimé de la période suivante | M04 (anti-dumping), rapports |

## 4. Équations

### 4.1 Intensité de calcul et courbe d'expérience

```
Cum*_{b,t} = max( Cum_{b,t−1} + Pl_b / 2 , C_floor )               (sièges cumulés du projet, mi-période)
I_{b,t} = max( I^0_b · ( Cum*_{b,t} / 100 000 )^{ log2(LR) } ,  ι · I^0_b )
```

- LR est le **taux d'apprentissage** (progress ratio). Markstrat utilise 85 % ; nous retenons **≈ 80 %** (rythme rapide, Q10), dans la fourchette médiane de Dutton & Thomas (1984).
- Comme dans Markstrat, la base est définie pour 100 000 premiers sièges : un premier volume plus faible donne une intensité supérieure à la base.
- C_floor (≈ 25 000) évite la divergence au démarrage ; ι (≈ 0,4) est le **plancher physique** de l'optimisation par l'expérience.
- On utilise le **plan**, et non la demande, pour éviter toute circularité intra-période (T6).
- **Expérience par projet** : une marque modifiée (nouveau projet) repart de Cum = χ^tr · Cum de son projet précédent (χ^tr ≈ 0,3 : transfert partiel d'apprentissage). Un projet d'**optimisation / distillation** (T3) a les mêmes attributs et un I^0 plus faible ; il bénéficie du même transfert partiel.
- La **baisse du prix du calcul** due au progrès technique (générations de GPU) est traitée séparément, dans les prix (§4.3 et M10) : expérience propre et progrès de l'industrie ne se cumulent pas dans la même formule (T4).

### 4.2 Parc propre (commun aux deux marchés)

Chaque lot g acheté en t_g porte : capacité Cap_g (UC/an), prix d'achat V_g = Cap_g · prix_parc_{t_g}, coût d'exploitation par UC utilisée opex_g (fixé par sa génération), et une fraction d'exploitation fixe ο (coût minimal même à l'arrêt).

```
Disponible si  t_g + 1 ≤ t ≤ t_g + 3
Amortissement annuel :  Am_g = V_g / 3   (pendant les 3 années de disponibilité)
Valeur nette en début de période :  VNC_{g,t} = V_g · (1 − (t − t_g − 1)/3)
Charge de capital :  CC_{g,t} = r^grp · VNC_{g,t}
Capacité du parc :  Cap^own_t = Σ_{g disponibles} Cap_g
```

- **Plafond d'investissement** : Kcap_t = max(K_min, θ_K · CA_{t−1}). L'investissement est financé par le groupe, hors budget marketing (Q7), mais **amortissement et charge de capital réduisent la contribution**, donc le budget suivant.
- Pas de revente du parc en V1 (durée de vie courte de 3 ans). La revente avec décote est un point d'extension V2.

### 4.3 Allocation et facturation

**Besoin planifié** de chaque marque : N_b = Pl_b · I_{b,t} (UC).

**Allocation du parc**, selon l'ordre de priorité de l'équipe (ou au prorata par défaut) :

```
own_b = part de Cap^own_t attribuée à b   (Σ_b own_b ≤ Cap^own_t ; own_b ≤ N_b)
Rc_b = N_b − own_b                         (réservation cloud de la marque)
```

**Service effectif** :

```
K_b = 1,2 · Pl_b ;   S_b = min( D_b + reports reçus (M01 §4.6) , K_b ) ;   L_b = max(0, D_b − K_b)
Calcul utilisé :  U_b = S_b · I_{b,t}
Utilisé sur le parc :  Uown_b = min(U_b, own_b) ;   utilisé sur le cloud :  Ucl_b = U_b − Uown_b
```

**Facturation cloud** (réservé, avec engagement minimal et dépassement à la demande) :

```
Coût cloud_b = c^res_t · max( 0,8 · Rc_b , min(Ucl_b, Rc_b) )  +  c^dem_t · max(0, Ucl_b − Rc_b)
c^dem_t = c^res_t · (1 + π^dem)          (π^dem ≈ 0,4 : prime du calcul à la demande)
```

C'est la transposition de l'ajustement automatique à ±20 % de Markstrat : on ne paie pas moins de 80 % de la réservation, et on peut servir jusqu'à +20 % du plan, au prix fort.

**Coût du parc** :

```
Coût parc total_t = Σ_g [ Am_g + CC_{g,t} + ο · opex_g · Cap_g ] + Σ_g opex_g · (1 − ο) · Uown_g
```

- La part correspondant au calcul **utilisé** par chaque marque lui est imputée au prorata de Uown_b.
- La part correspondant au parc **inutilisé** est imputée au niveau de la division, sur une ligne « coût de capacité inutilisée », visible en tant que telle.

**Surcoût de sécurité ou de conformité** (infrastructure dédiée, audits) par siège servi :

```
Csec_b = S_b · c^sec_m · ( (x_{b,sec} − 1) / 9 )^{n_sec}        (n_sec ≈ 2 : croissant et convexe)
```

**Coût de service de la marque** = part parc utilisée + coût cloud_b + Csec_b. Coût unitaire = coût de service / S_b.

### 4.4 Calibration de l'arbitrage acheter / louer

Le prix du parc est calé pour qu'aux prix de référence, le coût complet par UC du parc **à pleine utilisation** vaille environ **65 % du coût cloud réservé**. Le **seuil de rentabilité d'utilisation** du parc est alors d'environ 65 à 70 %. Une **nouvelle génération de GPU** (M10, annoncée au moins un tour à l'avance) abaisse c^res et prix_parc d'environ 30 à 40 %. Un parc acheté juste avant devient alors plus coûteux que le cloud neuf : c'est l'**obsolescence technologique**. Elle est prévisible pour qui lit les annonces.

### 4.5 Coût unitaire estimé pour la période suivante

Pour la règle anti-dumping (M04) et pour l'aide à la décision : coût unitaire réalisé en t, ajusté de la trajectoire de prix annoncée pour t+1. Il est publié dans le rapport privé de l'entreprise.

## 5. Paramètres

| Paramètre | Sens | Classe | Valeur indicative |
|---|---|---|---|
| LR | taux d'apprentissage | L | 0,80 (Markstrat : 0,85 ; Dutton & Thomas : médiane ≈ 0,8) |
| C_floor, ι | démarrage, plancher d'optimisation | E | 25 000 ; 0,4 |
| χ^tr | transfert d'expérience entre projets | E | 0,3 |
| Ajustement +20 % / engagement 80 % | flexibilité | S (repris de Markstrat) | 1,2 ; 0,8 |
| π^dem | prime à la demande | S | 0,4 |
| c^res_t, prix_parc_t, opex_g | trajectoires de prix du calcul | S (M10) | décroissantes ; sauts aux générations |
| ο | part fixe de l'exploitation du parc | E | 0,3 |
| Durée de vie et d'amortissement | — | S | 3 ans |
| r^grp | coût du capital du groupe | L (ordre de grandeur) / S | 8 à 10 % |
| K_min, θ_K | plafond d'investissement | E | θ_K ≈ 0,3 |
| c^sec_m, n_sec | surcoût sécurité / conformité | S / E | n_sec = 2 |

## 6. Interactions et ordre d'exécution

Position : **étapes 7 et 9** (ordre canonique : `05-graphe-causal.md` §2), en deux temps :
1. **Avant M01** (préparation) : calcul de I_{b,t}, de l'allocation du parc, de Rc_b et de K_b = 1,2 · Pl_b, qui ne dépendent que des décisions et de l'état.
2. **Après M01** (règlement) : S_b, U_b, facturation et imputation des coûts, à partir des ventes servies (M01 §4.6).

Pas d'itération : la capacité K_b est connue avant le choix, le rationnement est fait une fois dans M01 (T6).

Le grand livre (M08) reçoit : coûts de service par marque, coût de capacité inutilisée, amortissements, charges de capital, investissement (hors budget marketing).

## 7. Risques d'exploitation et garde-fous

| Exploit potentiel | Garde-fou |
|---|---|
| Acheter un parc géant tôt pour écraser les coûts | Plafond d'investissement ; délai d'un an ; coût de capacité inutilisée ; obsolescence à la génération suivante ; charge de capital |
| Plan de capacité systématiquement minimal, compté sur le +20 % | Ventes perdues au-delà ; dépassement facturé avec la prime à la demande |
| Plan systématiquement surdimensionné | Engagement de 80 % payé |
| Produit « maximal » sur tous les attributs | Intensité de calcul et surcoût de sécurité élevés ; anti-dumping ; prix au-dessus de l'idéal pénalisé (M01) |
| Multiplication de projets d'optimisation | Budget R&D croissant à l'approche de l'intensité minimale (M06) ; plancher ι |

## 8. Tests

- **Conservation** : Σ Uown_b ≤ Cap^own ; U_b = S_b · I_b ; S_b ≤ 1,2 Pl_b ; S_b + L_b = demande totale adressée à b.
- **Facturation** : le coût cloud est toujours ≥ 0,8 · Rc_b · c^res ; il est continu et croissant en U.
- **Courbe d'expérience** : doubler Cum réduit I de 20 % (avant plancher) ; un premier volume de 50 000 sièges donne I > I^0.
- **Comptabilité du parc** : somme des amortissements = prix d'achat sur 3 ans ; VNC ≥ 0 ; charge de capital = r × VNC.
- **Seuil de rentabilité** : aux prix de référence, le parc est moins cher que le cloud au-delà d'environ 65 à 70 % d'utilisation, et plus cher en dessous.
- **Obsolescence** : après une génération à −35 %, un parc acheté l'année précédente coûte plus par UC utilisée que le nouveau cloud réservé.
- **Plafond d'investissement** : un achat au-delà de Kcap est refusé à la validation.
- **Déterminisme** : aucun aléa dans M07.

## 9. Visibilité

| Élément | Visible ? |
|---|---|
| I^0, I, LR, opex, paramètres de calibration | **Non** (console enseignant) ; I^0 est révélé à l'achèvement du projet (M06), comme le coût de base de Markstrat |
| Coût unitaire réalisé et estimé, intensité actuelle | Rapport privé (production / capacité) |
| Plan, sièges servis, ventes perdues, utilisation du parc, coût de capacité inutilisée | Rapport privé |
| Prix du cloud et du parc de la période suivante, générations annoncées | Public (actualités du marché) |
| Coûts de capacité des concurrents | Étude benchmark (agrégats) |

## Références

- Dutton, J. M., & Thomas, A. (1984). Treating progress functions as a managerial opportunity. *Academy of Management Review*, 9(2).
- Henderson, B. D. (1968). *Perspectives on Experience*. Boston Consulting Group.
- Talluri, K. T., & van Ryzin, G. J. (2004). *The Theory and Practice of Revenue Management*. Springer, sur la capacité périssable.
- Copeland, T., Koller, T., & Murrin, J. (2000). *Valuation* (3rd ed.). Wiley, sur la charge de capital et la logique EVA / ROIC.
- Larréché, J.-C., & Gatignon, H. *Markstrat Participant Handbook* (édition Digital 2023), chap. III (production, coût de transfert, gains de productivité).
