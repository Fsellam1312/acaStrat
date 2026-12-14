# M02 — Perceptions et positionnement

> Statut : **v0.2** (2026-12-14) : précisions de lecture de l'incrément E3 en §4.8 (journal D19).
> Décisions amont : journal Q6a, Q6b, Q16, T5, T6 ; GDD §3–§4 et §7 (objectifs perceptuels).

## 1. Intention pédagogique

Objectifs servis : **B2** (positionner, choisir entre R&D et publicité), **A1** (lire et trianguler échelles sémantiques et carte perceptuelle), **A3** (viser l'idéal futur), **C2** (communication de repositionnement), **B3** (modifier une marque ou en lancer une nouvelle).

Le mécanisme doit faire ressentir l'arbitrage central de Markstrat :
- la **R&D** change la réalité du produit : c'est lent (au moins une période), coûteux et durable ;
- la **publicité de positionnement** change la perception : c'est immédiat, borné par la crédibilité, plus difficile pour une marque déjà très connue, et l'effet s'érode sans entretien ;
- **sur-promettre** se paie : la déception réduit la fidélité.

## 2. Comportement observable attendu

- La perception d'une marque reflète d'abord ses caractéristiques réelles. La relation « valeur physique → perception » est visible dans les études, presque linéaire tant que personne ne communique fortement.
- Une campagne avec objectifs perceptuels rapproche la perception de la cible fixée, en partie seulement chaque année. Elle est plus efficace avec :
  - une part de voix élevée ;
  - un budget de recherche publicitaire de 10 à 15 % du budget publicitaire ;
  - un message simple (1 dimension plutôt que 2) ;
  - une cible pertinente pour les segments visés ;
  - une marque encore peu connue.
- La publicité ne peut pas éloigner durablement la perception de la réalité de plus d'environ 1 point sur 7. Sans entretien, la perception revient vers la réalité.
- Après une modification R&D, une marque **connue** met du temps à être perçue à sa nouvelle position ; une **nouvelle** marque est perçue tout de suite à sa position réelle, mais part sans notoriété.
- Sur-revendiquer un attribut monotone (sécurité, précision…) au-delà de la réalité déçoit les clients : leur fidélité baisse l'année suivante.

## 3. Variables

| Variable | Sens | Unité | Origine |
|---|---|---|---|
| x_{b,k,t} | valeur physique de l'attribut k de la marque b | unité de l'attribut | M06 (projet R&D de base) |
| o_{b,k,t} = f_k(x_{b,k,t}) | **ancre objective** : position « vraie » sur l'échelle perceptuelle | 1–7 | M02 |
| B_{b,k,t} | **perception de base** : ce que le marché croit être la réalité | 1–7 | état M02 |
| Δ_{b,k,t} | **décalage publicitaire** : effet cumulé de la communication | points d'échelle | état M02 |
| q_{b,k,t} = clip(B + Δ, 1, 7) | **perception** utilisée par M01 | 1–7 | sortie |
| G_{b,t} | **écart de promesse** (sur-revendication) | ≥ 0 | sortie → M01 (t+1) |
| Ax_{b,a,t} | coordonnées sur les axes de la carte perceptuelle | −10 à +10 | sortie → M09 |
| Décisions | objectif perceptuel (≤ 2 dimensions, sémantiques ou axes), budget média M_b, part de recherche publicitaire rs_b, répartition par segment | — | décision |
| ā_{b,t−1} | notoriété moyenne de b sur le marché (pondérée par la taille des segments) | [0,1] | M03 (t−1) |

## 4. Équations

### 4.1 Fonctions physique → perception (f_k)

Une fonction fixe par attribut, propre au scénario, cachée aux équipes mais **reconstructible** à partir des études (nuage « valeur physique / perception » des marques commercialisées, comme dans Markstrat).

| Attribut | Forme de f_k |
|---|---|
| Indices 1–10 (raisonnement, ton, prudence, sécurité, autonomie, vitesse, conformité) | linéaire : 1 + 6·(x − 1)/9 |
| Mémoire de contexte (8–1 000 k tokens) | logarithmique : 1 + 6·ln(x/8)/ln(1000/8) |
| Précision (20–90 %) | linéaire sur la plage |
| Intégrations (3–40) | concave : 1 + 6·√((x − 3)/37) |

Les formes non linéaires sont un choix de game design : elles enseignent les **rendements perceptuels décroissants** (passer de 500 k à 1 000 k tokens se perçoit moins que de 8 k à 16 k).

### 4.2 Perception de base : apprentissage de la réalité

```
Nouvelle marque, ou marque sans notoriété :  B_{b,k,t} = o_{b,k,t}
Sinon :  B_{b,k,t} = B_{b,k,t−1} + u_{b,t} · ( o_{b,k,t} − B_{b,k,t−1} )

u_{b,t} = u_0 + (1 − u_0) · Π_{b,t} · Qm_{b,t} · 1[campagne d'information]
```

- u_0 est la vitesse d'apprentissage spontanée (usage, bouche-à-oreille ; ≈ 0,4 par an).
- Une campagne qui accompagne une modification produit (objectif perceptuel = nouvelle réalité) accélère l'ajustement. C'est la recommandation de Markstrat : accompagner toute modification d'une campagne cohérente.
- Pour une marque inchangée, o est constant et B converge vers o : les écarts hérités s'effacent.

### 4.3 Pression publicitaire et qualité du message

**Pression relative**, à partir de la part de voix sur le marché :

```
Π_{b,t} = Hill( M_b / M̄_t ; 1 , n_Π ) = (M_b/M̄)^{n_Π} / ( 1 + (M_b/M̄)^{n_Π} )
M̄_t = dépense média moyenne par marque commercialisée sur le marché
```

Une marque qui dépense la moyenne obtient Π = 0,5. Doubler la moyenne donne environ 0,8 (avec n_Π = 2) : les rendements sont décroissants (fonction de Hill, Jin et al. 2017).

**Qualité du message**, à partir de la recherche publicitaire et de la cohérence de la cible :

```
Qm_{b,t} = Hill( rs_b ; r_50 , n_Q ) · Coh_{b,t}
Coh_{b,t} = c_min + (1 − c_min) · exp( − Σ_s τ_{b,s} · ‖ T_b − z̄_{s} ‖² / h_c² )
```

- rs_b est la part de recherche publicitaire dans le budget publicitaire total de b. Avec r_50 ≈ 0,08 et n_Q = 2 : rs = 4 % donne Qm ≈ 0,2 ; rs = 12 % donne Qm ≈ 0,7. Cela restitue le repère de Markstrat (4 à 8 % pour entretenir, 10 à 15 % pour repositionner).
- τ_{b,s} est la répartition du budget de b par segment ; T_b la cible perceptuelle ; z̄_s l'idéal moyen du segment. Viser une position que les segments ciblés ne veulent pas dégrade le message (c_min ≈ 0,5).

### 4.4 Frein de familiarité

```
F_{b,t} = 1 − χ · ā_{b,t−1}       (χ ≈ 0,6)
```

Une marque connue de tous est plus difficile à repositionner (manuel Markstrat, chap. VI). La notoriété utilisée est celle de t−1 (T6).

### 4.5 Déplacement publicitaire (objectifs perceptuels)

Soit D_b l'ensemble des dimensions visées (|D_b| ≤ 2) et T_b la cible.

**Objectif sur une échelle sémantique k** : écart désiré g_k = T_{b,k} − (B_{b,k,t} + Δ_{b,k,t−1}).

**Objectif sur un axe a de la carte perceptuelle** : la cible est traduite en déplacement d'attributs le long des **saturations** L_{a,·} de l'axe (déplacement de norme minimale) :

```
g_· = L_{a,·}ᵀ · ( T_{b,a} − Ax_{b,a} ) / ‖L_{a,·}‖²
```

Un objectif sur un axe déplace donc **plusieurs attributs à la fois**, comme dans Markstrat. Le prix n'est pas déplaçable par la publicité : la composante prix d'un axe est ignorée dans g.

**Fraction réalisée dans l'année** :

```
φ_{b,t} = φ_max · Π_{b,t} · Qm_{b,t} · F_{b,t} · σ_{|D_b|}       avec σ_1 = 1 ; σ_2 = 0,7 (dilution du message)
```

**Mise à jour du décalage**, avec retour vers la réalité et borne de crédibilité :

```
Δ_{b,k,t} = clip( (1 − r_k) · Δ_{b,k,t−1} + φ_{b,t} · g_k ,  −Δ^max_k , +Δ^max_k )
```

- r_k est le taux annuel de retour vers la réalité sans entretien (≈ 0,3).
- Δ^max_k est la borne de crédibilité : ≈ 1,0 point pour les attributs à optimum intérieur ou nominaux, ≈ 0,6 point pour les attributs monotones (sur-revendication plus vite démasquée).
- Sans objectif perceptuel, g = 0 : le décalage s'érode.

**Perception finale** : q_{b,k,t} = clip(B_{b,k,t} + Δ_{b,k,t}, 1, 7).

### 4.6 Écart de promesse (déception)

Sur les attributs monotones (ceux où « plus » est attendu), on mesure la sur-revendication pondérée par l'importance moyenne du marché :

```
G_{b,t} = Σ_{k monotones} ω̄_{m,k} · max(0, q_{b,k,t} − o_{b,k,t})
```

G est transmis à M01, qui réduit l'inertie de la marque en t+1 : γ × max(0, 1 − ϑ·G). La sous-revendication n'est pas pénalisée.

### 4.7 Axes de la carte perceptuelle

La carte « MDS » de l'étude (M09) est obtenue par un vrai MDS non métrique sur des dissimilarités d'échantillon, puis **tournée (Procrustes) vers des axes de référence nommés**, pour rester lisible et stable d'une période à l'autre. Les axes de référence sont des combinaisons linéaires fixes des perceptions et du log-prix, sur une échelle −10 à +10 (différente de celle de Markstrat) :

| Marché | Axe | Composantes principales (saturations L) |
|---|---|---|
| Dialoq | **Accessibilité** | prix (−), ton chaleureux (+) |
| Dialoq | **Puissance** | profondeur de raisonnement (++), mémoire (+) |
| Dialoq | **Confiance** | sécurité des données (++), prudence (+) |
| Codeq | **Accessibilité** | prix (−), vitesse (+) |
| Codeq | **Autonomie** | autonomie (++), précision (+) |
| Codeq | **Maîtrise** | conformité (++), intégrations (+) |

Les saturations exactes sont des paramètres de scénario ; l'étude MDS en publie une estimation (tableau d'influence des caractéristiques sur les axes, comme dans Markstrat).

### 4.8 Précisions d'implémentation (D19)

- ā (frein de familiarité) et ω̄_{m,k} (écart de promesse) sont des moyennes sur les segments du marché, pondérées par leur population M_{s,t}.
- L'indicatrice de campagne de §4.2 vaut 1 pour les attributs visés (directement, ou par une saturation non nulle de l'axe visé).
- Objectif sur un axe : ‖L_{a,·}‖² ne compte que les attributs ; la cible et la position de l'axe sont lues sur la carte (−10 à +10).
- Cohérence d'une cible d'axe : écart à la position de l'idéal du segment sur cet axe, ramené à l'échelle 1–7 (facteur 6/20).
- Axes : Ax_{b,a} = clip( Σ_k L_{a,k}(q_{b,k} − 4) + L_{a,prix} · ln(p_b / p_ref,m) , −10, 10 ), avec p_ref,m la moyenne géométrique des prix idéaux des segments du marché, pondérée par la population.
- Période 0 : B = o, Δ = 0 (q = o) ; G = 0.

## 5. Paramètres

| Paramètre | Sens | Classe | Valeur indicative |
|---|---|---|---|
| f_k | fonctions physique → perception | S | §4.1 |
| u_0 | apprentissage spontané de la réalité | E | 0,4 / an |
| n_Π | forme de la réponse à la part de voix | L (forme) / E | 2 |
| r_50, n_Q | réponse à la recherche publicitaire | E | 0,08 ; 2 |
| c_min, h_c | cohérence de la cible | E | 0,5 ; à calibrer |
| χ | frein de familiarité | E | 0,6 |
| φ_max | fraction maximale de rapprochement par an | E | 0,6 |
| σ_2 | dilution d'un message sur 2 dimensions | E | 0,7 |
| r_k | retour annuel vers la réalité | E | 0,3 |
| Δ^max_k | borne de crédibilité | E | 1,0 (intérieur) ; 0,6 (monotone) |
| ϑ | effet de la déception sur l'inertie (dans M01) | E | à calibrer |
| L_{a,k} | saturations des axes | S | §4.7 |

## 6. Interactions et ordre d'exécution

Position : **étape 4** (ordre canonique : `05-graphe-causal.md` §2). Entrées : projets R&D actifs (M06, étape 3), décisions publicitaires de toutes les marques (part de voix calculée sur les budgets média M_b décidés, et non sur une sortie de M03), notoriété en t−1 (M03), idéaux de segment en t (M10, étape 1). Sorties : q vers M01 (étape 8) ; Ax vers M09 ; G vers M01 en t+1.

M03 (étape 5) utilise les **mêmes** budgets publicitaires pour la notoriété. Il n'y a pas de double comptage : M02 ne traite que l'effet sur le **contenu perçu**, M03 l'effet sur la **notoriété** et la demande de catégorie. La part de recherche publicitaire améliore les deux (efficacité du média dans M03, qualité du message ici), conformément à Markstrat.

## 7. Risques d'exploitation et garde-fous

| Exploit potentiel | Garde-fou |
|---|---|
| Tout repositionner par la publicité, sans R&D | Borne Δ^max, érosion r, frein de familiarité, coût publicitaire |
| Sur-promettre la sécurité ou la précision | Δ^max plus faible sur les attributs monotones ; déception G → perte de fidélité ; événement réglementaire possible (M10) |
| Message à 2 dimensions systématique | Dilution σ_2 |
| Petite marque qui « vole » une position par un pic de dépense | Réponse saturante Π ; retour vers la réalité ; coût |
| Lancer des marques neuves en boucle pour profiter d'une perception immédiatement juste | Notoriété nulle au lancement (M03), coûts de lancement, plafond de 5 marques |

## 8. Tests

- **Neutralité** : sans publicité et sans modification, Δ → 0 et B → o (convergence géométrique de raison 1 − r et 1 − u_0).
- **Bornes** : |Δ| ≤ Δ^max ; q ∈ [1,7] ; G ≥ 0.
- **Monotonies** : toutes choses égales, φ est croissant en budget média relatif, en part de recherche (jusqu'à saturation) et en cohérence ; décroissant en notoriété ; plus élevé avec 1 dimension qu'avec 2.
- **Cas Markstrat** : à notoriété moyenne et dépense égale à la moyenne, rs = 12 % rapproche nettement plus que rs = 4 % (au moins 2 fois).
- **Modification produit** : une marque à forte notoriété modifiée sans campagne n'atteint pas 80 % de sa nouvelle position en 1 an ; avec campagne cohérente, si.
- **Axe MDS** : un objectif sur un axe déplace les attributs proportionnellement à leurs saturations ; le prix n'est jamais déplacé.
- **Déterminisme** : aucun aléa dans M02 (l'aléa des études est dans M09).

## 9. Visibilité

| Élément | Visible ? |
|---|---|
| f_k, B, Δ, Π, Qm, F, φ, Δ^max, G | **Non** (console enseignant) |
| Perceptions moyennes, idéaux moyens, importances | Étude échelles sémantiques (échantillon, avec erreur) |
| Relation physique → perception | Graphiques de l'étude échelles sémantiques (marques commercialisées) |
| Carte perceptuelle, saturations estimées, évolution des idéaux | Étude MDS |
| Dimensions communiquées et qualité de message des concurrents | Étude veille publicitaire (estimations) |
| Retours du coach (« pas d'objectif perceptuel », « recherche publicitaire trop faible »…) | Rapport privé (masquable) |

## Références

- Hauser, J. R., & Shugan, S. M. (1983). Defensive marketing strategies. *Marketing Science*, 2(4).
- Jin, Y., Wang, Y., Sun, Y., Chan, D., & Koehler, J. (2017). Bayesian methods for media mix modeling with carryover and shape effects. Google Inc.
- Kruskal, J. B. (1964). Multidimensional scaling by optimizing goodness of fit to a nonmetric hypothesis. *Psychometrika*, 29(1).
- Larréché, J.-C., & Gatignon, H. *Markstrat Participant Handbook* (édition Digital 2023), chap. VI (positionnement et R&D), pour le comportement observable de référence.
- Shocker, A. D., & Srinivasan, V. (1979). Multiattribute approaches for product concept evaluation and generation. *Journal of Marketing Research*, 16(2).
