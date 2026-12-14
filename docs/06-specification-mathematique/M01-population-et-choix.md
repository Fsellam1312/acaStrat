# M01 — Population et modèle de choix

> Statut : **v0.3** (2026-12-14) : terme de prix corrigé (D17), état initial précisé (D18), disponibilité de la marque de l'an passé (D21). Fiche la plus structurante du moteur : elle transforme l'offre (produits, prix, notoriété, distribution, capacité) en demande et en ventes par marque, segment et canal.
> Décisions amont : journal Q2, Q3, Q9, Q16, T1, T5, T6 (`01-journal-grilling.md`).

## 1. Intention pédagogique

Objectifs servis (`03-objectifs-pedagogiques.md`) : **B1, B2, B3, C1, C3** (principalement), A1 et A3 (via les études qui échantillonnent cette population), D1 (demande → capacité).

Le modèle doit faire émerger, sans les coder directement :
- la **pédagogie du positionnement** : la part d'une marque décroît avec sa distance perçue au besoin du segment ;
- l'**hétérogénéité** des clients : un segment n'est pas un individu moyen ;
- la **cannibalisation réaliste** : une marque prend d'abord des ventes aux marques qui lui ressemblent ;
- l'**élasticité-prix** comme propriété émergente, dans les fourchettes publiées ;
- le **rôle de filtre** de la notoriété et de la distribution : on n'achète pas ce qu'on ne connaît pas ou ne trouve pas ;
- la **fidélité** comme coût de changement, et non comme règle arbitraire ;
- la **taille de marché qui réagit à l'offre**, grâce à l'option de non-achat.

## 2. Comportement observable attendu (point de vue étudiant)

- Plus une marque est perçue proche de ce que veut un segment, plus elle y vend. Être « trop » sur un attribut à optimum intérieur pénalise autant qu'être « pas assez ».
- Sur les attributs « plus c'est mieux » (mémoire, sécurité, précision…), dépasser l'attente rapporte peu, être en dessous coûte cher.
- Un prix au-dessus du prix attendu par le segment fait fortement fuir. Un prix très en dessous rapporte peu et inquiète les segments qui associent prix et qualité. Au-delà de ce que chaque client est prêt à payer, il n'achète pas.
- Une marque inconnue ou absente des canaux où le segment achète vend peu, même si elle est excellente.
- Les clients d'une marque lui restent partiellement fidèles d'une année à l'autre ; un concurrent nettement meilleur les récupère en 2 à 3 ans.
- Si l'offre est globalement mauvaise ou chère, une partie du marché se reporte sur les alternatives gratuites : le marché « rétrécit ».
- Multiplier des marques identiques augmente un peu la part totale, mais beaucoup moins que proportionnellement.
- Une rupture de capacité fait perdre des ventes ; une partie des clients se reporte sur leur deuxième choix.

## 3. Variables

### 3.1 Indices

| Symbole | Sens |
|---|---|
| m | marché (Dialoq, Codeq) ; les marchés sont indépendants (Q3), M01 s'exécute par marché |
| s | segment du marché m |
| i | archétype de consommateur (individu type) du segment s, i = 1..N_s |
| b, j | marques commercialisées sur m pendant la période ; 0 = option de non-achat |
| k | attribut perçu (5 attributs, échelle 1–7) |
| c | canal (Direct, Magasins d'applications, Grands comptes, Intégrateurs) |
| t | période |

### 3.2 Entrées

| Variable | Unité | Source |
|---|---|---|
| P_{s,t} : potentiel du segment (sièges-année susceptibles d'être achetés) | sièges | M05 |
| q_{b,k,t} : perception de l'attribut k de la marque b | échelle 1–7 | M02 |
| p_{b,t} : prix conseillé de la marque | € / siège-année | décision |
| δ_c : remise moyenne pratiquée par le canal c | % | scénario |
| a_{s,b,t} : notoriété de b dans s (proportion) | [0,1] | M03 |
| Act_{b,s,t} : activation (digital payant, budget commercial digital) | [0,1] | M03 |
| cov_{b,c,t} : couverture de distribution de b dans c | [0,1] | M04 |
| V0_{s,t} : attrait de l'option extérieure (alternatives gratuites, non-adoption) | utilité | M05 / M10 |
| \bar z_{s,k,t}, \hat p_{s,t} : points idéaux moyens du segment (attributs, prix) | 1–7 ; € | M10 (dérive) |
| R_{b,t} : intensité de l'initiative « réussite client » de b | [0,1] | décision (initiatives) |
| G_{b,t−1} : écart de promesse (sur-revendication perçue) | ≥ 0 | M02 (t−1) |
| H_{i,j,t-1} : répartition de l'archétype i par marque achetée en t−1 (état) | proportion | M01 (t−1) |
| K_{b,t} : capacité de service disponible pour b | sièges | M07 |
| Statut de conformité de b et règle réglementaire en vigueur (seuil, périmètre, sanction) | booléen par segment | M06 (étape 3) et M10 : une marque non conforme est exclue de la considération dans le périmètre (sanction a) |

### 3.3 Sorties

| Variable | Usage |
|---|---|
| D_{b,s,c,t} : demande non contrainte (« intentions ») | M07 (ajustement ±20 %), M09 (enquêtes) |
| Q_{b,s,c,t} : ventes réalisées après contrainte de capacité | M08, rapports |
| L_{b,t} : ventes perdues pour cause de capacité | rapports, coach |
| H_{i,·,t} : nouvel état de fidélité | M01 (t+1) |
| Composantes d'utilité par marque et segment | M11 (décomposition causale), M09 (études) |

## 4. Équations

### 4.1 Population synthétique (initialisation du scénario, une seule fois)

Chaque segment est représenté par N_s archétypes (défaut **N_s = 1 024**, une puissance de 2 qui équilibre la séquence de Sobol) de poids égaux w_i = 1/N_s. Chaque archétype porte des **écarts individuels fixes**, tirés une fois pour toutes :

- écart d'idéal sur chaque attribut : e_{i,k} ~ N(0,1) ;
- écart d'importance sur chaque attribut et sur le prix : η_{i,k} ~ N(0,1) ;
- écart de prix de réserve : ζ_i ~ N(0,1).

Les tirages utilisent une **séquence quasi aléatoire** (Sobol brouillée, `scipy.stats.qmc`), transformée par la fonction quantile normale et initialisée par `SeedSequence(graine_scenario, "population", m, s)`. Cela réduit fortement le bruit de simulation à N donné (Train 2009, chap. 9). Les écarts individuels ne sont **jamais retirés** : la dérive des besoins (M10) déplace les moyennes de segment, pas les individus.

Paramètres individuels à la période t :

```
idéal         z_{i,k,t} = clip( z̄_{s,k,t} + σ_{s,k} · e_{i,k} , 1 , 7 )
importance    ω_{i,k}   = ω̄_{s,k} · exp( τ_s · η_{i,k} − τ_s²/2 )        (log-normale, moyenne ω̄)
prix idéal    p̂_{i,t}   = p̂_{s,t}  (commun au segment)
prix réserve  p^max_{i,t} = p̂_{s,t} · exp( μ^R_s + σ^R_s · ζ_i )
```

### 4.2 Écart perçu sur les attributs

Une **forme unique asymétrique** couvre les trois types d'attributs (idéal intérieur, nominal, monotone) :

```
d_{i,b,k} = ( max(0, z_{i,k} − q_{b,k}) )² + λ_{s,k} · ( max(0, q_{b,k} − z_{i,k}) )²
```

- λ = 1 : **attribut à optimum intérieur ou nominal** (profondeur de raisonnement, ton, prudence ; autonomie, vitesse). Trop pénalise autant que pas assez, comme dans Markstrat.
- λ ≈ 0,05–0,2 : **attribut monotone** (mémoire, sécurité ; précision, intégrations, conformité). Être au-dessus de l'idéal n'apporte presque rien de plus ; l'idéal se lit alors comme « l'attente minimale ».

Cette forme rejoint la logique de Kano (attributs de base contre attributs neutres au-delà du seuil). Pour un attribut monotone, l'arbitrage coût/attrait est porté par le coût de service (T2, M07), et non par l'utilité.

### 4.3 Écart de prix

Prix effectif moyen payé par le segment : **p̃_{b,s} = p_b · Σ_c π_{s,c} (1 − δ_c)**, où π_{s,c} est la préférence de canal du segment.

```
x = ln( p̃_{b,s} / p̂_{s,t} )
d^prix_{i,b} = β^↑_s · max(0, x)  −  β^↓_s · max(0, −x)          (forme linéaire à coude, D17)
β^↓_s = (1 − σ^Q_s) · β^↑_s / ratio_beta_prix
```

- Au-dessus du prix attendu, l'écart est une **perte** ; en dessous, un **gain**, plus faible : être au-dessus du prix attendu coûte plus que d'être en dessous ne rapporte (ratio ≈ 2). C'est l'**aversion à la perte autour d'un prix de référence** (Kahneman & Tversky 1979 ; Hardie, Johnson & Fader 1993 ; Kalyanaram & Winer 1995). L'utilité décroît avec le prix partout, avec une pente plus forte au-dessus du prix idéal.
- σ^Q_s mesure la lecture du prix comme un **signal de qualité** (Grands comptes, Indépendants exigeants). À σ^Q = 0, un prix bas est un gain ; à σ^Q = 1, ni gain ni perte ; au-delà de 1, un prix trop bas devient une perte et dégrade l'attrait.
- *Correction (D17)* : la version 0.1 de la fiche utilisait une pénalité quadratique des deux côtés. Elle rendait tout prix inférieur au prix idéal pénalisant pour tous les segments, et la demande d'une marque bon marché croissait avec son prix.
- **Prix de réserve** : si p̃_{b,s} > p^max_i, la marque b est **exclue** pour l'archétype i. La demande agrégée décroît alors continûment avec le prix, grâce à la dispersion des p^max_i.

### 4.4 Utilité systématique

Pour l'archétype i ayant acheté la marque j en t−1 (j = 0 s'il n'a rien acheté) :

```
V_{i,b | j} = − Σ_k ω_{i,k} · d_{i,b,k}  −  ω_{i,prix} · d^prix_{i,b}
              + γ_{s,b} · 1[b = j]
              + α^act_s · Act_{b,s,t} · 1[b ≠ j]
              − θ_s · CF_{b,s}

V_{i,0 | j} = V0_{s,t} + γ_{s,0} · 1[j = 0]
```

- **Inertie** γ (Guadagni & Little 1983) : coût de changement et fidélité. Elle est modulée par le levier de fidélisation et par la **déception** (écart entre promesse et réalité, calculé par M02 en t−1) : **γ_{s,b} = γ_s · (1 + ρ · R_b) · max(0, 1 − ϑ · G_{b,t−1})**. Elle s'applique aussi au non-achat (γ_{s,0}) pour représenter l'inertie de non-adoption.
- **Activation** (performance marketing, M03 §4.4) : bonus immédiat, sans persistance, réservé aux non-clients de b ; il convertit une demande existante sans créer de notoriété. α^act ≤ 0,3.
- **Facteur de similarité** CF (C-logit, Cascetta et al. 1996), garde-fou contre la multiplication de marques identiques :

```
CF_{b,s} = ln Σ_{j ∈ marques} S_{b,j,s}^ψ ,   S_{b,j,s} = exp( − Dist_s(b,j)² / h_s² )   (S_{b,b} = 1)
Dist_s(b,j)² = Σ_k ω̄_{s,k} (q_{b,k} − q_{j,k})² + ω̄_{s,prix} (ln p̃_b − ln p̃_j)²
```

Une marque isolée a CF = 0 ; deux clones parfaits ont CF = ln 2 chacun. Avec θ·ψ calibré, deux clones obtiennent ensemble **1,2 à 1,4 fois** la part d'une marque seule au lieu de 2 fois. La stratégie multi-marques (barrière à l'entrée, voulue par Markstrat) reste donc possible, mais bornée.

### 4.5 Choix : canal, considération, logit

Le consommateur achète dans un canal c selon sa préférence π_{s,c} (pas de report entre canaux en V1). Dans ce canal, une marque n'entre dans son ensemble de considération que s'il la connaît **et** si elle y est disponible. On utilise la **forme attraction pondérée par la considération**, approximation standard qui évite d'énumérer les 2^B ensembles possibles :

```
c_{i,b,c | j} = A_{s,b|j} · cov_{b,c} · 1[ p̃_{b,s} ≤ p^max_i ]
A_{s,b|j} = 1 si b = j (on connaît la marque achetée l'an passé), sinon a_{s,b}

P_{i,b | j,c} = c_{i,b,c|j} · exp(μ_s V_{i,b|j})  /  ( exp(μ_s V_{i,0|j}) + Σ_l c_{i,l,c|j} · exp(μ_s V_{i,l|j}) )
```

- μ_s est le **paramètre d'échelle** du segment (niveau d'information). Un μ élevé correspond à un segment bien informé, qui choisit nettement la meilleure option ; un μ faible, à un segment peu informé, aux choix plus dispersés.
- Dans le canal Direct, la couverture vaut 1 pour toute marque commercialisée.
- Les calculs se font en log-somme-exp pour la stabilité numérique.
- **Disponibilité de la marque achetée l'an passé (D21).** La forme d'attraction rend une option dominante presque insensible à sa couverture : un client fidèle rachèterait sa marque même absente de 60 % des points de vente. Pour l'état j = b, la disponibilité de b est donc traitée exactement : avec la probabilité cov_{b,c}, b est présente et le choix suit la formule ci-dessus (avec c_{i,b,c|b} = 1) ; sinon le client choisit parmi les autres options. En notant E_b = exp(μ_s V_{i,b|b}) · 1[p̃_b ≤ p^max_i] et R = exp(μ_s V_{i,0|b}) + Σ_{l≠b} c_{i,l,c|b} exp(μ_s V_{i,l|b}) :

```
P_{i,b|b,c} = cov_{b,c} · E_b / (R + E_b)
P_{i,l|b,c} = c_{i,l,c|b} · exp(μ_s V_{i,l|b}) · [ cov_{b,c} / (R + E_b) + (1 − cov_{b,c}) / R ]      (l ≠ b, non-achat compris)
```

  Avec cov = 1, on retrouve la formule générale. Les autres marques restent sous la forme d'attraction (énumérer les 2^B ensembles serait trop coûteux) : l'erreur de cette forme est la plus grande pour l'option dominante, qui est ici traitée exactement.

**Probabilité de l'archétype** (agrégation sur l'état et le canal) :

```
P_{i,b,t} = Σ_j H_{i,j,t−1} · Σ_c π_{s,c} · P_{i,b | j,c}
```

**Demande non contrainte** :

```
D_{b,s,c,t} = P_{s,t} · Σ_i w_i · Σ_j H_{i,j,t−1} · π_{s,c} · P_{i,b|j,c}
```

Coût de calcul : N × (B+1) × B × C ≈ 1 000 × 26 × 25 × 4 ≈ 2,6 × 10⁶ opérations par segment, ce qui est négligeable avec NumPy.

### 4.6 Contrainte de capacité et second choix

1. M07 fournit le plafond de sièges servables **K_b = 1,2 · Pl_b** (plan de capacité + 20 %, transposition de l'ajustement automatique de Markstrat ; parc propre et cloud confondus).
2. Si D_b ≤ K_b : Q = D. Sinon, on applique un taux de service **κ_b = K_b / D_b**, identique pour tous les segments et canaux. La demande non servie est U_{b,s,c} = (1 − κ_b) D_{b,s,c}.
3. **Second choix, en une seule passe** : chaque archétype non servi re-choisit parmi les autres marques selon P_{i,l} / (1 − P_{i,b}), par propriété du logit à ensemble de considération inchangé. Le résultat est ajouté à la demande des autres marques, dans la limite de leur capacité résiduelle. Le reste est **perdu** (reporté sur l'option extérieure).
4. L_b = demande non servie de b. La part reportée est créditée aux marques concurrentes.

Pas d'itération supplémentaire : le calcul est borné et déterministe (T6).

### 4.7 Mise à jour de l'état de fidélité

**Période 0** (D18) : V0 est calibré pour que la part d'acheteurs égale la pénétration de référence du segment (M05 §4.2), et H est la **distribution stationnaire** de la chaîne de fidélité de chaque archétype face à l'offre initiale (le non-achat étant accessible depuis tout état, elle est unique).

**Périodes suivantes** :

```
H_{i,b,t} = part de l'archétype i servie par b en t (après contrainte et report)
H_{i,0,t} = 1 − Σ_b H_{i,b,t}
```

- Un **client non servi** n'acquiert pas d'inertie envers la marque désirée.
- **Marque retirée** : sa masse H passe à j = 0.
- **Marque modifiée** (même nom, nouveau projet R&D) : elle conserve son inertie, comme dans Markstrat, où la notoriété est conservée.
- **Nouvelle marque** : elle part de H = 0.

## 5. Paramètres

Classes : **L** = littérature (ordre de grandeur), **S** = donnée de scénario, **E** = coefficient d'équilibrage. Toutes les valeurs vivent dans `07-registre-parametres.yaml`.

| Paramètre | Sens | Classe | Valeur indicative / plage |
|---|---|---|---|
| N_s | archétypes par segment | E (technique) | 1 024 (test de convergence §8) |
| z̄_{s,k,0}, σ_{s,k} | idéal moyen et dispersion | S | σ ∈ [0,3 ; 1,2] sur l'échelle 1–7 |
| ω̄_{s,k}, τ_s | importances et hétérogénéité | S / E | τ ∈ [0,2 ; 0,6] |
| λ_{s,k} | asymétrie au-dessus de l'idéal | S | 1 (intérieur) ; 0,05–0,2 (monotone) |
| p̂_{s,0} | prix idéal | S | par segment |
| β^↑_s, β^↓_s | asymétrie prix | L (sens) / E (valeur) | β^↑/β^↓ ≈ 2 (aversion à la perte ≈ 2 : Kahneman & Tversky) |
| σ^Q_s | prix lu comme signal de qualité | S | 0 (Grand public, Étudiants, PME) ; 0,5 à 1,5 (Indépendants, Grands comptes) |
| μ^R_s, σ^R_s | distribution des prix de réserve | S / E | médiane ≈ 1,3 à 2 fois p̂ |
| ω_{prix} | importance du prix | E | calibrée pour l'élasticité cible (§8) |
| γ_s, γ_{s,0}, ρ, ϑ | inertie, effet du levier de fidélisation, effet de la déception | E | γ tel qu'un concurrent nettement supérieur reprenne 50 % des clients en 2 à 3 ans |
| θ_s, ψ, h_s | facteur de similarité | E | 2 clones = 1,2 à 1,4 fois une marque seule |
| μ_s | échelle (niveau d'information) | S / E | segments informés > segments peu informés |
| π_{s,c} | préférences de canal | S | habitudes d'achat |
| δ_c | remises par canal | S | 0 à 10 % |

### Correspondance avec les caractéristiques de segment du cahier des charges

| Caractéristique demandée | Paramètre(s) |
|---|---|
| Taille, taux de croissance | P_{s,t} (M05) |
| Pouvoir d'achat, disposition à payer | p̂_s, p^max (μ^R, σ^R) |
| Sensibilité au prix | ω_{prix}, β^↑, β^↓ |
| Sensibilité à la marque | notoriété (M03) ; capital-marque au-delà de la notoriété : point d'extension V2 (terme ξ_b) |
| Sensibilité à la publicité | M03 (réponse de la notoriété et des perceptions) |
| Fidélité, propension à changer, coûts de changement | γ_s, ρ |
| Préférences produit | z̄, σ, ω̄, λ |
| Canaux de distribution privilégiés | π_{s,c} |
| Canaux d'acquisition privilégiés | habitudes médias (M03) |
| Fréquence d'achat | licence annuelle (Q2) : une décision par période |
| Sensibilité aux innovations | dérive des idéaux (M10), diffusion sur Codeq (M05) |
| Sensibilité environnementale / éthique | transposée en sécurité / conformité (attributs) |
| Comportements de recommandation | bouche-à-oreille (M05) |
| Niveau d'information | μ_s ; bruit de perception (M02) |
| Hétérogénéité interne | σ_{s,k}, τ_s, σ^R_s |

## 6. Interactions et ordre d'exécution

Position : **étape 8** de la période (ordre canonique : `05-graphe-causal.md` §2). Le calcul se fait après M10 (idéaux et V0), M02 (perceptions), M03 (notoriété), M04 (couverture) et M05 (potentiel), et avant M07 (ajustement de capacité, puis retour en §4.6), M08 (finance) et M09 (études).

L'enchaînement M01 → M07 → M01 §4.6 est **séquentiel et non itératif** : demande, capacité ajustée à ±20 %, rationnement, second choix, fin.

Aucune variable de M01 en t ne modifie une entrée de M01 en t : l'état H et les effets sur la notoriété ne jouent qu'en t+1 (T6).

## 7. Risques d'exploitation et garde-fous

| Exploit potentiel | Garde-fou |
|---|---|
| Inondation de clones (le logit donne à chaque marque son propre terme d'erreur) | Facteur de similarité CF ; coût fixe par marque (publicité, force commerciale) ; plafond de 5 marques |
| Prix plancher pour tout rafler | Règle anti-dumping ; β^↓ pour les segments sensibles au signal de qualité ; marge et budget suivant réduits |
| Verrouillage des clients par l'inertie | γ borné et testé (§8) ; un concurrent supérieur doit pouvoir reprendre les clients |
| Levier de fidélisation surpuissant | Effet ρ·R borné, coût par siège ; rendement décroissant (dans M03 / initiatives) |
| Position « moyenne » qui plaît à tous les segments | Idéaux suffisamment écartés entre segments et λ = 1 sur les attributs à optimum intérieur : la position moyenne est loin de chacun |
| Sur-attribut monotone sans limite | λ faible (pas de récompense) et coût de service croissant (T2) |
| Rupture de capacité volontaire (« effet rareté ») | Aucun bénéfice de rareté modélisé : seulement des ventes perdues et pas d'inertie acquise |

## 8. Tests

**Unitaires et propriétés (Hypothesis)**
- Les probabilités sont dans [0,1] et la somme des marques et du non-achat vaut 1 pour chaque (i, j, c).
- La demande est monotone décroissante dans le prix propre et croissante dans la notoriété et la couverture propres, toutes choses égales.
- Une marque à notoriété nulle sans clients en t−1 a une demande nulle.
- Ventes ≤ capacité ; ventes + pertes + reports = demande (conservation de la masse).
- Déterminisme : même graine → résultats identiques au bit près ; des graines différentes ne changent que la population.

**Faits stylisés (calibration continue)**
- **Élasticité-prix propre** (différence finie de 1 %), moyenne sur les marques en scénario de référence : entre **−1,5 et −3,5** (Bijmolt et al. 2005 : moyenne −2,62). Plus élevée en valeur absolue pour Grand public et Étudiants ; plus faible pour Grands comptes (cible de −0,5 à −1,5, à documenter comme hypothèse B2B).
- **Substitution non proportionnelle** : un nouvel entrant positionné près de A prend à A au moins 2 fois plus de part relative qu'à une marque C éloignée.
- **Clones** : 2 marques identiques = 1,2 à 1,4 fois la part d'une seule.
- **Inertie** : face à un concurrent nettement supérieur, la marque installée perd au moins 50 % de ses clients en 3 périodes.
- **Taille de marché** : une hausse générale de 10 % des prix réduit la demande totale (report vers l'option extérieure) d'un ordre de grandeur cohérent avec une élasticité de catégorie inférieure, en valeur absolue, aux élasticités de marque.
- **Positionnement** : à budgets égaux, la part décroît avec la distance pondérée au point idéal (corrélation de rang < −0,8 sur une grille de positions).

**Convergence numérique**
- Écart de part par marque entre N = 1 024 et N = 8 192 archétypes inférieur à 0,5 point.

## 9. Visibilité

| Élément | Visible par les équipes ? |
|---|---|
| Équations, paramètres, archétypes, ω, μ, γ, V0, CF | **Non** (console enseignant uniquement) |
| Idéaux moyens, importances moyennes, perceptions | Via études (échelles sémantiques, MDS), avec erreur d'échantillonnage |
| Utilités partielles | Via l'analyse conjointe (estimation statistique sur échantillon) |
| Intentions d'achat, notoriété | Via l'enquête consommateurs |
| Parts par segment, tailles de segment | Via le panel consommateurs |
| Ventes, parts globales, prix, caractéristiques de toutes les marques | Public (actualités du marché) |
| Ventes perdues par manque de capacité | Rapport privé de l'entreprise |
| Description qualitative du comportement (§2) | Manuel étudiant |

## Références

- Cascetta, E., Nuzzolo, A., Russo, F., & Vitetta, A. (1996). A modified logit route choice model overcoming path overlapping problems. *Proceedings of the 13th International Symposium on Transportation and Traffic Theory*.
- Guadagni, P. M., & Little, J. D. C. (1983). A logit model of brand choice calibrated on scanner data. *Marketing Science*, 2(3).
- Hardie, B. G. S., Johnson, E. J., & Fader, P. S. (1993). Modeling loss aversion and reference dependence effects on brand choice. *Marketing Science*, 12(4).
- Kahneman, D., & Tversky, A. (1979). Prospect theory. *Econometrica*, 47(2).
- Kalyanaram, G., & Winer, R. S. (1995). Empirical generalizations from reference price research. *Marketing Science*, 14(3).
- Bijmolt, T. H. A., van Heerde, H. J., & Pieters, R. G. M. (2005). New empirical generalizations on the determinants of price elasticity. *Journal of Marketing Research*, 42(2).
- Train, K. (2009). *Discrete Choice Methods with Simulation* (2nd ed.), chap. 6 (mixed logit) et 9 (tirages quasi aléatoires).
- Roberts, J. H., & Lattin, J. M. (1991). Development and testing of a model of consideration set composition. *Journal of Marketing Research*, 28(4).
