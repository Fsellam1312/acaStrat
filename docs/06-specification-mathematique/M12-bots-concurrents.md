# M12 — Bots concurrents (entreprises virtuelles)

> Statut : **v0.2** (2026-12-15) : précisions de lecture des incréments E9 en §10 (journal D27) et E10 en §11 (journal D28, à valider).
> Décisions amont : journal Q19 (5 entreprises, 4 à 6 configurables, bots pour les places libres), principe « les bots utilisent exactement les mêmes études que les humains » (`00-analyse-critique.md` §5 et §7, points 3 et 13), plan de développement (incrément E9 et chasse aux exploits) ; M11 §3.3 (ensemble d'information 𝓘_{f,t}).
> Équivalent Markstrat : entreprises gérées par l'ordinateur quand le nombre d'équipes est inférieur au nombre d'entreprises. **Différences** :
> - les bots suivent des **archétypes stratégiques** explicites ;
> - ils ont trois **niveaux** ;
> - ils n'ont **aucun accès privilégié** au moteur ;
> - leur raisonnement est journalisé pour le débriefing.

## 1. Intention pédagogique

Objectifs servis :
- **A4** : anticiper les mouvements concurrents, puisque les bots réagissent réellement au marché ;
- indirectement, tous les autres objectifs, car les bots garantissent une concurrence crédible quel que soit le nombre d'équipes.

Rôles des bots :
1. **Compléter** une partie : places libres, ou équipe absente reprise en cours de partie.
2. **Entraîner** : mode solo, une équipe contre des bots, pour s'exercer avant la partie notée.
3. **Équilibrer** le jeu : tournois automatisés de la Phase 2 et bots « chasseurs d'exploits ».
4. **Illustrer** des stratégies génériques au débriefing : « l'entreprise virtuelle Défenseur a fait ceci, avec ce raisonnement ».

Le mécanisme doit garantir que les bots :
- **ne trichent pas** ;
- **réagissent aux humains** au lieu de suivre un script, sinon les étudiants les « lisent » en deux tours ;
- ont des comportements **cohérents et explicables** ;
- se situent à un **niveau réglable**.

## 2. Comportement observable attendu

- Un bot achète des études, fixe ses prix, communique, recrute, dimensionne sa capacité, lance des projets R&D et entre ou non sur Codeq, **comme une équipe**, par le même formulaire et sous les mêmes contrôles.
- Ses choix suivent une **logique stratégique reconnaissable** sur plusieurs tours : un spécialiste reste spécialiste.
- Il **réagit** aux actions observables des autres : baisse de prix publique, lancement, réglementation annoncée, hausse de la part de voix mesurée par la veille.
- Il se **trompe** comme une équipe, puisqu'il décide sur des études bruitées et biaisées. Seul le niveau Expert corrige une partie de ces biais, par des méthodes accessibles aux étudiants : triangulation, analyse conjointe plutôt qu'importances déclarées, expérimentation plutôt qu'attribution naïve.
- Il n'est **jamais prévisible au centime** : une petite variabilité tirée de sa graine existe.

## 3. Variables

### 3.1 Entrées

**Uniquement** l'ensemble d'information 𝓘_{f,t} de l'entreprise f (M11 §3.3) :
- les données publiques ;
- ses propres comptes et décisions passées ;
- les études **qu'il a achetées** ;
- son propre journal.

Elles sont lues par la **même interface typée** que l'interface étudiante et que le coach.

Le bot ne sait **pas** si ses concurrents sont humains ou bots : cette information ne fait pas partie de 𝓘.

### 3.2 Paramètres de bot

- archétype A ;
- niveau L ;
- graine ;
- paramètres d'archétype (§5).

### 3.3 Sorties

- Un **jeu de décisions complet**, au même format qu'une équipe (GDD §7) : mix par marque, force commerciale, capacité, R&D et portefeuille, initiatives, études.
- Un **journal** : prévisions avec intervalles, plus un **raisonnement** composé de lignes structurées (règle, données lues, décision).

## 4. Architecture de décision

Chaque période, pour chaque bot, une chaîne fixe en 6 étapes :

```
1. Perception   → croyances B_t (lissées) à partir de 𝓘_{f,t}
2. Diagnostic   → indicateurs : parts, tendances, écarts aux idéaux estimés, menaces, échéances
3. Stratégie    → cibles par marque (segment, position, prix relatif, priorité) selon l'archétype A
4. Tactique     → valeurs cibles d* par levier
5. Lissage      → d_t = d_{t−1} + κ_L (d* − d_{t−1}) + ε ; mise en conformité (budget, bornes, validateurs)
6. Journal      → prévisions, raisonnement
```

### 4.1 Perception et croyances

Les estimations issues des études sont **lissées** pour absorber le bruit d'échantillonnage :

```
B_t(x) = (1 − η_L) · B_{t−1}(x) + η_L · x̂_t      si x est mesuré en t
B_t(x) = B_{t−1}(x)                               sinon (croyance périmée, marquée « ancienne »)
```

Ce lissage s'applique aux idéaux des segments, aux perceptions, aux importances, à la notoriété, aux parts par segment et aux budgets concurrents estimés.

La **tendance** des idéaux v̂_{s,k} est la pente d'une régression sur les 3 dernières mesures disponibles.

**Études achetées**, selon le niveau. Le coût est imputé au budget, comme pour une équipe.

| Niveau | Études par défaut |
|---|---|
| Facile | Prévision de marché (E14) ; enquête consommateurs (E1) une période sur deux |
| Normal | E1, panel consommateurs (E2), échelles sémantiques (E5), veille publicitaire (E8), E14 sur chaque marché où il est présent ou qu'il vise |
| Expert | Celles du niveau Normal, plus la carte perceptuelle (E6), l'analyse conjointe (E7), le panel distributeurs (E4) et le reporting médias (E10). Expérimentations E12 et E13 une période sur deux sur la marque principale |

### 4.2 Diagnostic

Le diagnostic produit, pour chaque marque, ses écarts de position, ses tendances et ses menaces :

- **écart de position** : distance pondérée entre la perception estimée de la marque et l'idéal estimé de son segment cible. Les importances viennent des échelles sémantiques (déclarées et biaisées) en Facile et Normal, de l'analyse conjointe en Expert.
- **tendances** : sur la part de marché publique, la contribution et la notoriété estimée.
- **menaces** :
  - un concurrent a baissé son prix de plus de 10 % sur le même segment cible (prix publics, segment cible déduit des positions) ;
  - un lancement concurrent est proche de sa position (caractéristiques publiques) ;
  - une hausse de la publicité concurrente apparaît dans la veille (E8).
- **échéances** : réglementation annoncée et marque sous le seuil ; génération de GPU annoncée.

### 4.3 Archétypes stratégiques

Les archétypes reprennent la typologie de **Miles & Snow (1978)** et les stratégies génériques de **Porter (1980)**.

| Archétype | Logique | Cibles Dialoq | Codeq | Prix relatif visé | R&D | Communication et distribution | Capacité |
|---|---|---|---|---|---|---|---|
| **Défenseur** | Protéger ses positions historiques | Segments actuels de ses marques | Entrée tardive : quand Codeq dépasse 20 % de la valeur totale des deux marchés, ou au tour 5 au plus tard | ≈ prix idéal estimé ; aligne la moitié d'une baisse concurrente | Mises à jour pour suivre la dérive | Force commerciale Grands comptes forte, notoriété entretenue | Parc propre pour la charge de base |
| **Prospecteur** | Innover et arriver le premier | Segments en croissance ; suit la dérive en avance (τ = 2) | Projet dès le tour 1 ; lancement visé aux tours 2–3 sur Pionniers, puis Startups | 1,10 à 1,20 × prix idéal | Forte, nouvelles marques | Lancements soutenus, contenus et relations presse | Cloud surtout (flexibilité) |
| **Suiveur** | Imiter vite ce qui marche, en mieux | Segment où une marque concurrente est très rentable (CA et contribution publics) | Quand le marché Codeq dépasse un seuil de taille **et** qu'un concurrent y est rentable | ≈ prix de la marque imitée −5 % | Copie différenciée : position du leader + amélioration sur l'attribut le plus important, jamais un clone exact (pénalisé par M01) | Moyenne | Cloud puis parc |
| **Volume** (domination par les coûts) | Volume, courbe d'expérience, prix bas | Grand public, Étudiants | Startups, si la taille le justifie | 0,80 à 0,90 × prix idéal, au-dessus du plancher anti-dumping | Faible ; coût de base minimal | Activation et magasins d'applications | Parc propre important et précoce |
| **Spécialiste** (concentration) | Dominer une niche exigeante | PME et Grands comptes, sécurité élevée | Équipes d'entreprise, conformité | 1,15 à 1,30 × prix idéal | Ciblée : sécurité et conformité, mise en conformité anticipée | Force commerciale et intégrateurs | Juste nécessaire, marge de sécurité faible |
| **Réactif** (niveau Facile seulement) | Absence de stratégie stable | Change de cible quand la part baisse 2 tours de suite | Au hasard de sa graine, après le tour 3 | Suit le prix moyen du marché | Irrégulière | Coupes après chaque mauvais résultat | Ajustée sur les ventes passées |

L'archétype **Réactif** sert au débriefing. Il illustre l'échec d'une stratégie incohérente (le « Reactor » de Miles & Snow).

**Règle de portefeuille** (tous les archétypes sauf Réactif) : les deux marques Dialoq d'un bot visent des segments différents, ou des positions éloignées d'au moins un seuil, pour limiter la cannibalisation. Le Défenseur peut faire exception en créant une marque de flanc face à une attaque.

### 4.4 Tactique par levier

**Positionnement et R&D.**

```
q*_b = B(z̄_{s*}) + τ_{A,L} · v̂_{s*}        (idéal estimé du segment cible, plus la dérive anticipée)
```

- τ dépend de l'archétype et du niveau. Il vaut 0 en Facile : le bot ne voit pas venir la dérive.
- Si l'écart de position dépasse le seuil δ_RD, le bot demande une **estimation immédiate** (biaisée, M06) pour un projet visant q*. Il le finance à hauteur de :
  - l'estimation en Facile et Normal ;
  - l'estimation divisée par le facteur de surestimation **appris** sur ses propres projets en Expert (rapport entre les estimations et les coûts réels de ses projets passés), ou bien une **étude de faisabilité** pour les gros projets.
- **Mise en conformité** :
  - Normal et Expert lancent la modification dès l'annonce de la réglementation si la marque est sous le seuil ;
  - Facile ne réagit qu'à l'entrée en vigueur. Il subit donc l'exclusion, ce qui illustre le coût de l'imprévoyance.

**Prix.**

- **Facile** :
  ```
  p* = p_{t−1} · (1 + 0,5 · Δpart_relative)
  ```
  borné à ±10 %.
- **Normal** :
  ```
  p* = m_A · p̂_estimé
  ```
  où p̂ est le prix idéal estimé par les échelles sémantiques, ou par l'analyse conjointe si elle a été achetée.
  - Plancher : coût de service unitaire × (1 + marge minimale de l'archétype), et règle anti-dumping.
  - Réaction aux menaces selon l'archétype (§4.3).
- **Expert** : **meilleure réponse myope sur son propre modèle**.
  - Le bot estime un modèle logit de part de marché à partir de ses données : utilités partielles de l'analyse conjointe, parts du panel, notoriété de l'enquête, prix publics. Ce modèle n'est **pas** le moteur.
  - Il cherche, sur une grille de 13 prix dans l'intervalle ±30 % autorisé, celui qui maximise sa contribution après marketing estimée, en supposant que les concurrents reconduisent leurs prix.
  - Le résultat est ensuite pondéré par l'archétype, puis lissé.

**Communication.**

- Enveloppe marketing de la marque :
  ```
  α_A × budget disponible × priorité de la marque
  ```
  Puis répartition entre média (en conservant une part de recherche publicitaire de 8 à 12 %), initiatives et budgets digitaux, selon l'archétype.
- **Objectifs perceptuels** : les deux dimensions où l'écart (perception − idéal) × importance est le plus grand.
  - Normal et Expert ne choisissent une dimension que si le produit physique suit, c'est-à-dire si l'écart entre la valeur physique et l'idéal est inférieur à l'écart de perception. Ils évitent ainsi la déception des clients (écart de promesse, M02).
  - Facile n'applique pas ce contrôle.
- **Répartition par média** : d'après les habitudes médias du segment cible (reporting médias E10, si acheté), sinon une répartition par défaut de l'archétype.
- **Allocation entre canaux digitaux** :
  - Normal suit le ROMI attribué du reporting médias, qui est **biaisé** : il tombe dans le même piège que les étudiants ;
  - Expert corrige ce biais par les expérimentations (E12).

**Distribution.**

- Effectifs commerciaux Grands comptes et Intégrateurs proportionnels au poids B2B des cibles.
- Variation bornée à ±20 % par période, pour limiter les coûts d'embauche et de licenciement.
- Bd^app selon le poids B2C, Bd^dir selon la logique d'activation de l'archétype.
- Le Spécialiste surveille la part du direct pour rester sous le seuil de conflit de canal. Il ne le connaît que par les plaintes visibles (baisse de couverture mesurée par le panel distributeurs E4) ou par la documentation publique du jeu.

**Capacité.**

```
D̂_b = Q_{b,t−1} · (1 + ĝ_marché) · (1 + Δpart visée) ;   plan_b = D̂_b · (1 + μ_A)
```

- ĝ vient de la prévision de marché (E14), **biaisée** sur Codeq. L'Expert la corrige par la moyenne de ses erreurs passées.
- Marge de sécurité μ_A : Volume 0,15 ; Défenseur 0,10 ; Prospecteur et Suiveur 0,10 ; Spécialiste 0,05.
- **Achat de parc** : si l'utilisation projetée du parc dépasse 90 % deux périodes de suite et qu'aucune nouvelle génération de GPU n'est annoncée pour t+1, l'archétype achète pour couvrir sa fraction cible de charge de base (Volume 0,7 ; Défenseur 0,5 ; autres 0,3), dans la limite du plafond d'investissement.
- Facile ignore l'annonce de génération.

**Budget.**

- Normal et Expert ajustent leurs décisions pour rester dans le budget, en réduisant au prorata dans l'ordre inverse de leurs priorités.
- Facile peut dépasser et subir les coupes automatiques (M08).

### 4.5 Lissage, variabilité et conformité

```
d_t = d_{t−1} + κ_L · (d* − d_{t−1}) + ε,    ε ~ N(0, (σ_L · |d*|)²) tiré de la graine du bot
```

- **Variables continues** (prix, budgets, effectifs, plan de capacité) : κ_L vaut 0,4 en Facile, 0,7 en Normal, 0,9 en Expert ; σ_L vaut 10 %, 5 % et 2 %.
- **Variables discrètes** (lancement, retrait, achat d'étude) : décision par règle, sans lissage.
- Le jeu de décisions passe par **les mêmes validateurs** que celui d'une équipe : bornes, ±30 % sur le prix, anti-dumping, répartitions à 100 %, plafond de 5 marques par marché. Un rejet est une erreur de bot (journalisée, test §8). La décision rejetée est remplacée par la reconduction.

### 4.6 Journal et raisonnement

Chaque décision est accompagnée de lignes de raisonnement structurées, par exemple :

```
[M12/PRIX/Défenseur/Normal] Marque DQ-Alto : concurrent DQ-Nova −14 % sur Indépendants (prix publics) ;
part −2,1 pts (public) → alignement partiel −7 % ; plancher 31,40 € respecté.
```

- Le bot remplit aussi son journal : prévisions de ventes, de part et de contribution, avec intervalles. Ses prévisions sont évaluées comme celles des équipes (M11 §4.5).
- Raisonnement et journal sont visibles **dans la console uniquement**, et exportables dans le pack de débriefing.

### 4.7 Reprise d'une équipe par un bot, et inversement

- **Équipe absente → bot.** L'enseignant choisit l'archétype, ou laisse le système le **déduire** : archétype le plus proche selon les décisions passées de l'équipe (prix relatif moyen, intensité R&D, concentration sur les segments, part de la force commerciale, capacité propre). Le bot part des décisions et des croyances de l'équipe (études qu'elle a achetées) : pas de rupture brutale.
- **Bot → équipe humaine.** L'équipe reçoit tout l'historique de 𝓘 de l'entreprise : rapports et études achetées par le bot. Le raisonnement du bot ne lui est pas montré, pour que les deux situations restent comparables.

### 4.8 Bots de test (hors parties en classe)

| Bot | Usage |
|---|---|
| **Reconduction** | Reconduit toutes ses décisions : référence pour les tests et pour M11 |
| **Aléatoire borné** | Décisions valides tirées au hasard : tests de robustesse du moteur |
| **Chasseurs d'exploits** | Stratégies extrêmes : prix plancher partout ; tout le budget en publicité ; parc GPU maximal ; marques clones ; zéro R&D ; zéro étude ; rupture volontaire ; inondation de marques. Utilisés dans le protocole de calibration (`10-protocole-calibration.md`) : aucun ne doit dominer durablement un Expert |

## 5. Paramètres

| Paramètre | Sens | Classe | Valeur indicative |
|---|---|---|---|
| η_L | lissage des croyances | E | 0,4 / 0,6 / 0,7 |
| κ_L, σ_L | inertie et variabilité des décisions | E | §4.5 |
| τ_{A,L} | anticipation de la dérive (en périodes) | E | 0 en Facile ; 1 ; 2 pour le Prospecteur |
| m_A | prix relatif visé | E | §4.3 |
| α_A | part du budget consacrée au marketing | E | 0,5 à 0,7 |
| μ_A, fraction de charge de base | capacité | E | §4.4 |
| δ_RD | seuil d'écart déclenchant un projet | E | à calibrer |
| Seuils d'entrée sur Codeq | — | E | §4.3 |
| Panier d'études par niveau | — | E | §4.1 |
| Archétype et niveau de chaque place | — | Console | défaut : archétypes tous différents, niveau Normal |

## 6. Interactions et ordre d'exécution

- Les bots décident **pendant la fenêtre de décision**, après la publication des rapports (M11) et des études (M09) de la période. Ils soumettent automatiquement leur jeu de décisions, qui est verrouillé.
- Leurs décisions ne sont visibles par personne avant la clôture.
- Ils ne lisent jamais les décisions de la période des autres entreprises, humaines ou bots.
- Les bots sont **indépendants** : aucune coordination ni collusion, même entre bots du même archétype.
- **Performance** :
  - Facile et Normal : moins de 50 ms par décision ;
  - Expert : moins de 2 s, grâce à la grille sur son modèle interne, sans appel au moteur.
- **Mode tournoi** : coach, décomposition causale et rapports formatés désactivés. Objectif E9 : 100 parties en quelques minutes sur la machine de référence, en parallélisant sur les cœurs.

## 7. Risques d'exploitation et garde-fous

| Risque | Garde-fou |
|---|---|
| Bot tricheur (accès au moteur) | Entrée limitée à 𝓘_{f,t} par une interface typée ; test de non-triche (§8) |
| Bots prévisibles, exploités par les étudiants | Réaction aux actions observées, variabilité tirée de la graine, archétypes différents, identité non révélée par défaut |
| Bots trop forts (frustration) ou trop faibles (pas de concurrence) | Trois niveaux ; calibration par tournois (Expert ≈ bonne équipe MBA) |
| Bots qui ciblent les humains | Le bot ignore qui est humain |
| Collusion entre bots | Bots indépendants, aucune information partagée |
| Comportement absurde visible | Validateurs, lissage, raisonnement journalisé, tests de cohérence par archétype |

**Choix de conception, à confirmer : transparence sur les bots.** Par défaut, les équipes savent **combien** d'entreprises virtuelles participent, mais pas **lesquelles**. Cela évite que les étudiants « jouent contre la machine » au lieu de jouer le marché. L'enseignant peut les révéler ; elles sont toujours identifiées au débriefing.

## 8. Tests

- **Non-triche** (test par propriété) : pour un même 𝓘_{f,t}, modifier n'importe quelle variable hors de 𝓘 (vraies perceptions, idéaux réels, décisions courantes des concurrents, caractère humain ou bot des concurrents) ne change pas les décisions du bot.
- **Validité** : sur 1 000 états tirés au hasard, 100 % des jeux de décisions passent les validateurs sans rejet.
- **Budget** : les bots Normal et Expert ne déclenchent jamais de coupe automatique.
- **Déterminisme** : même graine et même 𝓘, mêmes décisions au bit près.
- **Réaction** : une baisse de prix concurrente de 20 % sur son segment cible déclenche une réponse du Défenseur Normal à la période suivante ; un lancement concurrent proche déclenche un diagnostic de menace.
- **Réglementation** : les bots Normal et Expert sont conformes à la date d'effet dans au moins 90 % des parties ; les bots Facile ne le sont pas, par construction.
- **Cohérence d'archétype** : sur 8 tours, le prix relatif moyen et la concentration par segment restent dans la zone de l'archétype dans au moins 90 % des parties (sauf Réactif).
- **Hiérarchie des niveaux** : en tournoi, à archétypes égaux, Expert bat Normal et Normal bat Facile en indice final dans environ 70 % des parties (cible de calibration).
- **Pas d'archétype dominant** : sur l'ensemble des scénarios de référence, chaque archétype non Réactif gagne au moins une part significative des parties dans au moins un scénario, et aucun ne gagne plus de 50 % des parties dans tous les scénarios. Ces seuils sont à fixer dans le protocole de calibration.
- **Performance** : objectif de l'incrément E9.

## 9. Visibilité

| Élément | Visible ? |
|---|---|
| Nombre d'entreprises virtuelles | Public |
| Identité des entreprises virtuelles | Console ; équipes si l'enseignant le décide ; toujours au débriefing |
| Archétype, niveau, raisonnement, journal du bot | Console ; pack de débriefing |
| Décisions et résultats d'un bot | Comme pour toute entreprise : public ou privé selon M11 |

## 10. Précisions de lecture (incrément E9)

Choix d'implémentation qui complètent la fiche (journal D27).

**Ce que le bot lit.** Un bot reçoit sa vue `VueEquipe` (M11) et les **règles publiques** (`ReglesPubliques`) : une liste blanche des paramètres publiés dans le manuel (limites des formulaires, barèmes de coûts, prix des études, générations de GPU annoncées, poids de l'indice, canaux, paramètres des bots). Les paramètres de comportement des clients (idéaux, importances, élasticités, dérives) n'y figurent pas ; demander une clé non publiée lève une erreur. Le paquet `engine/bots` n'importe que `engine.vues` et ses propres modules (test d'architecture). Le bot est sans mémoire : ses croyances sont recalculées à chaque période à partir de l'historique de sa vue (lissage exponentiel des études achetées), ce qui le rend rejouable et permet la reprise d'une équipe à tout moment.

**Études.** Chaque niveau achète un panier fixe (registre `m12.niveaux.*.etudes`) : Facile E14, et E1 une période sur deux ; Normal E1, E2, E5, E8 et E14 ; Expert en plus E4, E6, E7 et E10, et E12 et E13 une période sur deux. Les études sont payées comme celles d'une équipe. En tournoi, une étude d'une période et d'un marché n'est calculée qu'une fois par partie (syndication) ; E10 est filtrée par acheteur après calcul, E12 et E13 restent propres à l'acheteur.

**Prix de référence.** E5 ne mesure pas de prix idéal : le prix visé du Normal est le milieu de la bande de prix relatif de l'archétype, appliqué au prix moyen des **concurrents** du segment cible, pondéré par les parts du panel E2 (les marques du bot sont exclues : sinon le bot Volume poursuit sa propre baisse). Pendant un repositionnement (segment actuel différent du segment visé et écart supérieur à δ_RD), le prix est **maintenu** jusqu'à la modification de la marque. Le Suiveur se place à 5 % sous la marque imitée ; le Défenseur aligne 50 % de la baisse d'un concurrent sur son segment.

**Meilleure réponse de l'Expert.** Modèle logit estimé sur ses seules données : utilités de l'analyse conjointe E7 interpolées sur les niveaux, notoriété E1 en poids d'attention, échelle λ ajustée par segment aux parts du panel E2. Sur une grille de 13 prix dans la limite de ±30 %, il maximise un objectif **aligné sur l'indice publié** (variations relatives de la contribution, de la part de valeur et du chiffre d'affaires, pondérées 0,45, 0,20 et 0,20), les concurrents gardant leurs prix. Le prix visé mélange ce prix (poids 0,25) et celui de l'archétype. Le modèle est myope (une période) ; avec un poids de 0,5, il surestimait le gain d'une hausse de prix et l'Expert perdait contre le Normal.

**R&D et portefeuille.** Un projet est créé quand la distance pondérée entre la marque et sa cible dépasse δ_RD = 0,6. Le Normal demande une estimation immédiate (budget nul), puis finance l'estimation ; l'Expert commande une étude de faisabilité et finance le montant exact (+3 %). Un projet porte le nom de sa marque (`F2-D-01 v4`) ; à son achèvement, le bot **modifie** la marque. Les lancements de nouvelles marques, l'entrée sur Codeq et la conformité réglementaire sont reportés à E10 (le scénario de test n'a ni Codeq ouvert ni réglementation). Les initiatives marketing ne sont pas utilisées.

**Effectifs commerciaux.** Le ratio de référence (ETP par siège vendu dans le canal) est tiré des décisions de la période 0 et des ventes par canal privées ; l'effectif visé = ratio × demande × habitude du segment cible pour le canal × multiplicateur de l'archétype, borné à ±20 % par période.

**Conformité budgétaire.** Le bot recalcule ses engagements selon les règles de M08 (au centime) et réduit, dans l'ordre : publicité et digital, financement R&D différé, études (de la dernière à la première), recrutements. Les prêts sont déduits (échéance de t+1).

**Prix minimal.** Comme une équipe dont le formulaire affiche le prix minimal (anti-dumping), un bot dont le jeu est refusé pour cette seule raison relève son prix à 1,01 × le prix minimal et revérifie (au plus 5 fois). Ces corrections sont comptées à part des rejets ; dans les tournois mesurés, il n'y en a eu aucune.

**Mode tournoi** (`acastrat tournoi`). Compositions « rotation » (permutations des 5 archétypes stratégiques, mélangées), « niveaux » (un archétype, niveaux Expert, Normal, Normal, Facile en rotation des places) et « fixe ». Parties en parallèle (un processus par cœur). Sorties `tournoi.json` et `tournoi.md` : victoires, rang et indice moyens, coupes, rejets, prix relatif et concentration (ventes vraies, console), cohérence de prix (bande ± 0,10), hiérarchie des niveaux.

**Mesures (scénario de test, 8 périodes, 4 processus).**

| Mesure | Résultat |
|---|---|
| Tournoi de 100 parties, Normal, rotation | 48 s (1,8 s par partie) ; 3 200 jeux de décisions, 0 rejet, 0 correction, 0 coupe |
| Temps de décision | ≈ 2 ms (Facile, Normal), ≈ 20 ms (Expert) ; limites 50 ms et 2 s |
| Victoires (rotation Normal) | Suiveur 52 %, Défenseur 36 %, Spécialiste 20 %, Volume 9 %, Prospecteur 6 % |
| Cohérence de prix (rotation Normal) | Défenseur 99 %, Prospecteur 97 %, Suiveur 100 %, Volume 84 %, Spécialiste 75 % |
| Hiérarchie (niveaux, 60 parties) | Normal > Facile 73 à 77 % ; Expert > Facile 72 à 78 % ; **Expert > Normal 46 à 50 %** |

Les deux derniers points sont **sous la cible** : l'Expert ne bat pas encore le Normal (cible 60 à 80 %), le Spécialiste et le Volume sortent parfois de leur bande de prix, et le Prospecteur gagne peu (son avantage, l'anticipation et l'entrée sur Codeq, n'existe pas dans le scénario de test). Ce sont des cibles de calibration de la phase 2 (`10-protocole-calibration.md`, étape 9), à mesurer sur le scénario de référence.


## 11. Précisions de lecture (incrément E10)

Choix d'implémentation qui complètent la fiche (journal D28, à valider).

**Entrée sur Codeq.** Tant qu'il n'est pas sur Codeq, un bot achète la prévision E14 de Codeq à chaque période. Quand la règle de son archétype est remplie, il achète E5 (besoins des segments), crée le projet le tour suivant sur le segment visé (spécification : idéal estimé, inflexion de l'archétype, seuils réglementaires annoncés) et lance la marque à l'achèvement du projet (`{F}-C-01`, nom « {F} Code »).

| Archétype | Règle d'entrée (registre `m12.archetypes.*.entree_codeq`) | Segment visé |
|---|---|---|
| Prospecteur | dès le tour 1 ; projet financé dès sa création (9 M€ indexés, au plus 60 % du budget) : lancement au tour 3 | croissance prévue la plus forte |
| Défenseur | Codeq ≥ 20 % de la valeur des deux marchés, ou projet décidé pour un lancement au tour 5 au plus tard | plus grand potentiel (E14) |
| Suiveur | Codeq ≥ 30 000 sièges et une marque concurrente vend sur Codeq pour une entreprise à contribution positive | segment de la marque leader |
| Volume | Codeq ≥ 60 000 sièges | Startups |
| Spécialiste | dès le tour 3 | Équipes d'entreprise |
| Réactif | au hasard de sa graine (25 % par tour) dès le tour 4 | au hasard |

L'entrée est reportée si trois périodes de plafond R&D (45 % du budget) ne couvrent pas 9 M€ : un bot dont le budget est trop faible n'engage pas un projet qu'il ne peut pas financer. Le financement d'un projet en cours repart de la **dernière** estimation (ou faisabilité) lue dans ses rapports, moins ce qui a été dépensé depuis, au plus le plafond de la période ; la conformité budgétaire **réduit** ce financement au lieu de l'annuler.

**Lancement.** Prix : prix de référence des concurrents du segment ; sur un marché à moins de trois marques concurrentes, il est mélangé au prix moyen public des autres marchés (poids des concurrents manquants), sans quoi deux bots aux prix relatifs supérieurs à 1 se relancent sans fin ; plancher : coût estimé (intensité du projet × coût par UC de ses marques) couvert dans le canal le moins rémunérateur, plus 10 %. Capacité : 50 % du potentiel E14 du segment visé, divisé par le nombre de marques présentes plus une. Publicité : poids moyen des marques de l'entreprise, sans lissage la première année. Habitudes d'achat inconnues : répartition uniforme entre canaux.

**Conformité réglementaire.** Normal et Expert retiennent une réglementation dès son annonce ; le Facile seulement quand elle s'applique à la période décidée. Un projet en cours dont la spécification est sous le seuil est abandonné. Une marque dont les caractéristiques (après la modification de la période) sont sous le seuil reçoit un projet conforme, **financé dès sa création** (`m12.budget_conformite` : 1 M€ sur Dialoq, 6 M€ sur Codeq, indexés) : le préavis de deux tours ne laisse pas le temps d'attendre une estimation. Mesure : sur 4 graines, les marques des bots Normal et Expert sont toutes conformes à la date d'effet ; celles du Facile ne le sont qu'un tour plus tard.

**Événements.** Le bot lit les événements dans les actualités : génération de GPU annoncée (achat de parc reporté), hausse des coûts commerciaux (engagements), contrôle des prix (hausse bornée).

**Mesures (4 bots Normal, 10 tours).** Le Prospecteur lance au tour 3 et ses ventes suivent une courbe en S (2 000 sièges au tour 4, 288 000 au tour 10) ; le Défenseur lance au tour 5 ; le Volume décide d'entrer au tour 8 ; le Spécialiste, au budget trop faible, reporte. Aucun rejet, aucune coupe.

## Références

- Miles, R. E., & Snow, C. C. (1978). *Organizational Strategy, Structure, and Process*. McGraw-Hill (Défenseur, Prospecteur, Analyste, Réactif).
- Porter, M. E. (1980). *Competitive Strategy*. Free Press (domination par les coûts, différenciation, concentration).
- Gatignon, H., Anderson, E., & Helsen, K. (1989). Competitive reactions to market entry. *Journal of Marketing Research*, 26(1).
- Leeflang, P. S. H., & Wittink, D. R. (1996). Competitive reaction versus consumer response: do managers overreact? *International Journal of Research in Marketing*, 13(2).
- Larréché, J.-C., & Gatignon, H. *Markstrat Participant Handbook* (édition Digital 2023) : entreprises gérées par la simulation quand les équipes sont moins nombreuses.
