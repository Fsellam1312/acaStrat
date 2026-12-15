# M06 — R&D (versions de modèle) et portefeuille de marques

> Statut : **v0.2** (2026-12-15) : précisions de lecture des incréments E6 en §4.8 (journal D24) et E10 en §4.9 (journal D28, à valider).
> Décisions amont : journal Q6a, Q6b, Q19, Q20, Q23 (faisabilité et estimation immédiate), T2, T3 ; GDD §3–§4 et §7.
> Équivalent Markstrat : projets R&D (caractéristiques, coût de base, budget requis caché, achèvement, étude de faisabilité, requête en ligne) et opérations de portefeuille (maintenir, modifier, lancer, retirer). **Transposition quasi directe.**

## 1. Intention pédagogique

Objectifs servis : **B2** (changer la réalité du produit pour se repositionner), **B3** (portefeuille : lancer, modifier, retirer, multi-marques), **B4** (exploration : premier projet Codeq), **A3** (viser l'idéal futur, compte tenu des délais), **A2** (valeur de l'information : faisabilité lente et exacte contre estimation immédiate et biaisée), **D3** (arbitrage coût de développement / coût de service), **F1** (anticiper un seuil réglementaire).

Le mécanisme doit faire ressentir :
- que l'innovation **prend du temps** (au moins une période) et **coûte d'autant plus** qu'elle s'éloigne de ce que l'entreprise sait faire ;
- l'arbitrage **coût de développement contre coût de service** : viser une intensité de calcul basse rend le produit plus rentable, mais le développement plus cher ;
- le **risque** : un budget juste insuffisant peut aboutir… ou pas ;
- la différence entre **modifier** une marque (on garde notoriété, distribution et fidélité, mais l'image est lente à suivre) et en **lancer** une nouvelle (image juste, mais tout à construire).

## 2. Comportement observable attendu

- L'équipe spécifie une **version de modèle** : 5 attributs dans leurs plages, une **intensité de calcul visée** (ou « minimale ») et un budget.
- Le budget nécessaire est **inconnu**. Il augmente avec le niveau des attributs, l'écart avec les projets déjà réalisés et l'exigence sur l'intensité de calcul. Il baisse avec l'expérience R&D de l'entreprise.
- Ordres de grandeur, comme dans Markstrat : une mise à jour Dialoq coûte de quelques centaines de k€ à environ 2 M€. Un **premier** modèle Codeq coûte de 5 à 10 M€.
- Budget cumulé ≥ budget nécessaire : le projet est achevé et utilisable à la période suivante. L'excédent n'est pas rendu. Budget légèrement insuffisant : achèvement **possible mais incertain**. Budget nettement insuffisant : le projet continue plus tard ou reste en sommeil, et ses spécifications ne sont plus modifiables.
- **Étude de faisabilité** : 100 k€, résultat exact à la période suivante (intensité minimale et budget nécessaire).
- **Estimation immédiate** : gratuite, instantanée, limitée à 5 par période. Elle **surestime** le budget (jusqu'à environ 15 % sur Dialoq, davantage sur Codeq) : y allouer le montant estimé garantit l'achèvement, mais coûte plus que nécessaire.
- Au plus **5 marques par marché** et **5 projets actifs par marché et par période**. Un nom de marque ou de projet ne se réutilise jamais.

## 3. Variables

### 3.1 Décisions

| Décision | Contenu | Contraintes |
|---|---|---|
| Nouveau projet | nom libre, marché, x_{k} (5 attributs), I^req (ou « minimale »), budget de la période | ≤ 5 projets actifs par marché et par période ; plages d'attributs (GDD) |
| Poursuite d'un projet | budget de la période | spécifications figées |
| Mise en sommeil / abandon | — | budget déjà engagé perdu en cas d'abandon |
| Étude de faisabilité | sur un projet spécifié | coût F^fs ; résultat en t+1 ; à la place d'un budget de développement cette période |
| Estimation immédiate | sur un projet spécifié | ≤ 5 par période (tous marchés) ; sans coût |
| Portefeuille | maintenir / modifier (nouveau projet achevé) / lancer (nom nouveau + projet achevé) / retirer | ≤ 5 marques par marché ; projets du bon marché |

### 3.2 Sorties

| Variable | Usage |
|---|---|
| Projets achevés : x, I^0 (intensité de base), I_min | M02 (ancre o), M07 (intensité, sécurité), rapports |
| Marques actives et leur projet de base | toutes les fiches |
| Dépenses R&D de la période, coûts de retrait | M08 |
| Statut de conformité réglementaire de chaque marque (évalué après les opérations de portefeuille, contre le seuil publié par M10) | M01 (exclusion), M08 (amende) |

## 4. Équations

Notation : u_k(x_k) ∈ [0,1] est le niveau normalisé de l'attribut dans sa plage. Pour la mémoire, l'échelle est logarithmique, comme dans M02.

### 4.1 Intensité minimale (cachée)

```
I_min(x) = I^base_m · exp( Σ_k a_{m,k} · u_k(x_k) )
```

- a_{m,k} > 0 pour les attributs consommateurs de calcul. Dialoq : profondeur de raisonnement (fort), mémoire (fort), prudence (faible). Codeq : autonomie (fort), précision (fort), vitesse (moyen). Pour les autres attributs, a = 0 : le ton, ou la sécurité et la conformité, qui coûtent en infrastructure (M07 §4.3) et non en calcul.
- **Intensité accordée** : I^0 = max(I^req, I_min). Une demande sous le minimum est automatiquement relevée au minimum, comme dans Markstrat.

### 4.2 Budget nécessaire (caché, fixé à la création du projet)

```
BR = B^base_m · Cx(x) · Nv(x | entreprise) · Pr(I^req) · Xp(entreprise) · Infl_t

Complexité :     Cx = 1 + Σ_k b_{m,k} · u_k(x_k)
Nouveauté :      Nv = 1 + ν_m · min_{j ∈ projets achevés de l'entreprise sur m} ‖ u(x) − u(x_j) ‖²
                 Nv = Nv^premier_m si l'entreprise n'a encore achevé aucun projet sur m
Pression coût :  Pr = 1 + κ_c · ( I_min / I^0 )^{η}          (maximal quand I^0 = I_min)
Expérience :     Xp = ( 1 + n^achevés_{m} )^{−ε}              (n : projets achevés par l'entreprise sur m)
```

- La **nouveauté** (distance au projet le plus proche déjà maîtrisé) rend les petites mises à jour bon marché et les ruptures coûteuses (« le budget dépend de l'écart avec les projets déjà développés », Markstrat).
- Nv^premier_Codeq est calé pour qu'un premier modèle Codeq coûte **5 à 10 M€**.
- La **pression coût** traduit l'arbitrage de Markstrat : viser le minimum coûte le plus cher en développement ; viser une intensité plus haute laisse de la latitude aux équipes R&D.
- Une **optimisation / distillation** (T3 : mêmes attributs que le projet de base de la marque, I^req plus faible) a Nv ≈ 1 et un Pr élevé.
- BR est **figé à la création** ; il est indexé sur l'inflation chaque période où le projet reste inachevé.

### 4.3 Achèvement

À la fin de la période t, avec B^cum le budget cumulé alloué au projet :

```
B^cum ≥ BR                       → achevé (disponible en t+1)
(1 − w) · BR ≤ B^cum < BR         → achevé avec probabilité  p = (B^cum / BR − (1 − w)) / w
B^cum < (1 − w) · BR             → non achevé ; « budget restant requis » = BR − B^cum, publié au rapport
```

- w ≈ 0,1 (fenêtre de risque de 10 %).
- Tirage : une seule valeur uniforme par (entreprise, projet, période), générée par le flux aléatoire « R&D » de `SeedSequence`. Elle est **reproductible** et indépendante des autres modules.
- L'excédent B^cum − BR n'est pas restitué (la R&D est un centre de profit).

### 4.4 Étude de faisabilité

- Coût : F^fs (≈ 100 k€, indexé sur l'inflation). Le projet doit être entièrement spécifié.
- Résultat en t+1 (rapport R&D) : **I_min exact** et **BR exact** à l'intensité demandée (et à l'intensité minimale si demandée).
- Pendant la période de l'étude, le projet ne reçoit pas de budget de développement (on étudie ou on développe).

### 4.5 Estimation immédiate

```
Estimation = BR_restant · (1 + β_m · U_spec)
U_spec ∈ [U_lo, 1], valeur déterministe dérivée de (graine, entreprise, hachage de la spécification, période)
β_Dialoq ≈ 0,15 ;  β_Codeq ≈ 0,30 (plus pour un premier projet Codeq)
```

- La surestimation est **toujours positive** : allouer l'estimation garantit l'achèvement. C'est un choix de game design, repris de Markstrat : « rapide et prudent, mais cher ».
- Une même spécification interrogée deux fois dans la même période donne **la même réponse**, ce qui empêche la « pêche » aux estimations.
- Elle ne révèle **pas** I_min.

### 4.6 Opérations de portefeuille (effet au début de la période de décision)

| Opération | Effets |
|---|---|
| **Maintenir** | aucun changement |
| **Modifier** (même nom, nouveau projet achevé du même marché) | nouvelle ancre physique o (M02) ; la perception rattrape progressivement (M02 §4.2) ; notoriété (M03), couverture (M04) et inertie (M01) **conservées** ; expérience de coût partiellement transférée (M07, χ^tr) ; la limite de variation de prix ne s'applique pas cette année-là (M04) |
| **Lancer** (nom jamais utilisé + projet achevé) | notoriété 0, couverture 0 (visibilité minimale en magasins d'applications), aucune inertie, perception = réalité ; un même projet peut servir plusieurs marques |
| **Retirer** | la marque disparaît ; ses clients passent en « sans marque » (M01) ; coût exceptionnel de retrait C^ret (migration des clients, résiliations), proportionnel au chiffre d'affaires de la dernière période de la marque |

Le « rôle de la marque » est un texte libre, conservé dans le journal, sans effet sur le moteur (comme dans Markstrat).

### 4.7 Conformité réglementaire

Chaque marque porte un statut de conformité vis-à-vis des seuils annoncés par M10 (sécurité pour Dialoq, conformité pour Codeq). La seule manière de devenir conforme est de **modifier** la marque avec un projet qui atteint le seuil ; la publicité ne change pas la réalité (M02). Les conséquences d'une non-conformité sont définies dans M10.

### 4.8 Précisions de lecture (incrément E6)

Choix d'implémentation qui complètent les équations ci-dessus (journal D24).

**Paramètres.** Les poids a_{m,k} (intensité minimale) et b_{m,k} (complexité) dépendent de la catégorie d'intensité de calcul de chaque attribut, déclarée dans le registre (`monde.marches.*.attributs.*.intensite_calcul`) : forte, moyenne, faible, nulle, infrastructure. Le niveau u_k utilise la forme f_k de M02 (logarithmique pour la mémoire, racine pour les intégrations).

**Marques initiales.** Chaque marque du scénario repose sur un projet achevé en période 0 (`F1-PD-001`…), de spécification et d'intensité de base I^0 données par le scénario. Le scénario est refusé si I^0 est sous I_min. Ces projets comptent dans la nouveauté et dans l'expérience R&D.

**Contrôle des décisions (étape 0).**
- Les opérations de portefeuille sont validées en premier ; le mix et la force commerciale portent sur les marques actives **après** opérations : une marque lancée a son mix dans le même jeu de décisions, une marque retirée n'en a plus.
- L'identifiant d'une marque lancée est attribué par le moteur (séquence suivante du couple entreprise × marché, jamais réutilisée) ; s'il est fourni, il doit être celui-là.
- Noms de marques et de projets : uniques sur toute la partie (toutes entreprises, marques retirées comprises), sans tenir compte de la casse ni des espaces. Deux entreprises qui choisissent le même nom dans la même période : la première dans l'ordre des identifiants le garde.
- L'identifiant d'un nouveau projet est de la forme `F1-PD-003` (lettre du marché) et ne doit pas exister.
- Une étude de faisabilité exclut un budget de développement la même période ; un projet abandonné ne reçoit ni budget ni étude.
- « 5 projets actifs par marché et par période » : projets présents dans le formulaire R&D de la période, hors abandons.

**Achèvement.** Seuls les projets qui reçoivent un budget dans la période sont évalués : un projet en sommeil ne tente pas sa chance chaque année. Le tirage est enregistré (probabilité, valeur, résultat) pour l'audit. Le budget requis d'un projet resté inachevé est indexé sur l'indice des prix de la période suivante.

**Faisabilité et estimation.** L'étude donne, en fin de période, I_min, I^0, BR et le budget restant (BR − B^cum). L'estimation immédiate porte sur le budget restant avant les budgets de la période ; son tirage dépend de la graine, de l'entreprise, d'une empreinte de la spécification et de la période. Elle est disponible pour la plateforme avant la soumission (`m06_rd.estimation`) et enregistrée par le moteur pour les projets listés.

**Décisions par défaut.** Les projets encore en cours sont poursuivis avec le budget de la période précédente (y compris un projet créé à la période précédente) ; un projet achevé ou abandonné ne reçoit plus rien.

**Effets d'une modification ou d'un lancement dans les autres modules.**
- Modification : nouvelle ancre o (M02), apprentissage progressif depuis la perception antérieure ; notoriété, couverture et fidélité conservées ; cumul d'expérience multiplié par χ^tr (M07) ; pas de limite de variation de prix cette année-là.
- Lancement : perception = réalité, notoriété et fidélité nulles, couverture nulle (visibilité minimale en magasins), cumul d'expérience nul même si le projet sert déjà une autre marque ; pas de limite de variation de prix.
- Anti-dumping d'une marque lancée ou modifiée : coût théorique du nouveau projet (intensité sur la courbe d'expérience au cumul transféré, prix du cloud réservé, surcoût de sécurité), faute d'historique de coût.
- Retrait : les clients fidèles passent en non-achat (M01) ; le coût de retrait (C^ret × CA de la marque en t − 1) est une charge exceptionnelle de la division dans la période du retrait ; les commerciaux de la marque qui ne sont pas réaffectés comptent comme départs (M04).

**Reporté.** Le statut de conformité réglementaire (§4.7) arrive avec les événements de M10 (incrément E10), qui publient les seuils.

### 4.9 Précisions de lecture (incrément E10)

Journal D28, à valider. Pour chaque réglementation annoncée (M10), M06 publie la liste des marques actives de son marché dont l'attribut réglementé est sous le seuil (`portefeuille.non_conformes`, public), recalculée après les opérations de portefeuille de chaque période. M01 en tire l'exclusion du périmètre quand la réglementation est en vigueur ; M08 en tire l'amende. Une marque se met en conformité par une **modification** fondée sur un projet achevé dont la spécification respecte le seuil.

## 5. Paramètres

| Paramètre | Sens | Classe | Valeur indicative |
|---|---|---|---|
| I^base_m, a_{m,k} | intensité minimale | S | — |
| B^base_m, b_{m,k} | budget de base, complexité | S / E | mise à jour Dialoq : 0,3 à 2 M€ |
| ν_m, Nv^premier_m | coût de la nouveauté | E | premier Codeq : 5 à 10 M€ |
| κ_c, η | pression coût | E | κ_c ≈ 1,5 ; η ≈ 3 |
| ε | expérience R&D | L (sens) / E | 0,15 |
| w | fenêtre d'achèvement incertain | E | 0,1 |
| F^fs | coût de l'étude de faisabilité | S | 100 k€ (indexé) |
| β_m, U_lo | biais de l'estimation immédiate | E | 0,15 / 0,30 ; 0,2 |
| C^ret | coût de retrait | E | ≈ 10 % du CA de la dernière période |
| Limites (5 marques, 5 projets, 5 estimations) | — | S (repris de Markstrat) | — |

## 6. Interactions et ordre d'exécution

Position : **étape 3** pour les opérations de portefeuille et le statut de conformité, **étape 10** pour l'achèvement des projets (ordre canonique : `05-graphe-causal.md` §2). Les opérations de portefeuille s'appliquent au début de la période. Les budgets de la période sont dépensés et l'achèvement est évalué **en fin de période**, après la simulation du marché ; les projets achevés sont utilisables en t+1. Ils n'influencent donc pas la période où ils sont développés (T6).

Sorties : M02 (ancres o), M07 (I^0, x_sec), M08 (dépenses R&D, coûts de retrait, études de faisabilité), M01 et M08 (conformité), M09 (benchmark : dépenses R&D, nombre de projets).

## 7. Risques d'exploitation et garde-fous

| Exploit potentiel | Garde-fou |
|---|---|
| Pêcher l'estimation idéale par requêtes répétées | 5 requêtes par période ; réponse déterministe par spécification |
| Allouer systématiquement 90 % du budget pour économiser | Achèvement incertain ; échec = un an perdu |
| Toujours viser l'intensité minimale | Développement plus cher (Pr) ; à arbitrer contre le gain de coût de service |
| Sauter directement à des spécifications extrêmes | Nouveauté coûteuse ; intensité et prix élevés ; points idéaux intérieurs (M01) |
| Multiplier les marques clones d'un même projet | Facteur de similarité (M01), coûts de lancement, limite de 5 marques |
| Lancer puis retirer en boucle | Coût de retrait ; notoriété et couverture perdues |

## 8. Tests

- **Achèvement** : B^cum ≥ BR → achevé ; B^cum < 0,9 BR → non achevé ; dans la fenêtre, la fréquence d'achèvement sur 10 000 graines suit p à ±1 point.
- **Reproductibilité** : même graine → mêmes achèvements.
- **Ajustement** : I^req < I_min → I^0 = I_min.
- **Monotonies** : BR croît avec les attributs consommateurs de calcul, avec la nouveauté et avec la pression coût ; il décroît avec l'expérience.
- **Ordres de grandeur** : mise à jour Dialoq dans [0,3 ; 2] M€ ; premier Codeq dans [5 ; 10] M€ (scénario de référence).
- **Estimation** : BR < estimation ≤ (1 + β) BR ; même réponse pour une même spécification dans la même période.
- **Faisabilité** : résultats exacts, disponibles en t+1.
- **Portefeuille** : une modification conserve notoriété, couverture et inertie ; un lancement part de zéro ; un retrait libère les clients ; les limites et l'unicité des noms sont contrôlées côté serveur.

## 9. Visibilité

| Élément | Visible ? |
|---|---|
| I_min, BR, coefficients | **Non**, sauf via faisabilité (exacte, t+1) ou estimation (biaisée, immédiate) |
| Rapport R&D : projets achevés, en cours, en sommeil ; budget cumulé ; budget restant requis ; I^0 et I_min des projets achevés | Rapport privé |
| Attributs, intensité de base et prix de toutes les marques commercialisées | Public (actualités du marché), comme dans Markstrat |
| Dépenses R&D et nombre de projets des concurrents | Étude benchmark |

## Références

- Larréché, J.-C., & Gatignon, H. *Markstrat Participant Handbook* (édition Digital 2023), chap. III §10 et chap. VI §6 (comportement de référence).
- Cooper, R. G. (2001). *Winning at New Products* (3rd ed.). Perseus, sur les coûts et le risque de développement.
- Ulrich, K. T., & Eppinger, S. D. (2016). *Product Design and Development* (6th ed.). McGraw-Hill, sur l'arbitrage coût de développement / coût unitaire.
