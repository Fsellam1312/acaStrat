# M04 — Distribution et force commerciale

> Statut : **v0.2** (2026-12-14) : précisions de lecture de l'incrément E4 en §4.7 (journal D22).
> Décisions amont : journal Q8 (4 canaux), Q5 (segments mixtes) ; GDD §5 et §7 ; M01 (couverture, prix effectif) ; M03 (pression publicitaire G, activation).

## 1. Intention pédagogique

Objectifs servis : **C3** (allouer la force commerciale et les canaux selon les habitudes d'achat et les marges), **E1** (couper la force commerciale améliore le résultat à court terme, puis la couverture s'érode), **E2** (retour d'un commercial supplémentaire, estimable par expérimentation), **B1** (on ne sert pas les grands comptes sans force de vente).

Le mécanisme doit faire comprendre :
- qu'un produit **absent du canal** où le client achète ne se vend pas ;
- que la **couverture est un actif** qui se construit lentement et s'érode quand on cesse de l'entretenir ;
- que chaque canal a son **économie** (marge, commission, coût des commerciaux) ;
- que les partenaires **référencent ce qui se vend** et ce qui les rémunère : publicité, dynamique de ventes et marge comptent ;
- l'existence de **conflits de canal** : développer la vente directe irrite les intégrateurs.

## 2. Comportement observable attendu

- **Direct web / app** : toujours disponible. Les ventes dépendent de la notoriété et du budget de performance (M03). Le canal coûte environ 10 % (paiement, infrastructure).
- **Magasins d'applications** : la marque y est listée, mais sa **visibilité** dépend du budget de mise en avant et de ses ventes passées (classement). La commission est d'environ 30 %.
- **Vente grands comptes** : sans commerciaux affectés à la marque, presque aucun grand compte n'achète. Plus de commerciaux = plus de comptes suivis, avec des rendements décroissants.
- **Intégrateurs et places de marché cloud** : les partenaires référencent progressivement la marque grâce aux responsables partenaires, à la publicité et aux ventes. Ils la déréférencent si elle se vend mal, si leur marge baisse ou si la marque les court-circuite en vente directe. Leur marge est d'environ 20 %.
- Les commerciaux se réaffectent librement entre marques et canaux. Augmenter ou réduire l'**effectif total** coûte (recrutement, licenciement), et une recrue n'est pleinement productive qu'à partir de sa deuxième année.

## 3. Variables

### 3.1 Décisions

| Décision | Unité | Contraintes |
|---|---|---|
| F_{b,GC} : commerciaux grands comptes affectés à la marque b | ETP | ≥ 0 |
| F_{b,INT} : responsables partenaires affectés à la marque b | ETP | ≥ 0 |
| Bd^app_b : budget de mise en avant en magasins d'applications | k€ | ≥ 0 |
| Bd^dir_b : budget de performance sur le canal direct | k€ | ≥ 0 ; utilisé par M03 (activation) |
| p_b : prix conseillé | € / siège-année | anti-dumping ; variation ≤ ±30 % (§4.5) |

### 3.2 Paramètres de canal (scénario)

| Canal | Remise moyenne δ_c | Frais ou marge du canal m_c | Plafond de couverture cov^max_c | Nombre d'entités |
|---|---|---|---|---|
| Direct (DIR) | 0 à 5 % (promotions) | ≈ 10 % | 1 | — |
| Magasins d'applications (APP) | ≈ 5 % | ≈ 30 % | 1 (visibilité) | quelques plateformes |
| Grands comptes (GC) | ≈ 15 % (remises négociées) | 0 (coût = ETP) | ≈ 0,9 | ≈ 4 000 comptes cibles |
| Intégrateurs (INT) | ≈ 8 % | ≈ 20 % | ≈ 0,8 | ≈ 1 500 partenaires |

### 3.3 Sorties

| Variable | Usage |
|---|---|
| cov_{b,c,t} | M01 (disponibilité dans le canal) |
| Prix net unitaire par canal pn_{b,c} = p_b (1 − δ_c)(1 − m_c) | M08 (chiffre d'affaires) |
| Coûts de la force commerciale, recrutements, licenciements, budgets digitaux commerciaux | M08 |
| Indicateurs pour le coach et les études (ventes perdues par manque de couverture) | M09, M11 |

## 4. Équations

### 4.1 Effectif, recrutements et productivité

```
F^tot_t = Σ_b ( F_{b,GC} + F_{b,INT} )             (par entreprise)
ΔF = F^tot_t − F^tot_{t−1}

Coût de recrutement  = h · c^FTE · max(0, ΔF)
Coût de licenciement = l · c^FTE · max(0, −ΔF)
Coût annuel de l'effectif = Σ_c c^FTE_c · F_{·,c}      (c^FTE inclut salaire, charges et budget d'animation ; indexé sur l'inflation)

Productivité moyenne de l'effectif :  ψ_t = 1 − (1 − ψ_new) · max(0, ΔF) / F^tot_t
Effectif effectif :  F^eff_{b,c} = ψ_t · F_{b,c}
```

- Comme dans Markstrat, la réallocation entre marques et canaux est gratuite ; seuls les mouvements de l'**effectif total** coûtent (h ≈ 50 %, l ≈ 100 % d'un coût annuel, à calibrer).
- ψ_new ≈ 0,5 : une recrue est à mi-productivité l'année de son arrivée.

### 4.2 Couverture des canaux à force commerciale (GC, INT) et visibilité (APP)

Forme commune : un **stock** qui se construit sous l'effet d'une pression et s'érode par attrition.

```
c̃ = cov_{b,c,t−1} · (1 − δ^att_c · Z_{b,c,t})                                 (attrition)
cov_{b,c,t} = c̃ + (cov^max_c − c̃) · ( 1 − exp( − Ω_{b,c,t} ) )               (conquête)
```

**Pression de conquête** Ω selon le canal :

```
GC  : Ω = β^F_GC · F^eff_{b,GC} / N_GC^ref           + β^G_GC · G_{b,t}
INT : Ω = β^F_INT · F^eff_{b,INT} / N_INT^ref        + β^G_INT · G_{b,t}  + β^pull · Pull_{b,t−1}  + Ini^part_b
APP : Ω = β^B_APP · Bd^app_b / (cpe_dig · N^ref)     + β^pull · Pull_{b,t−1}
```

- G_{b,t} est la pression publicitaire de la marque (M03) : la publicité aide à obtenir le référencement, comme dans Markstrat.
- Pull_{b,t−1} est la **dynamique de ventes** : part de marché de la marque dans le canal en t−1. Les partenaires et les classements favorisent ce qui se vend.
- Ini^part_b est l'effet de l'initiative « Programme partenaires » (M03 §4.7).
- Une marque **nouvelle** part de cov = 0 dans GC et INT ; dans APP, elle part d'une visibilité minimale cov^0_APP. Une marque **modifiée** conserve sa couverture.

**Facteur d'attrition** Z (≥ 1 : plus il est grand, plus on perd de couverture) :

```
Z_{b,c,t} = 1 + μ^F · 1[F_{b,c} = 0 ∧ c ∈ {GC, INT}]
              + μ^m · max(0, (mabs_{b,c,t−1} − mabs_{b,c,t}) / mabs_{b,c,t−1})
              + μ^conf · max(0, s^DIR_{b,B2B,t−1} − s^seuil)                    (INT uniquement)
```

- Une marque sans aucun commercial dans un canal y perd vite sa couverture.
- **Compression de marge** : mabs est la marge absolue du partenaire par siège (p (1 − δ_c) m_c). Une baisse de prix réduit la marge du partenaire et accélère le déréférencement (Markstrat).
- **Conflit de canal** : si la part des ventes B2B de la marque réalisée en direct (s^DIR_{b,B2B}, segments PME et Grands comptes) dépasse un seuil, les intégrateurs déréférencent davantage.

### 4.3 Canal direct

```
cov_{b,DIR,t} = 1 pour toute marque commercialisée
```

Le canal direct n'a pas de couverture à construire. Son volume dépend de la préférence des segments pour ce canal (M01), de la notoriété (M03) et de l'activation, alimentée par Bd^dir_b (M03 §4.4).

### 4.4 Revenu net par canal

```
pn_{b,c,t} = p_b · (1 − δ_c) · (1 − m_c)
```

M01 utilise le prix effectif **côté client** p_b (1 − δ_c). M08 utilise le prix net **côté entreprise** pn. Le prix conseillé est **unique** pour tous les canaux (pas de prix par canal en V1).

### 4.5 Règles de prix (validées à la saisie)

- **Anti-dumping** : pour tout canal c où la marque est vendue, pn_{b,c} ≥ coût unitaire estimé (coût de service par siège de la période précédente, indexé ; M07). Une décision qui viole la règle est **refusée** par le serveur, avec un message explicatif.
- **Variation maximale** : |p_t / p_{t−1} − 1| ≤ 30 %. Au-delà, le prix est **écrêté** automatiquement, avec avertissement préalable (comportement de Markstrat). Une marque nouvelle ou modifiée n'est pas soumise à cette limite l'année de son lancement ou de sa modification.

### 4.6 Validation empirique visée

L'élasticité des ventes d'une marque à son effectif commercial (GC + INT), mesurée par différence finie dans le scénario de référence, doit être de l'ordre de **0,2 à 0,4** pour les marques vendues aux segments B2B (Albers, Mantrala & Sridhar 2010 : ≈ 0,31 en moyenne). C'est une cible de validation, pas un paramètre d'entrée.

### 4.7 Précisions d'implémentation (D22)

- **Mouvements** : recrues et départs se comptent sur l'effectif total de l'entreprise (GC + INT), la réallocation entre marques et canaux est gratuite. Une recrue coûte h fois le coût annuel moyen de l'effectif d'arrivée, un départ l fois le coût annuel moyen de l'effectif de départ. ψ est calculé par entreprise.
- **Pression de conquête** : N_c^ref est le nombre d'entités du canal (comptes cibles, partenaires) ; β^F_c se lit comme le nombre d'entités conquises par ETP effectif et par an. En magasins d'applications, Bd^app · 1 000 / (cpe_dig · M_m) est un nombre d'expositions par habitant du marché (même convention que M03, D19), avec le cpe digital congestionné de M03. Le programme partenaires ajoute une pression Ω fixe (m03.initiatives.partenaires) au canal Intégrateurs.
- **Dynamique de ventes** : Pull_{b,c} est la part de la marque dans les ventes du canal sur son marché en t−1 (canaux INT et APP).
- **Compression de marge** : le terme μ^m s'applique aux canaux où le partenaire touche une marge (INT, APP), avec le prix conseillé de t−1 et de t.
- **Conflit de canal** : segments B2B = m04.segments_b2b (PME, Grands comptes, Équipes d'entreprise).
- **Période 0** : couverture stationnaire (point fixe de §4.2) avec les décisions de la période 0, une dynamique de ventes répartie également entre les marques du marché, ni conflit ni compression de marge, ψ = 1.
- **Élasticité de la force de vente (§4.6)** : mesurée sur un effectif accru de 25 % et maintenu. La couverture étant un stock et les recrues à mi-productivité, l'élasticité est faible la première année et atteint la fourchette publiée après 4 périodes.
- La règle anti-dumping (§4.5) est appliquée depuis l'incrément E5 sur le coût de revient estimé de M07 (M07 §4.6, journal D23).

## 5. Paramètres

| Paramètre | Sens | Classe | Valeur indicative |
|---|---|---|---|
| δ_c, m_c, cov^max_c, N_c | économie et taille des canaux | S | §3.2 |
| c^FTE_c | coût annuel d'un ETP par canal | S (indexé) | GC > INT |
| h, l, ψ_new | recrutement, licenciement, rampe | E | 0,5 ; 1,0 ; 0,5 |
| β^F_c, β^G_c, β^B_APP, β^pull | réponse de la couverture | E | calés sur l'élasticité cible §4.6 |
| δ^att_c | attrition de base | E | GC ≈ 0,15 ; INT ≈ 0,2 ; APP ≈ 0,5 |
| μ^F, μ^m, μ^conf, s^seuil | accélérateurs d'attrition | E | μ^F ≈ 2 ; s^seuil ≈ 40 % |
| cov^0_APP | visibilité minimale d'une nouvelle marque | E | ≈ 0,1 |

## 6. Interactions et ordre d'exécution

Position : **étape 6** (ordre canonique : `05-graphe-causal.md` §2), après M03 (G_{b,t}) et avant M01. Pull, marges et part des ventes directes viennent de t−1 (T6). Les commerciaux de la période agissent sur la couverture de la période, comme dans Markstrat.

Coûts transmis à M08 : effectif, recrutements, licenciements, Bd^app, Bd^dir. Bd^dir est comptabilisé ici, en coût commercial, et **utilisé** par M03 pour l'activation, sans double imputation.

Séparation des effets du digital commercial, pour éviter le double comptage :
- Bd^app → **visibilité** (couverture du canal APP) uniquement ;
- Bd^dir → **activation** (conversion dans M01) uniquement.

## 7. Risques d'exploitation et garde-fous

| Exploit potentiel | Garde-fou |
|---|---|
| Construire la couverture puis licencier tous les commerciaux pour « traire » la marque | Attrition accélérée sans commerciaux (μ^F) ; coût de licenciement |
| Effectif pléthorique | Rendement saturant (exponentielle) ; coût des ETP ; plafond cov^max |
| Recrutements et licenciements en yo-yo | Coûts h et l ; rampe de productivité |
| Tout en direct pour économiser les marges | Les segments B2B achètent surtout via GC et INT (π, M01) ; conflit de canal |
| Baisses de prix répétées | Compression de marge partenaire → déréférencement ; écrêtage à 30 % ; anti-dumping |
| Course à la visibilité en magasins d'applications | Saturation ; attrition élevée (visibilité éphémère) ; coût |

## 8. Tests

- **Bornes** : cov ∈ [0, cov^max] ; DIR = 1.
- **Monotonies** : cov croît avec F, G, Pull et Bd^app ; l'attrition croît avec Z.
- **Rétention** : après arrêt total des commerciaux, la couverture GC tombe sous 30 % de sa valeur en 2 périodes.
- **Rampe** : à même effectif final, recruter 10 ETP d'un coup donne une couverture inférieure la première année à celle d'un effectif stable.
- **Compression de marge** : une baisse de prix de 25 % augmente l'attrition INT de façon mesurable.
- **Conflit** : au-delà du seuil de ventes B2B en direct, la couverture INT baisse, toutes choses égales.
- **Élasticité** de la force commerciale dans la fourchette §4.6.
- **Règles de prix** : un prix sous le coût est refusé ; une variation de +45 % est écrêtée à +30 %.
- **Déterminisme** : aucun aléa dans M04.

## 9. Visibilité

| Élément | Visible ? |
|---|---|
| Paramètres, Ω, Z, ψ | **Non** (console enseignant) |
| Couverture par marque et par canal, ventes par canal, poids des canaux | Panel distributeurs |
| Effectifs commerciaux concurrents par marque et par canal | Étude veille commerciale (estimations) |
| Effet d'un renfort commercial | Expérimentation force commerciale (marché test, extrapolée) |
| Coût d'un ETP, frais et marges de canal | Public (actualités du marché) |
| Ventes perdues par couverture insuffisante (estimation) | Rapport privé (tableau de bord, coach) |

## Références

- Albers, S., Mantrala, M. K., & Sridhar, S. (2010). Personal selling elasticities: a meta-analysis. *Journal of Marketing Research*, 47(5).
- Coughlan, A. T., Anderson, E., Stern, L. W., & El-Ansary, A. I. (2006). *Marketing Channels* (7th ed.). Prentice Hall, sur les conflits et la gouvernance des canaux.
- Lodish, L. M. (1971). CALLPLAN: an interactive salesman's call planning system. *Management Science*, 18(4).
- Reibstein, D. J., & Farris, P. W. (1995). Market share and distribution: a generalization, a speculation, and some implications. *Marketing Science*, 14(3), sur la relation convexe entre couverture et part de marché.
- Larréché, J.-C., & Gatignon, H. *Markstrat Participant Handbook* (édition Digital 2023), chap. III (force commerciale, distribution, prix).
