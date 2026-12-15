# M05 — Demande de catégorie

> Statut : **v0.2** (2026-12-15) : précisions de lecture de l'incrément E10 en §10 (journal D28, à valider).
> Décisions amont : journal Q3, Q9, Q10, Q11, T1, T6 ; GDD §2–§4 ; M01 (option de non-achat V0, potentiel P).

## 1. Intention pédagogique

Objectifs servis : **B4** (exploitation / exploration, moment d'entrée sur Codeq), **B1** (attractivité des segments : taille et croissance), **F2** (tendances macroéconomiques, alternatives gratuites), **A3** (prévoir l'évolution du marché), **A2** (valeur de l'étude de prévision).

Le mécanisme doit faire comprendre :
- la différence entre **demande primaire** (taille de la catégorie) et **demande sélective** (choix de marque) ;
- qu'un **marché émergent se construit** : il décolle si les premières offres sont bonnes et à bon prix, et il reste petit sinon (« Codeq sera attractif si les bons produits arrivent au bon prix ») ;
- le rôle des **premiers adoptants** qui entraînent les suivants (diffusion de Rogers, modèle de Bass) ;
- la **dimension collective** du développement d'une catégorie : l'investissement qui fait grandir le marché profite aussi aux concurrents (passager clandestin, théorie des jeux) ;
- la menace des **substituts gratuits** (cinq forces de Porter).

## 2. Comportement observable attendu

- **Dialoq** croît à un rythme modéré, différent selon les segments et sensible à la conjoncture (surtout pour les segments entreprises). Les alternatives gratuites gagnent du terrain auprès du Grand public et des Étudiants.
- **Codeq** n'existe presque pas tant qu'aucune marque n'est lancée. Après les premiers lancements, il suit une **courbe en S** : lente au début, accélérée quand les Pionniers puis les Startups utilisent le produit, jusqu'aux Équipes d'entreprise.
- Une mauvaise offre (trop chère, mal positionnée, en rupture) **ralentit le décollage** de Codeq pour tout le monde.
- Les dépenses publicitaires de l'**ensemble de l'industrie** développent un peu le marché, avec un an de décalage et des rendements décroissants. L'effet est faible sur Dialoq (marché mature) et plus fort sur Codeq.
- Les prévisions de marché (étude) supposent que rien ne change ; elles sont **optimistes sur Codeq**.

## 3. Architecture : potentiel, éveil, conversion

La demande d'un segment est décomposée en trois étages, chacun calculé par **une seule** fiche, pour éviter tout double comptage :

```
Population totale du segment  M_{s,t}            (M05 : démographie, tendance, conjoncture)
   × Part « éveillée » à la catégorie  A_{s,t}    (M05 : = 1 sur Dialoq ; diffusion sur Codeq)
   = Potentiel P_{s,t}                            (M05 → M01)
   × Probabilité d'achat vs non-achat (offre, prix, notoriété, distribution, V0)   (M01)
   = Demande de la catégorie, répartie par marque (M01)
```

| Effet | Où il est calculé | Où il **n'est pas** recalculé |
|---|---|---|
| Prix, qualité de l'offre, notoriété de marque, couverture | M01 (via l'option de non-achat) | M05 |
| Alternatives gratuites | M05 (niveau de V0), appliqué dans M01 | — |
| Démographie, tendance, conjoncture | M05 (M) | M01 |
| Publicité totale de l'industrie (demande primaire) | M05 (croissance de M ou de A, avec retard) | M03 (qui ne traite que la notoriété des marques) |
| Bouche-à-oreille sur Codeq | M05 (A, avec retard) | M01 |
| Ruptures de capacité | M01 (ventes perdues) ; elles réduisent l'usage qui alimente la diffusion en t+1 | — |

## 4. Équations

### 4.1 Population du segment (M)

```
M_{s,t} = M_{s,t−1} · ( 1 + g^base_{s,t} + ε_s · (y_t − ȳ) + g^pub_{s,t} + g^evt_{s,t} )
```

- g^base_{s,t} : tendance de scénario (trajectoire par segment, cohérente avec la maturité du marché).
- y_t : croissance du PIB de la période (M10) ; ȳ : croissance de référence. ε_s est l'élasticité conjoncturelle : faible pour le Grand public, plus forte pour les PME et les Grands comptes (budgets informatiques procycliques).
- g^pub : effet de demande primaire de la publicité de l'industrie (§4.3).
- g^evt : effets ponctuels d'événements annoncés (M10).
- Garde-fou : la croissance annuelle est bornée à [g_min, g_max] (par exemple [−15 %, +30 %]).

### 4.2 Attrait des alternatives gratuites (V0)

```
V0_{s,t} = V0^ref_s + κ_s · Φ_t + ζ_s · max(0, ȳ − y_t)
```

- **V0^ref_s** est fixé à l'**initialisation par calibration**. Avec l'offre de la période 0, la part de non-achat du segment doit égaler une cible de scénario (« taux de pénétration de référence »). V0 n'est donc pas un coefficient libre : il ancre la taille de marché initiale.
- Φ_t est l'indice de qualité des alternatives gratuites : trajectoire de scénario croissante, accélérée par les événements « montée des alternatives gratuites ». κ_s est la sensibilité du segment : forte pour Grand public et Étudiants, faible pour Grands comptes (exigences de sécurité).
- ζ_s : en ralentissement économique, les segments sensibles au prix se replient davantage sur le gratuit.

### 4.3 Demande primaire liée à la publicité de l'industrie

```
E_{m,t−1} = Σ_b M^eff_{b,t−1} / Σ_s M_{s,t−1}                (pression publicitaire de l'industrie par habitant, en t−1)
g^pub_{s,t} = g^pub,max_m · Hill( E_{m,t−1} ; E_50,m , 1 )
```

- M^eff est la dépense média effective (M03), sur le marché m, en t−1.
- g^pub,max est faible sur Dialoq (≈ 1 à 2 points de croissance au maximum) et plus élevé sur Codeq, où il agit aussi sur l'éveil (§4.4). Cela reflète la littérature : la publicité a un effet surtout sélectif dans les catégories matures, et un effet de demande primaire plus marqué pour les catégories nouvelles.
- C'est un **bien commun** : chaque entreprise paie, toutes en profitent.

### 4.4 Diffusion sur Codeq (part éveillée A)

Sur Dialoq, A ≡ 1 (catégorie connue de tous). Sur Codeq, l'éveil suit un **modèle de Bass généralisé** en temps discret (Bass 1969 ; Bass, Krishnan & Jain 1994), avec influence **entre segments** :

```
A_{s,t} = A_{s,t−1} + (1 − A_{s,t−1}) · min( h_max ,  p_s · X_{t−1}  +  q_s · Σ_{s'} W_{s,s'} · U_{s',t−1} )

U_{s',t−1} = (sièges Codeq achetés dans s' en t−1) / M_{s',t−1}     (taux d'usage effectif)
X_{t−1}    = x_0 · 1[aucune marque Codeq] + 1[au moins une marque] · ( 1 + Hill( E_{Codeq,t−1} ; E_50 , 1 ) )
```

- **Innovation p_s** : éveil spontané (presse, curiosité), multiplié par la pression marketing de l'industrie sur Codeq. Tant qu'aucune marque n'existe, seul un faible « bruit d'industrie » x_0 agit : les signaux faibles apparaissent dans les études avant le décollage.
- **Imitation q_s** : bouche-à-oreille issu de l'**usage réel** de l'année précédente, et non de la seule notoriété. Une mauvaise offre, achetée par peu de clients, ralentit donc la diffusion : c'est le moteur de l'enseignement « le marché se construit ».
- **Matrice d'influence W** (scénario) : les Pionniers influencent surtout les Startups, les Startups influencent les Équipes d'entreprise, et chaque segment s'influence lui-même.

| W (influenceur → influencé) | Pionniers | Startups | Équipes |
|---|---|---|---|
| Pionniers | fort | moyen | faible |
| Startups | faible | fort | moyen |
| Équipes | — | faible | fort |

- **Garde-fous** : retard d'une période (T6), taux de diffusion annuel plafonné par h_max (≈ 0,5), A ∈ [0,1]. Il n'y a pas d'effet de réseau sur l'utilité (Q11) : le bouche-à-oreille ne fait qu'éveiller des acheteurs, il ne rend pas les produits meilleurs.

**Écart assumé avec la littérature (Q10, rythme rapide mais borné)** : les valeurs moyennes publiées (p ≈ 0,03, q ≈ 0,38 ; Sultan, Farley & Lehmann 1990) produisent un décollage en une dizaine d'années. Pour qu'il se joue en 3 à 5 tours, q est relevé (≈ 0,6 à 0,9) et le pic de diffusion se situe vers le tour 5 ou 6 du scénario de référence, sous hypothèse de lancements aux tours 2 et 3. La **forme** du modèle est conservée ; seule son échelle de temps est un choix de game design, documenté comme tel. Par ailleurs, ici q s'applique à un taux d'usage et non à des adoptions cumulées : les valeurs ne sont pas directement comparables à celles des méta-analyses.

### 4.5 Potentiel transmis à M01

```
P_{s,t} = M_{s,t} · A_{s,t}
```

Les grands comptes achètent en réalité par lots de sièges. Le modèle est continu (fraction de sièges), ce qui est une approximation acceptée.

### 4.6 Projection pour l'étude de prévision (M09)

M05 expose une fonction **projeter(h)** qui calcule P et la demande de catégorie à h = 1 et h = 5 périodes, sous l'hypothèse « offre et dépenses figées à leur niveau actuel ». Sur Codeq, l'étude ajoute un **biais d'optimisme** (paramètre de M09). Une erreur d'échantillonnage s'applique aussi. La projection ne lit que des variables d'état ; elle ne modifie rien.

## 5. Paramètres

| Paramètre | Sens | Classe | Valeur indicative |
|---|---|---|---|
| M_{s,0} | population initiale par segment | S | scénario |
| g^base_{s,t} | trajectoire de tendance | S | Dialoq : +2 à +12 % / an selon segment ; Codeq : +3 à +6 % |
| ε_s | élasticité conjoncturelle | L (sens) / S | 0,2 (Grand public) à 1,5 (PME) |
| g_min, g_max | bornes de croissance | E | −15 %, +30 % |
| taux de pénétration de référence | ancrage de V0^ref | S | par segment |
| Φ_t, κ_s, ζ_s | alternatives gratuites | S / E | Φ croissant ; κ fort en B2C |
| g^pub,max_m, E_50,m | demande primaire publicitaire | L (sens) / E | Dialoq ≤ 0,02 ; Codeq plus élevé |
| p_s, q_s | innovation, imitation | L (forme) / E (échelle) | p ≈ 0,02–0,05 ; q ≈ 0,6–0,9 |
| x_0 | éveil avant toute marque | E | ≈ 0,2 |
| W | influence entre segments | S | tableau §4.4 |
| h_max | plafond de diffusion annuelle | E | 0,5 |

## 6. Interactions et ordre d'exécution

Position : **étape 2** (ordre canonique : `05-graphe-causal.md` §2), juste après M10 : M05 ne dépend d'aucune sortie de la période courante autre que M10, et M03 a besoin de M_{s,t}. Entrées en t : conjoncture et événements (M10, étape 1). Entrées en t−1 : ventes par segment (M01), dépenses médias effectives (M03). Sorties : M_{s,t} vers M03 (étape 5) ; P_{s,t} et V0_{s,t} vers M01 (étape 8) ; projections vers M09.

Toutes les rétroactions (publicité d'industrie, bouche-à-oreille) passent par t−1 : aucune boucle intra-période (T6).

## 7. Risques d'exploitation et garde-fous

| Risque | Garde-fou |
|---|---|
| Gonfler le marché par une publicité massive | Effet de bien commun partagé avec les concurrents ; saturation Hill ; retard d'un an ; plafond de croissance |
| Entrer sur Codeq avec une offre médiocre et à prix cassé pour « allumer » la diffusion | Le bouche-à-oreille vient de l'usage, donc du volume réellement vendu ; un prix cassé réduit la marge et le budget ; anti-dumping |
| Attendre que les autres développent Codeq puis entrer (passager clandestin) | Volontairement possible : c'est un arbitrage pédagogique (premier entrant contre suiveur). L'inertie (M01) et la notoriété acquise protègent partiellement les premiers |
| Explosion de la diffusion | h_max, A ≤ 1, retard |
| Effondrement de Dialoq par Φ trop fort | Trajectoire de Φ bornée dans le scénario ; κ faible sur les segments entreprises |

## 8. Tests

- **Conservation** : A ∈ [0,1], M > 0, P ≤ M.
- **Codeq sans marque** : A croît lentement (signaux faibles) et la demande réalisée est nulle.
- **Courbe en S** : avec des lancements de référence aux tours 2 et 3, la demande Codeq présente un point d'inflexion entre les tours 4 et 6.
- **Qualité d'offre** : à lancements identiques, une offre dégradée (prix +50 % ou distance double à l'idéal) retarde le point d'inflexion d'au moins une période.
- **Séquence d'adoption** : la part éveillée des Pionniers dépasse 50 % avant celle des Startups, qui la dépasse avant celle des Équipes.
- **Conjoncture** : un choc de PIB de −3 points réduit davantage la croissance des PME et des Grands comptes que celle du Grand public.
- **Publicité d'industrie** : effet croissant et saturant ; aucun effet la même période.
- **Ancrage** : avec l'offre de la période 0, la pénétration simulée égale la cible de scénario à 0,1 point près (V0 bien calibré).
- **Déterminisme** : aucun aléa dans M05.

## 9. Visibilité

| Élément | Visible ? |
|---|---|
| M, A, P, V0, Φ, p, q, W | **Non** (console enseignant) |
| Ventes totales de la catégorie | Public (actualités du marché) |
| Taille des segments (achats réalisés) | Panel consommateurs |
| Projections à 1 et 5 ans | Étude prévision de marché (optimiste sur Codeq) |
| Croissance du PIB, inflation, événements annoncés | Public |
| Intérêt pour Codeq avant tout lancement | Enquêtes (intentions déclarées) et prévision de marché |


## 10. Précisions de lecture (incrément E10)

Choix d'implémentation qui complètent la fiche (journal D28, à valider).

**Diffusion.** A_{s,t} = A_{s,t−1} + (1 − A_{s,t−1}) · min(h^max, p_s · X_t · accélérateur + q_s · Σ_{s'} W_{s,s'} U_{s',t−1}). U est le **taux d'usage** : sièges achetés / population en t − 1. C'est sur lui que joue l'imitation, et non sur la part éveillée : un client éveillé qui n'achète pas ne convainc personne. X vaut x_0 tant qu'aucune marque n'existe sur Codeq, puis 1 + Hill(publicité de l'industrie). La matrice W du registre est donnée par influenceur (lignes) ; W_{s,s'} se lit donc `valeur[s'][s]`. Les bornes de q passent à [1, 4] (sur le taux d'usage, plus petit que la part éveillée) ; scénario de test : q = 3, p = 0,05 / 0,03 / 0,02 (Pionniers, Startups, Équipes d'entreprise).

**V0 sans offre.** En période 0, Codeq n'a pas de marque : V0 est calibré sur une **offre de référence**, une marque à l'idéal du segment, au prix idéal, connue de tous, présente dans tous les canaux, avec l'inertie γ du segment. Cette offre atteint la pénétration de référence (`m05.penetration_reference`) parmi les clients éveillés. L'ancrage ne dépend donc ni des marques lancées, ni de leur date.

**Mesures (scénario de test).**

| Expérience | Résultat |
|---|---|
| Aucune marque | éveil lent (< 0,3 en 6 tours), aucune vente |
| Lancements aux tours 2 et 3 | ventes en milliers de sièges : 0, 0, 2, 16, 50, 110, 195, 257, 301, 338 ; hausse annuelle maximale au tour 6 |
| Même chose, prix × 1,5 | hausse maximale au tour 7 |
| Ordre d'adoption | Pionniers éveillés à 50 % vers le tour 6, Startups vers le tour 7, Équipes d'entreprise ensuite |
| Clone tardif sur Pionniers | entrée au tour 3 : 9 à 11 % de part ; au tour 6 : 1,2 à 1,4 % |
| Entrée sur Équipes d'entreprise (segment mal servi) | au tour 3 : 6,6 % puis 16,5 % de part à 3 ans ; au tour 6 : 0,5 ; 2,4 ; 5,7 ; 9,5 % ; environ 157 000 sièges cumulés perdus |

Le critère d'acceptation d'E10 est atteint : la courbe de diffusion est en S, et l'entrée tardive est possible mais plus coûteuse (moins de part au même âge, ventes cumulées perdues).

## Références

- Bass, F. M. (1969). A new product growth for model consumer durables. *Management Science*, 15(5).
- Bass, F. M., Krishnan, T. V., & Jain, D. C. (1994). Why the Bass model fits without decision variables. *Marketing Science*, 13(3).
- Mahajan, V., Muller, E., & Bass, F. M. (1990). New product diffusion models in marketing: a review and directions for research. *Journal of Marketing*, 54(1).
- Rogers, E. M. (2003). *Diffusion of Innovations* (5th ed.). Free Press.
- Sultan, F., Farley, J. U., & Lehmann, D. R. (1990). A meta-analysis of applications of diffusion models. *Journal of Marketing Research*, 27(1).
- Hanssens, D. M., Parsons, L. J., & Schultz, R. L. (2001). *Market Response Models* (2nd ed.), sur la distinction entre demande primaire et demande sélective.
