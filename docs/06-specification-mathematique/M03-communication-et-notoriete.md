# M03 — Communication, notoriété et initiatives

> Statut : **v0.2** (2026-12-14) : précisions de lecture de l'incrément E3 en §4.8 (journal D19 et D20).
> Décisions amont : journal Q13/Q14 (digital au niveau de Markstrat Digital), T6 ; GDD §6 ; objectifs pédagogiques §7.1 (levier de fidélisation) ; M01 (notoriété, inertie, activation) ; M02 (même budget publicitaire, effet sur le contenu perçu) ; M05 (demande primaire).

## 1. Intention pédagogique

Objectifs servis : **C2** (allouer la communication selon l'objectif, la cible et la part de voix, avec des rendements décroissants), **E2** (mesurer le retour d'une dépense), **E1** (court terme / long terme), **B3** (lancement d'une marque), ainsi que l'arbitrage **branding / performance** et l'arbitrage **acquisition / fidélisation**.

Le mécanisme doit faire comprendre :
- qu'une marque **s'oublie** sans communication et que la notoriété est un **actif** à entretenir ;
- que l'efficacité dépend du **bon média pour le bon segment** et de la **part de voix**, pas seulement du montant ;
- la différence entre **construire la marque** (notoriété durable) et **convertir** (effet immédiat, sans persistance) ;
- que certains investissements **s'accumulent** (contenus, relations presse) alors que d'autres s'arrêtent avec la dépense (achat d'espace) ;
- que **garder un client** peut coûter moins cher qu'en conquérir un.

## 2. Comportement observable attendu

- La notoriété monte avec la publicité, de plus en plus lentement à mesure qu'elle approche de son maximum. Elle baisse si l'on arrête de communiquer, sans descendre sous la base des clients actuels.
- À budget égal, une campagne réussit mieux si les médias choisis correspondent aux habitudes du segment ciblé et si les concurrents communiquent peu sur ce segment.
- Un lancement réussi exige une part de voix supérieure à celle des concurrents directs.
- Le digital payant et le budget commercial digital font vendre **tout de suite**, mais leur effet disparaît dès l'arrêt. Les contenus propriétaires et les relations presse construisent **lentement** un capital qui persiste.
- Une partie du budget atteint des segments non ciblés (débordement), surtout avec les médias de masse.
- La recherche publicitaire améliore l'efficacité de chaque euro média, avec un rendement décroissant au-delà d'environ 15 %.
- Les initiatives ont des effets ciblés, limités à la période, et coûtent cher si elles sont mal choisies.

## 3. Variables

### 3.1 Décisions (par marque b et par période)

| Décision | Unité | Contraintes |
|---|---|---|
| Budget publicitaire total B^pub_b | k€ | dans le budget de la division |
| Part de recherche publicitaire rs_b | % de B^pub_b | [0 ; 50 %] |
| Répartition par segment τ_{b,s} | % | somme = 100 % |
| Répartition par catégorie de média κ_{b,c} | % | somme = 100 % ; 5 catégories (GDD §6.1) |
| Budget de performance sur le canal direct Bd^dir_b | k€ | décision du formulaire Force commerciale (M04), utilisée ici pour l'activation ; le budget magasins d'applications Bd^app agit sur la visibilité (M04), pas ici |
| Initiatives (≤ 3 par entreprise) | choix dans le menu (§4.7) | coûts propres |

Budget média : M_b = (1 − rs_b) · B^pub_b. Recherche : (rs_b) · B^pub_b.

### 3.2 Entrées de scénario et d'environnement

| Variable | Sens | Source |
|---|---|---|
| H_{s,c} | habitudes médias : indice de contact du segment s avec la catégorie c | S |
| cpe_{c,t} | coût par millier d'expositions de la catégorie c | S, indexé (M10) |
| sp_c | débordement hors cible de la catégorie c | S |
| M_{s,t} | population du segment | M05 (étape 2, calculée avant M03) |

### 3.3 Sorties

| Variable | Usage |
|---|---|
| a_{s,b,t} : notoriété (assistée) de b dans s | M01 (considération), M02 (frein, en t+1), M09 |
| Act_{b,s,t} : activation de la période | M01 (utilité, période courante) |
| G_{b,t} : pression publicitaire de la marque | M04 (couverture de distribution) |
| M^eff_{b,t} : dépense média effective | M05 (demande primaire, en t+1) |
| R_b, effets d'initiatives | M01, M02, M04, M05 |
| Coûts | M08 |

## 4. Équations

### 4.1 Expositions par segment et par catégorie

```
Efficacité de la recherche publicitaire :  ε^R_b = 1 + α_R · Hill( rs_b ; r_50 , n_R )

Ciblage effectif (avec débordement) :      τ'_{b,s,c} = (1 − sp_c) · τ_{b,s} + sp_c · M_s / Σ_{s'} M_{s'}

Expositions :  e_{b,s,c,t} = M_b · κ_{b,c} · τ'_{b,s,c} · H_{s,c} · ε^R_b / cpe_{c,t}

Pression par habitant (« GRP ») :  g_{b,s,c,t} = e_{b,s,c,t} / M_{s,t}
```

- α_R ≈ 0,5 : une recherche bien dosée rend un euro média jusqu'à 1,5 fois plus efficace. La même part rs alimente aussi la qualité du message dans M02 : ce sont deux effets distincts (efficacité du média ici, persuasion du contenu là), comme le décrit Markstrat.
- Le débordement sp_c est élevé pour les médias traditionnels (≈ 0,6), moyen pour les relations presse et influence (≈ 0,4), faible pour le digital payant (≈ 0,1).
- **Congestion digitale (approximation V1 des enchères)** : cpe_{digital,t} = cpe⁰ · (1 + η_d · D_{t−1} / D^ref), où D est la dépense digitale payante totale de l'industrie en t−1. Les enchères complètes sont reportées au module digital V2.

### 4.2 Stock d'actifs médiatiques (adstock par catégorie)

```
S_{b,s,c,t} = g_{b,s,c,t} + λ_c · S_{b,s,c,t−1}
```

- λ_c = 0 pour l'achat d'espace (médias traditionnels, digital payant, événements) : **l'actif disparaît avec la dépense**.
- λ_c > 0 pour les **contenus propriétaires** (≈ 0,6) et les **relations presse et influence** (≈ 0,4) : les contenus restent en ligne, les articles restent indexés (adstock géométrique, Broadbent 1979).
- La mémoire du consommateur est traitée séparément, par l'oubli de la notoriété (§4.3). Les deux persistances représentent des phénomènes différents : l'actif médiatique d'un côté, le souvenir de l'autre. Il n'y a pas de double comptage.

### 4.3 Notoriété

**Pression effective** avec encombrement concurrentiel (part de voix) :

```
Ĝ_{b,s,t} = Σ_c w_c · S_{b,s,c,t}                                   (w_c : poids « construction de marque » de la catégorie)
Clut_{s,t} = Σ_{j ≠ b} Ĝ_{j,s,t}                                     (encombrement sur le segment)
Ĝ^eff_{b,s,t} = Ĝ_{b,s,t} / ( 1 + ξ · Clut_{s,t} / Ĝ^ref )
```

**Dynamique** (oubli + acquisition saturante, dans l'esprit de Vidale-Wolfe et de Nerlove-Arrow) :

```
ã = a_{s,b,t−1} · (1 − f_s)                                        (oubli annuel)
a_{s,b,t} = max( ã + (1 − ã) · ( 1 − exp( − ρ_s · Ĝ^eff_{b,s,t} ) ) ,  U_{s,b,t−1} )
```

- f_s ≈ 0,25 à 0,4 par an : un segment peu impliqué oublie plus vite.
- ρ_s représente la **sensibilité du segment à la publicité** (cahier des charges §5).
- Le plancher U_{s,b,t−1} est la part du segment cliente de b l'an passé : on n'oublie pas le produit qu'on utilise.
- **Nouvelle marque** : a = 0 au départ. **Marque modifiée** (même nom) : elle conserve sa notoriété. **Marque retirée** : elle disparaît.
- L'encombrement crée l'effet de part de voix : une marque qui communique seule sur un segment progresse beaucoup plus vite qu'au milieu de quatre concurrents actifs.

**Notoriété spontanée** (rapportée par l'enquête, M09) : a^spont = a^{ν}, avec ν ≈ 1,8. Elle est toujours inférieure à la notoriété assistée et s'en rapproche quand celle-ci est élevée.

### 4.4 Activation (performance marketing, effet immédiat)

```
Act_{b,s,t} = Hill( ( Σ_c v_c · g_{b,s,c,t} + Bd^dir_b · π_{s,DIR} / (cpe_dig · M_s) ) / Act^ref ; 1 , 1 )
```

- v_c est le poids « conversion » de la catégorie : élevé pour le digital payant, nul pour les médias traditionnels. Le budget de performance directe agit au prorata de la préférence du segment pour le canal Direct (π_{s,DIR}).
- **Sans persistance** : aucune mémoire d'une période à l'autre.
- M01 ajoute **α^act_s · Act_{b,s,t}** à l'utilité des **non-clients conscients** de la marque (la performance convertit une demande existante, elle ne la crée pas). α^act est borné (≈ 0,3 unité d'utilité au maximum).

C'est le cœur de l'arbitrage **branding / performance** : couper la construction de marque améliore la contribution à 1 ou 2 ans, puis la notoriété s'érode et l'activation n'a plus personne à convertir.

### 4.5 Pression transmise à la distribution et à la demande primaire

```
G_{b,t} = Σ_s (M_s / Σ M) · Ĝ^eff_{b,s,t}        → M04 (la publicité aide à obtenir le référencement)
M^eff_{b,t} = M_b · ε^R_b                          → M05 (demande primaire, t+1)
```

### 4.6 Validation empirique visée

L'élasticité des ventes d'une marque à son budget publicitaire, mesurée par différence finie dans le scénario de référence, doit rester dans l'ordre de grandeur publié : **≈ 0,05 à 0,2 à court terme**, et environ **le double à long terme**, cumulée sur 3 périodes (Sethuraman, Tellis & Briesch 2011 : 0,12 et 0,24 en moyenne). C'est une cible de validation, pas un paramètre d'entrée.

### 4.7 Menu d'initiatives V1 (au plus 3 par entreprise et par période)

Chaque initiative vise une marque, dure une période et a un coût de scénario indexé sur l'inflation.

| Initiative | Marché | Coût | Effet modélisé | Fiche impactée | Borne |
|---|---|---|---|---|---|
| **Réussite client / support premium** | Les deux | par siège servi de la marque | R_b = 1 : l'inertie des clients de b est multipliée par (1 + ρ), ρ ≈ 0,5 | M01 | Une seule fois par marque ; coût proportionnel au volume |
| **Programme partenaires** | Les deux | fixe | +x % de vitesse de gain de couverture dans le canal Intégrateurs | M04 | Plafond de couverture inchangé |
| **Programme éducation** | Dialoq | fixe | Pression équivalente à un budget média ciblé Étudiants (catégorie contenus) + petite inertie sur ce segment | M03, M01 | Effet borné |
| **Communauté développeurs et hackathons** | Codeq | fixe | Notoriété Pionniers et Startups (équivalent pression) + contribution à l'éveil de la catégorie X en t+1, comme M^eff (bien commun) | M03, M05 | Effet borné |
| **Certification de sécurité** | Les deux | fixe | « Vérité révélée » : B se cale immédiatement sur o pour la sécurité ou la conformité ; le décalage publicitaire Δ sur cet attribut est remis à 0 | M02 | Utile seulement si le produit est réellement sûr |
| **Grand événement / partenariat média** | Les deux | fixe, élevé | Pression notoriété sur tous les segments du marché, avec débordement | M03 | Une par marché et par période |
| **Offre d'essai au lancement** | Les deux | par nouveau client | Activation renforcée pour une marque lancée ou modifiée dans la période | M01 | Seulement l'année du lancement ou de la modification |

Effets chiffrés : paramètres d'équilibrage du registre. Chaque initiative doit avoir un **retour positif dans au moins un contexte réaliste et négatif dans au moins un autre** (critère d'équilibrage : aucune initiative n'est toujours bonne).

### 4.8 Précisions d'implémentation (D19, D20)

- cpe est un coût par **millier** d'expositions : e_{b,s,c,t} = M_b · κ_{b,c} · τ'_{b,s,c} · H_{s,c} · ε^R_b · 1 000 / cpe_{c,t}. Même convention pour le budget de performance directe dans l'activation. cpe_{c,t} = cpe_{c,0} × IPC_t.
- D^ref est fixé par marché (m03.depense_digitale_ref) ; D_{t−1} comprend les budgets média en digital payant et les budgets de performance directe.
- Plancher U_{s,b,t−1} : moyenne sur les archétypes de la fidélité H à la marque b, multipliée par l'éveil A_{s,t−1}.
- Initiatives Éducation et Grand événement : budgets média équivalents du registre (euros de la période 0, indexés), sans effet de recherche publicitaire. Éducation : catégorie contenus, ciblée Étudiants. Grand événement : catégorie événements, ciblage au prorata de la population des segments du marché.
- Période 0 : adstock stationnaire S = g / (1 − λ) avec les décisions de la période 0 ; notoriété = valeurs du scénario ; activation calculée.
- La réponse de la notoriété à la pression est concave (pas de seuil) ; le critère « notoriété en S » du plan est lu comme « montée saturante puis oubli » (D20, à valider).

## 5. Paramètres

| Paramètre | Sens | Classe | Valeur indicative |
|---|---|---|---|
| H_{s,c} | habitudes médias | S | GDD §3.2 et §4.2 |
| cpe_{c,0}, η_d, D^ref | coûts médias, congestion digitale | S / E | η_d ≈ 0,2 |
| sp_c | débordement | S | 0,1 à 0,6 |
| α_R, r_50, n_R | efficacité de la recherche publicitaire | E | 0,5 ; 0,08 ; 2 |
| λ_c | persistance de l'actif média | L (forme) / E | 0 ; contenus 0,6 ; RP 0,4 |
| w_c, v_c | poids « marque » et « conversion » des catégories | E | traditionnel (1 ; 0), digital payant (0,4 ; 1)… |
| f_s | oubli annuel | L (ordre de grandeur) / E | 0,25 à 0,4 |
| ρ_s | sensibilité à la publicité | S | par segment |
| ξ, Ĝ^ref | encombrement (part de voix) | E | à calibrer |
| ν | notoriété spontanée / assistée | E | 1,8 |
| Act^ref, α^act_s | activation | E | α^act ≤ 0,3 |
| ρ (réussite client) et effets des initiatives | — | E | voir §4.7 |

## 6. Interactions et ordre d'exécution

Position : **étape 5** (ordre canonique : `05-graphe-causal.md` §2), après M05 (population M_{s,t}) et M02 (qui utilise les mêmes budgets), et avant M04 (couverture). M05 n'utilise M^eff qu'en t+1.

Lien avec M01 : la notoriété et l'activation de la **période courante** entrent dans le choix de la période courante. La campagne de l'année agit sur les ventes de l'année, comme dans Markstrat. Ce n'est pas une boucle intra-période : M03 ne dépend d'aucune sortie de M01 en t (le plancher U vient de t−1).

Coûts transmis à M08 : B^pub_b (média + recherche), coûts d'initiatives. Le budget de performance directe Bd^dir_b est comptabilisé dans les coûts commerciaux (M04 → M08) et non deux fois.

## 7. Risques d'exploitation et garde-fous

| Exploit potentiel | Garde-fou |
|---|---|
| Tout en digital payant (conversion immédiate) | L'activation ne touche que les **conscients non clients** ; sans construction de marque, la notoriété s'érode ; congestion des coûts digitaux |
| Tout en contenus propriétaires (actif cumulatif bon marché) | Montée lente, débordement, poids « conversion » nul, rendement saturant |
| Concentration extrême sur un seul segment | Rendements décroissants (exponentielle saturante) ; les autres segments s'érodent |
| Recherche publicitaire à 50 % | Hill saturant au-delà d'environ 15 % ; moins d'euros média |
| Empiler des initiatives à fort effet | 3 au maximum ; effets bornés ; coûts proportionnels au volume quand c'est pertinent |
| Certification d'un produit peu sûr pour gonfler l'image | La certification révèle la réalité : elle détruit la sur-revendication |
| Guerre de pub ruineuse | Volontairement possible (dilemme du prisonnier) ; l'encombrement réduit l'efficacité de chacun |

## 8. Tests

- **Bornes** : a ∈ [plancher, 1], Act ∈ [0,1], S ≥ 0.
- **Oubli** : sans dépense, a décroît géométriquement jusqu'au plancher clients.
- **Saturation** : le gain marginal de notoriété par euro décroît avec le budget.
- **Part de voix** : à budget égal, le gain de notoriété diminue avec l'encombrement concurrentiel.
- **Habitudes médias** : un mix aligné sur H_{s,·} du segment cible bat un mix mal aligné, à budget égal, d'au moins 30 %.
- **Persistance** : un euro de contenus produit un effet sur au moins 3 périodes ; un euro de digital payant n'agit que sur la période.
- **Élasticité publicitaire** émergente dans la fourchette §4.6.
- **Branding / performance** : le scénario « tout performance » bat le scénario équilibré sur les 2 premières périodes, puis perd en cumul sur 5 périodes, dans le scénario de référence.
- **Initiatives** : chacune est rentable dans au moins un cas test et non rentable dans au moins un autre.
- **Déterminisme** : aucun aléa dans M03.

## 9. Visibilité

| Élément | Visible ? |
|---|---|
| a, Act, S, Ĝ, paramètres | **Non** (console enseignant) |
| Notoriété spontanée par marque et par segment | Enquête consommateurs (échantillon) |
| Habitudes médias, part de voix, retour estimé par média | Étude reporting médias |
| Dépenses publicitaires concurrentes par marque et par segment, dimensions communiquées, qualité estimée du message | Étude veille publicitaire (estimations bruitées) |
| Effet d'une hausse de budget | Expérimentation publicitaire (marché test, extrapolée) |
| Funnel (notoriété → considération → préférence → intention → achat → fidélité → recommandation) | Étude funnel |
| Coûts médias de la période suivante | Public (actualités du marché) |

## Références

- Broadbent, S. (1979). One way TV advertisements work. *Journal of the Market Research Society*, 21(3).
- Nerlove, M., & Arrow, K. J. (1962). Optimal advertising policy under dynamic conditions. *Economica*, 29(114).
- Vidale, M. L., & Wolfe, H. B. (1957). An operations-research study of sales response to advertising. *Operations Research*, 5(3).
- Sethuraman, R., Tellis, G. J., & Briesch, R. A. (2011). How well does advertising work? Generalizations from meta-analysis of brand advertising elasticities. *Journal of Marketing Research*, 48(3).
- Jin, Y., Wang, Y., Sun, Y., Chan, D., & Koehler, J. (2017). Bayesian methods for media mix modeling with carryover and shape effects. Google Inc.
- Little, J. D. C. (1979). Aggregate advertising models: the state of the art. *Operations Research*, 27(4).
- Hanssens, D. M., Parsons, L. J., & Schultz, R. L. (2001). *Market Response Models* (2nd ed.).
