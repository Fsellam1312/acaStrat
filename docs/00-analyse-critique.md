# 00 — Analyse critique initiale du projet acaStrat

> Statut : **document de travail v0.1** (Phase 0). **Partiellement remplacé** : les décisions de `01-journal-grilling.md` font foi en cas de conflit (notamment D1, D3, D4, D6, D7, D8 et D9). Sert de base de discussion avant les décisions structurantes.
> Il sera ensuite décomposé en documents de référence (GDD, spécification mathématique, modèle de données, architecture, ADR).

## Conventions de statut

Chaque affirmation importante porte une étiquette :

| Étiquette | Sens |
|---|---|
| **[FAIT]** | Documenté dans la littérature ou dans une documentation publique. Référence fournie. |
| **[À VÉRIFIER]** | Information que je crois exacte mais qui doit être confirmée sur source primaire avant d'être utilisée. |
| **[HYPOTHÈSE]** | Conjecture raisonnable, à tester (playtest, simulation, pilote). |
| **[RECO]** | Recommandation d'ingénierie ou de méthode. |
| **[CHOIX GD]** | Choix de game design : arbitraire par nature, assumé, justifié pédagogiquement. |

---

## 1. Verdict de faisabilité

**Faisable, à condition de redéfinir ce que « profondeur » veut dire.**

- **[FAIT]** Markstrat a été conçu en 1977 par Jean-Claude Larréché et Hubert Gatignon (INSEAD) et raffiné pendant plus de quarante ans. Sa crédibilité tient moins au nombre de variables qu'à la **cohérence d'un petit nombre de mécanismes interdépendants** et à des données d'étude réalistes.
- **[HYPOTHÈSE]** Le périmètre listé dans le cahier des charges représente environ 250 notions. Les implémenter toutes comme leviers de décision distincts produirait un jeu **plus large mais moins profond** que Markstrat : impossible à calibrer, impossible à expliquer aux étudiants, impossible à débriefer.
- **[RECO]** Distinguer trois choses que la liste mélange :
  1. **Les mécanismes du moteur** (une quinzaine, fortement couplés) ;
  2. **Les leviers de décision** exposés aux équipes (40 à 80 par période, selon le niveau) ;
  3. **Les concepts que l'étudiant doit mobiliser** (frameworks, KPI) : ils doivent *émerger* des mécanismes, pas devenir des boutons.
  Exemples : la cannibalisation, les barrières à l'entrée, la matrice BCG, la courbe d'expérience perçue ou l'élasticité croisée ne doivent pas être des modules. Ce sont des **propriétés émergentes** d'un bon modèle de choix, de coûts et de concurrence.

**Estimation d'effort, en ordre de grandeur [HYPOTHÈSE]** (développement assisté par agents IA, avec un concepteur expert, vous, disponible pour arbitrer) :

| Jalon | Contenu | Ordre de grandeur |
|---|---|---|
| J1 : moteur jouable en ligne de commande / notebook | 1 marché, 4–5 segments, produit + prix + pub + force de vente + production + 3 études, bots simples | 2 à 3 mois |
| J2 : pilote en classe (Master) | + interface web étudiants/enseignant, LAN, sauvegarde, 10–12 études, finances complètes | +3 à 4 mois |
| J3 : niveau MBA | + 2e marché émergent, digital/growth intégré, bots stratégiques, outils de débrief, calibration par tournois | +4 à 6 mois |
| J4 : niveau Executive / extensions | scénarios multiples, chocs macro, rôles, LLM optionnel | continu |

Le risque principal n'est pas technique : il réside dans **la calibration et l'équilibrage**, qui consommeront probablement plus de la moitié de l'effort total.

---

## 2. Ce que Markstrat fait, et ce qu'il faut absolument retrouver

### 2.1 Mécanismes connus de Markstrat [À VÉRIFIER sur documentation publique StratX avant figement]

- Industrie fictive et abstraite (biens durables électroniques imaginaires), avec un **marché établi** et un **marché émergent** qui apparaît en cours de partie.
- 4 à 6 entreprises concurrentes, partant de positions initiales différenciées.
- Segments de consommateurs dotés de **points idéaux** dans un espace perceptuel ; ces points idéaux **dérivent dans le temps**.
- Produits définis par des **caractéristiques physiques** issues de projets de R&D ; les perceptions découlent des caractéristiques physiques, de la publicité de positionnement et du prix.
- Publicité avec un objectif de **positionnement perceptuel** (déplacement de la perception sur des échelles sémantiques), en plus de la notoriété.
- Force de vente allouée par **canal de distribution**.
- Planification de la production avec stocks, coûts de stockage et ruptures.
- **Études de marché payantes** : panels consommateurs et distributeurs, échelles sémantiques, cartes MDS, analyse conjointe, prévisions, benchmarks de dépenses concurrentes, expérimentations publicitaires.
- Pilotage par un budget marketing alloué par la direction générale selon la performance ; indicateurs de type contribution marketing nette et indice boursier.

### 2.2 Les invariants pédagogiques à conserver absolument [RECO]

1. **Le positionnement est mesurable et déplaçable.** L'étudiant voit, sur une carte perceptuelle, l'écart entre sa marque et le point idéal d'un segment, et il doit arbitrer entre deux voies pour le réduire : changer le produit (R&D, lent, coûteux, durable) ou changer la perception (publicité, rapide, fragile, limité par la crédibilité).
2. **Les segments bougent.** Une stratégie juste au tour 1 devient fausse au tour 5. C'est ce qui oblige à acheter de l'information et à anticiper.
3. **Le marché émergent.** C'est le cœur pédagogique de l'arbitrage exploitation/exploration (Ansoff, BCG, cycle de vie, diffusion de Rogers) : il faut investir en R&D sur un marché qui ne rapporte encore rien.
4. **L'information est payante et imparfaite.** La qualité de l'information devient un avantage concurrentiel.
5. **Une contrainte budgétaire dure** qui force les arbitrages.
6. **La concurrence est réelle** : les parts de marché sont un jeu à somme nulle à court terme, mais la taille du marché ne l'est pas.
7. **Un débriefing riche**, rendu possible par la traçabilité des causes.

### 2.3 Limites de Markstrat qui justifient le projet [HYPOTHÈSE, à confirmer par l'analyse documentaire]

- Le modèle financier est centré sur la contribution marketing : il n'y a pas, à ma connaissance, de bilan complet, de BFR, de dette ni de valorisation DCF. [À VÉRIFIER]
- Le marketing digital, la rétention et les modèles par abonnement occupent une place limitée ou annexe.
- Le monde est abstrait (c'est aussi une force : voir la décision D1).
- Le coût de licence par étudiant.
- Le débriefing et l'évaluation de la qualité du raisonnement (et pas seulement du résultat) sont peu instrumentés.

### 2.4 Autres simulateurs à étudier en Phase 0 [RECO]

Capsim/Capstone (stratégie globale), Marketplace Simulations (Innovative Learning Solutions), PharmaSim (Interpretive Simulations, sur le funnel notoriété → essai → réachat), Cesim Marketing, Mimic Pro (Stukent, sur le digital opérationnel), les simulations de Harvard Business Publishing. Pour chacun : leviers, modèle de demande apparent, études proposées, durée de session, retours enseignants.

### 2.5 Propriété intellectuelle [RECO, ceci n'est pas un avis juridique]

Les idées et les principes ne sont pas protégeables ; l'expression l'est (code, textes, manuels, visuels, noms, données de scénario). À ne pas reprendre : noms de produits ou de marchés, convention de nommage des équipes et des marques, textes des manuels, valeurs de paramètres, mise en page des rapports, charte graphique. Tenir un **registre de provenance** des idées de design, pour pouvoir justifier l'originalité.

---

## 3. Challenges sur les propositions du cahier des charges

### 3.1 « Pas de coefficients arbitraires »

**[FAIT]** La littérature fournit des **ordres de grandeur empiriques** (méta-analyses), pas des paramètres directement utilisables :

| Grandeur | Valeur de référence | Source |
|---|---|---|
| Élasticité-prix moyenne | ≈ −2,6 (forte dispersion) | Bijmolt, van Heerde & Pieters (2005), *JMR* |
| Élasticité publicitaire | ≈ 0,12 à court terme, ≈ 0,24 à long terme | Sethuraman, Tellis & Briesch (2011), *JMR* |
| Élasticité de la force de vente | ≈ 0,3 | Albers, Mantrala & Sridhar (2010), *JMR* |
| Bass : coefficient d'innovation p | ≈ 0,03 | Sultan, Farley & Lehmann (1990), *JMR* |
| Bass : coefficient d'imitation q | ≈ 0,38 | Sultan, Farley & Lehmann (1990), *JMR* |
| Courbe d'expérience | progress ratio médian ≈ 80 % | Dutton & Thomas (1984), *AMR* |

**Conséquence importante [RECO]** : ces valeurs ne doivent pas être des **paramètres d'entrée**, mais des **cibles de validation**. Dans un modèle logit, l'élasticité-prix n'est pas un paramètre : elle **émerge** du coefficient prix, des parts de marché et de l'hétérogénéité. Saisir à la fois un logit *et* une élasticité, c'est faire un **double comptage** (c'est exactement le type d'incohérence que vous voulez éviter). Le protocole de calibration consiste donc à ajuster les paramètres structurels jusqu'à ce que les élasticités *simulées* tombent dans les fourchettes de la littérature.

**[RECO]** Créer un **registre de paramètres** (fichier YAML versionné) où chaque paramètre porte : sa valeur, sa plage admissible, son unité, sa classe (`litterature` / `scenario` / `equilibrage`), sa source et sa justification. Un test automatisé refuse tout paramètre sans provenance.

### 3.2 La liste de modèles mathématiques : critique et simplification

Plusieurs modèles de la liste se recoupent ou ne sont pas de même nature :

| Modèle proposé | Verdict | Justification |
|---|---|---|
| Théorie de l'utilité aléatoire | **Fondation** | C'est le cadre ; logit et logit mixte en sont des cas particuliers (McFadden 1974 ; Train 2009, *Discrete Choice Methods with Simulation*). |
| Logit multinomial | **Insuffisant seul** | Propriété IIA : une nouvelle marque prend des parts proportionnellement à tout le monde. Cela **interdit une cannibalisation réaliste**, qui est pourtant un objectif pédagogique clé. |
| Logit imbriqué / mixte | **Retenu sous forme de mixed logit à tirages fixes** | L'hétérogénéité intra-segment (coefficients aléatoires) brise l'IIA, produit une cannibalisation et des substitutions réalistes. Voir §4. |
| Analyse conjointe | **Ce n'est pas un modèle du moteur, c'est une étude** | Excellente idée : l'étude « analyse conjointe » estime réellement, par régression, les utilités partielles à partir d'un échantillon synthétique tiré de la population du moteur. |
| Élasticités propres et croisées | **Sorties, pas entrées** | Elles sont calculées à partir du modèle de choix et servent à la validation et à une étude payante. |
| Fonctions d'utilité | Fondation | Spécifiées dans le modèle de choix. |
| Fonctions de Hill / courbes de réponse | **Un seul objet** | Une courbe de réponse saturante (Hill ou exponentielle modifiée) par levier média. |
| Adstock | **Retenu** | Stock publicitaire géométrique (Broadbent 1979), dans la filiation du *goodwill* de Nerlove & Arrow (1962). Associé à Hill comme dans les MMM modernes (Jin et al. 2017, Google). |
| Chaînes de Markov | **Remplacé** | La fidélité est mieux traitée par un **terme d'inertie dans l'utilité** (Guadagni & Little 1983) : même effet, sans matrice de transition à paramétrer à la main, cohérent avec le choix. |
| Modèles de survie | **Retenu sous une forme précise** | Pour l'abonnement, modèle *shifted-beta-geometric* (Fader & Hardie 2007) : rétention hétérogène, churn décroissant par cohorte, ce qui est réaliste et pédagogique. |
| Modèles de cohortes | Sortie | Ce sont des vues sur l'état du moteur (comptabilité des clients par date d'acquisition). |
| Bass | **Retenu pour la taille de catégorie du marché émergent** | Avec une version généralisée intégrant prix et marketing (Bass, Krishnan & Jain 1994). Le choix de marque reste géré par le logit : Bass pilote *combien* adoptent la catégorie, le logit *quelle marque*. |
| Effets de réseau | Optionnel, à cantonner | Risque majeur de boucle de rétroaction explosive (« le gagnant rafle tout »). Si retenu : borné, retardé d'une période, plafonné. |
| Courbes d'expérience | Retenu | Coût unitaire en fonction de la production cumulée. |
| Économies d'échelle | Retenu | Via coûts fixes de capacité et coût variable dépendant du taux d'utilisation. À ne pas cumuler naïvement avec la courbe d'expérience. |
| DCF | Retenu **comme indicateur de valorisation** | Il ne pilote pas la simulation. |
| Monte-Carlo | **Hors du cœur** | Outil de calibration, d'analyse de risque côté enseignant et d'étude « prévisions ». Le tour lui-même doit être calculé sur des espérances, sinon le bruit masque les causes. |
| Théorie des jeux | **Pas un module** | Elle émerge des interactions ; on l'utilise pour analyser l'équilibrage (recherche d'équilibres, stratégies dominantes) et pour concevoir les bots. Il y a une exception intéressante : les **enchères publicitaires** (§4.5). |
| Multi-agents | **Hybride** | Voir §4.1. |

**Modèles manquants à ajouter [RECO] :**
- **Formation de l'ensemble de considération** : modèle de choix en deux étapes (Hauser & Wernerfelt 1990 ; Roberts & Lattin 1991). C'est indispensable pour articuler notoriété, distribution et choix : on ne peut pas choisir une marque qu'on ne connaît pas ou qu'on ne trouve pas.
- **Prix de référence et aversion à la perte** (Kalyanaram & Winer 1995 ; asymétrie gain/perte d'après Kahneman & Tversky 1979, appliquée au prix par Hardie, Johnson & Fader 1993). Cela fonde les promotions, les prix psychologiques et les effets de long terme des remises.
- **Inférence qualité-prix** : le prix comme signal de qualité pour les segments peu informés.
- **Modèle de capital-marque** (Keller 1993) opérationnalisé comme stock latent (notoriété, image, associations) alimentant l'utilité.
- **Valorisation par la base clients** (Gupta, Lehmann & Stuart 2004) pour relier CLV et valeur de l'entreprise.
- **Enchères GSP** (Edelman, Ostrovsky & Schwarz 2007), sous forme simplifiée, pour le SEA.

### 3.3 « Le marketing digital comme composante »

Vous avez raison sur le principe. **Le risque [HYPOTHÈSE]** est de construire deux jeux juxtaposés : un jeu de marque façon Markstrat et un jeu de funnel façon tableau de bord Google Ads, qui ne se parleraient pas.

**[RECO]** Un **parcours client unique** pour tous les canaux :

```
Exposition (médias offline, SEO, SEA, social, influence, PR, bouche-à-oreille)
  → Notoriété (stock avec rétention)
  → Considération (notoriété × disponibilité × adéquation perçue)
  → Choix (mixed logit sur l'ensemble considéré)
  → Achat (sous contrainte de stock et de canal)
  → Expérience (satisfaction = performance réelle − attentes)
  → Rétention / réachat / recommandation
```

Chaque canal se distingue par : son **coût unitaire** (CPM, CPC), sa **courbe de saturation**, son **ciblage** (répartition des expositions entre segments), sa **persistance** (rémanence), son **effet sur la perception** (le *brand* déplace l'image, la *performance* convertit l'intention existante) et son **délai**. On obtient ainsi l'arbitrage *branding vs performance* sans règle ad hoc : la performance marketing convertit une demande que le branding a créée. La couper paraît rentable à un horizon de deux périodes et coûte cher à cinq.

**[RECO] Proposition différenciante :** le moteur connaît la vraie contribution de chaque canal, mais les équipes ne voient que des **rapports d'attribution biaisés** (last-click par défaut), comme dans la réalité. Elles peuvent acheter un *MMM* ou lancer une *expérimentation (geo-test / holdout)* pour approcher la vérité. Cela met en pratique attribution, MMM, A/B testing et causalité : c'est rare dans les simulateurs existants et très actuel.

### 3.4 La granularité temporelle

**[HYPOTHÈSE]** « Un tour = une année » est cohérent pour la R&D et la stratégie, mais trop grossier pour le churn, les cohortes, la saisonnalité, l'adstock digital et la gestion des stocks.

**[RECO]** Séparer **période de décision** (configurable : année, semestre ou trimestre) et **pas interne du moteur** (mois). Un tour annuel exécute 12 pas internes avec des décisions constantes ou planifiées (calendrier promotionnel, saisonnalité des campagnes). Cela donne de la profondeur sans ajouter de décisions.

### 3.5 Finance complète

**[RECO forte]** La finance à trois états (compte de résultat, bilan, flux de trésorerie) est un vrai différenciateur, mais c'est la principale source d'incohérences possible. Solution : **comptabilité en partie double au cœur du moteur**. Chaque flux est une écriture débit/crédit dans un journal ; les trois états sont *dérivés* du grand livre et ne sont jamais calculés séparément. Les tests vérifient les invariants à chaque pas : actif = passif + capitaux propres, variation de trésorerie = somme des flux, aucun stock négatif, etc.

**[CHOIX GD à trancher]** Budget alloué par une « maison mère » (logique Markstrat, centrée marketing) ou entreprise autonome avec dette et levée de fonds (logique CEO). Recommandation : une **business unit d'un groupe**, avec un budget de base lié à la performance, plus un accès à des financements (dette interne au taux du groupe, augmentation de capital exceptionnelle sur dossier). Cela garde la contrainte budgétaire et rend la trésorerie, le BFR et le coût du capital signifiants.

### 3.6 La faillite

**[RECO]** C'est un angle mort classique : une équipe en faillite au tour 3 d'un cours de 8 tours est un échec pédagogique. Prévoir un mécanisme de **plan de sauvetage** (recapitalisation par le groupe avec pénalité de gouvernance, perte de points au classement, contraintes imposées). La faillite devient alors un événement pédagogique, pas une sortie du jeu.

### 3.7 Rôles multiples dans une équipe

**[HYPOTHÈSE]** Des rôles cloisonnés (le CFO ne voit que la finance) produisent des silos et des étudiants passifs. **[RECO]** Tout le monde voit tout dans son entreprise. Les rôles déterminent **qui propose** (édition des sections) et **qui valide** (le CEO verrouille la soumission ; le CFO doit approuver le budget). C'est plus réaliste et cela crée des débats internes.

### 3.8 Le niveau Bachelor → Executive avec un seul logiciel

**[RECO]** Un même moteur, des **profils de complexité** : modules activés, nombre de segments, études disponibles, finance simplifiée ou complète, bruit des études, aides contextuelles. Le profil fait partie du scénario versionné.

---

## 4. Architecture du moteur proposée (première esquisse)

### 4.1 Modèle de population : hybride agents / agrégats

**[RECO]** Une modélisation multi-agents complète (des millions de consommateurs individuels tirés aléatoirement) est séduisante mais bruitée, lente à calibrer et difficile à expliquer. Une modélisation purement agrégée par segment perd l'hétérogénéité.

Compromis recommandé : **population synthétique pondérée**. Chaque segment est représenté par N « consommateurs types » (par exemple 500 à 2 000 par segment), chacun avec ses coefficients tirés une fois pour toutes à l'initialisation (graine fixe) et un poids démographique. À chaque pas, on calcule pour chaque consommateur type la **probabilité** de choix (logit) : c'est un *mixed logit* par tirages fixes, déterministe et lisse. L'aléa ne joue que là où il est voulu (événements, bruit des études).

Avantages : hétérogénéité réelle, cannibalisation réaliste, études de marché calculables par échantillonnage sur cette population, coût de calcul négligeable (de l'ordre de 10⁵ à 10⁶ opérations vectorisées par pas avec NumPy).

### 4.2 Espace des attributs : physique → perçu → utilité

```
Caractéristiques physiques (R&D)  ──┐
Publicité de positionnement       ──┼──► Attributs perçus ──► Utilité ──► Choix
Prix (signal qualité)              ──┤                         ▲
Capital-marque (halo)              ──┘                         │
                         Point idéal du segment (dérive) ──────┘
```

- L'utilité d'un attribut est une **fonction de distance au point idéal** (idéal *idéal-point* pour les attributs à optimum intérieur, monotone pour les attributs « plus c'est mieux », éventuellement à la Kano : seuil de base, linéaire, enthousiasme).
- La publicité ne peut déplacer la perception que **dans une limite de crédibilité** autour de la réalité physique, ce qui supprime la stratégie dominante « tout par la pub ».
- Les cartes perceptuelles des études sont produites par **MDS / analyse factorielle sur des données d'enquête synthétiques bruitées**, pas en affichant les variables internes.

### 4.3 Ordre d'exécution d'un pas interne [RECO]

1. **Environnement** : macroéconomie, taille et dérive des segments, coûts média et matières.
2. **Application des décisions** : avancement des projets R&D, capacités, prix, budgets.
3. **Médias** : dépenses → expositions (coûts, enchères, saturation) → mise à jour des stocks (notoriété, perceptions).
4. **Distribution** : couverture et disponibilité par canal.
5. **Demande** : taille de catégorie (macro, Bass pour le marché émergent) → considération → choix → demande désirée.
6. **Offre** : allocation sous contrainte de stock ; les ruptures redirigent une partie de la demande vers un second choix (une seule itération, bornée).
7. **Base clients** : rétention, churn, satisfaction, bouche-à-oreille **appliqué au pas suivant**.
8. **Comptabilité** : écritures en partie double.
9. **Information** : génération des données brutes alimentant rapports et études.

**Règle de stabilité :** aucune rétroaction intra-pas. Toute boucle (bouche-à-oreille, effets de réseau, capital-marque, budget lié à la performance) passe par un **retard d'au moins un pas**, avec des gains de boucle inférieurs à 1 vérifiés par test.

### 4.4 Déterminisme

- **[RECO]** Générateur NumPy `PCG64` avec `SeedSequence` : une sous-graine par (session, tour, module). Ainsi, modifier le module distribution ne change pas les tirages des études.
- Résultats de chaque tour stockés intégralement : la reproductibilité est vérifiée par re-simulation, pas supposée.
- Version du moteur et version du scénario figées dans la session : on ne met pas à jour le moteur au milieu d'une partie.

### 4.5 Concurrence publicitaire digitale

**[CHOIX GD]** Le SEA via une enchère simplifiée par mot-clé et par segment : si toutes les équipes misent sur le même segment, le CPC monte. C'est de la théorie des jeux appliquée et une saturation endogène, sans règle arbitraire. Le SEO est un **stock d'autorité** qui se construit lentement (contenu, technique, liens) avec un délai : investissement long terme contre SEA immédiat.

---

## 5. Études de marché : principe de conception

**[RECO, élément différenciant majeur]** Chaque étude est une **vraie procédure statistique appliquée à un échantillon tiré de la population synthétique** :

- Taille d'échantillon choisie (et payée) → marge d'erreur réelle, qui émerge naturellement.
- Biais méthodologiques paramétrés (sur-représentation des panels en ligne, biais de désirabilité sur l'écologie, écart intention/achat).
- Analyse conjointe = régression sur des choix simulés ; carte perceptuelle = MDS sur des notes simulées ; élasticité = estimation sur des données historiques, avec endogénéité si l'étudiant ne randomise pas.
- Délai de disponibilité (une étude commandée au tour t peut n'être livrée qu'à t+1).

Conséquences : la qualité de l'information devient un avantage concurrentiel réel, le moteur ne « montre » jamais ses variables, et les bots peuvent utiliser **exactement les mêmes études** que les humains, ce qui garantit leur non-triche.

---

## 6. Risques principaux

| # | Risque | Type | Gravité | Atténuation |
|---|---|---|---|---|
| R1 | Dérive du périmètre : on construit large au lieu de profond | Projet | Critique | Jalons verticaux, registre des mécanismes, critère « quel arbitrage pédagogique ce mécanisme crée-t-il ? » |
| R2 | Stratégie dominante découverte par les étudiants | Équilibrage | Critique | Tournois de bots automatisés, rendements décroissants partout, réponse concurrentielle, limite de crédibilité |
| R3 | Résultats inexplicables (« boîte noire ») | Pédagogique | Élevée | Rapports de décomposition causale (cascade des variations de part de marché), console enseignant avec variables internes |
| R4 | Incohérences comptables | Économique | Élevée | Partie double, invariants testés à chaque pas |
| R5 | Boucles de rétroaction explosives | Mathématique | Élevée | Retards, plafonds, tests de gain de boucle, tests aux limites |
| R6 | Surcharge cognitive (trop de leviers) | Pédagogique | Élevée | Profils de complexité, déblocage progressif, tour 0 d'entraînement |
| R7 | Isolation des clients sur le Wi-Fi de l'école | Technique | Élevée | Routeur de voyage dédié (≈ 30–50 €) ou point d'accès du PC ; diagnostic intégré au lanceur |
| R8 | Crash du PC en plein cours | Technique | Moyenne | SQLite WAL, journal d'événements, reprise automatique, sauvegarde horodatée par tour |
| R9 | Calibration illusoire (fausse précision scientifique) | Scientifique | Moyenne | Classes de paramètres explicites, validation par « faits stylisés » plutôt que par prétention de réalisme |
| R10 | Durée de session incompatible avec un cours | Pédagogique | Moyenne | Concevoir pour 6–10 tours de 45–120 min, tours accélérés possibles |
| R11 | Évolution du moteur qui casse les parties existantes | Technique | Moyenne | Versionnement moteur + scénario, tests de non-régression sur parties enregistrées |
| R12 | Reproduction trop proche de Markstrat | Juridique | Moyenne | Registre de provenance, univers, noms, rapports et données originaux |

---

## 7. Angles morts et fonctionnalités manquantes

1. **Explicabilité des résultats** : une analyse de variance / cascade « pourquoi ma part a baissé de 4 points » (prix −1,2 ; notoriété concurrente +2,1 ; rupture −0,7…). C'est la fonction pédagogique la plus sous-estimée.
2. **Tour 0 d'entraînement**, simulé mais non compté.
3. **Reprise d'une équipe absente par un bot**, et l'inverse.
4. **Journal de décision instrumenté** : prévisions chiffrées obligatoires (ventes, part, résultat) → score de précision des prévisions, calibration des intervalles de confiance. Cela donne une base objective à l'évaluation de « la pertinence des hypothèses ».
5. **Outils internes de simulation pour les équipes** (*what-if*) : seulement sur la base de **leurs propres estimations**, jamais du vrai moteur, sinon l'asymétrie d'information disparaît.
6. **Débriefing** : rejouer une partie en remplaçant les décisions d'une équipe (contrefactuel), comparaison côte à côte, export de graphiques prêts à projeter.
7. **Inflation** : toutes les valeurs monétaires en nominal, avec rapports en réel disponibles ; sinon les prix « augmentent » sans raison apparente.
8. **RGPD** : hébergement local, données minimales (pseudonymes), politique de conservation.
9. **Accessibilité** : contrastes, navigation clavier, graphiques avec tableaux alternatifs.
10. **Internationalisation** dès le jour 1 (clés de traduction), même si seul le français est livré.
11. **Durabilité crédible** : modéliser l'écart entre durabilité réelle et revendiquée (risque de *greenwashing* révélé par un événement ou un régulateur), plutôt qu'un simple bonus « vert ».
12. **Pouvoir des distributeurs** : référencement, marges exigées, conflit de canal quand le DTC cannibalise le retail (déréférencement possible).
13. **Réaction des bots aux humains** et non à un script : sinon les étudiants « lisent » les bots en deux tours.

---

## 8. Architecture technique : évaluation

### 8.1 La stack proposée

| Composant | Avis | Commentaire |
|---|---|---|
| Python + NumPy/SciPy/pandas | **Validé** | Meilleur écosystème pour le moteur, la calibration (statsmodels pour les études, notebooks) et les tournois de bots. |
| FastAPI | **Validé** | Asynchrone, WebSocket natif, validation Pydantic côté serveur. |
| React + TypeScript | **Validé** | Écosystème BI riche ; build statique servi par FastAPI : un seul processus, un seul port. |
| Tailwind | Validé | Ajouter une bibliothèque de composants accessibles locale (par ex. Radix/shadcn, sous licence MIT). |
| ECharts | **Validé** | Licence Apache 2.0, gère cartes perceptuelles, cascades et heatmaps, fonctionne hors ligne. |
| SQLite | **Validé** | Mode WAL ; largement suffisant pour quelques dizaines d'utilisateurs. Toutes les écritures sérialisées par le serveur. |
| WebSocket | Validé **avec repli** | Notifications temps réel (état du tour, verrouillage), avec repli sur un *polling* si un réseau filtre les WebSockets. L'état fait toujours foi côté serveur. |
| pytest + Playwright | Validé | Ajouter Hypothesis (tests par propriétés) pour les invariants économiques, Locust pour la charge. |
| Démarrage | **PyInstaller (dossier) + lanceur** | Le lanceur affiche l'IP locale, un QR code, l'état du pare-feu Windows et un diagnostic réseau. |

**Alternative étudiée :** tout en TypeScript (Node). L'avantage serait un seul langage et un moteur exécutable aussi dans le navigateur. Je la rejette : calibration, statistique et tournois de bots sont nettement plus productifs en Python, et exécuter le moteur dans le navigateur va contre l'exigence de non-manipulation.

### 8.2 Modèle d'exécution recommandé

- **Le serveur est l'unique source de vérité.** Le navigateur n'envoie que des intentions de décision ; tout est validé côté serveur (budget, bornes, cohérence).
- **Journal d'événements** (*event log*) des décisions, horodaté et versionné, plus un **instantané complet de l'état** à la fin de chaque tour.
- **Clôture de tour atomique** : simulation sur une copie, écriture en une transaction, puis bascule. Un crash pendant le calcul laisse le tour précédent intact.
- **Isolation des équipes** : l'API filtre par équipe au niveau des requêtes (jamais côté client) ; tests automatisés de non-fuite.
- **Moteur en bibliothèque pure** (aucune dépendance à FastAPI ou à la base) : il est utilisable par l'API, les tests, les notebooks et les tournois.

### 8.3 Réseau local : la contrainte la plus sous-estimée

- **[FAIT]** De nombreux réseaux Wi-Fi d'établissement activent l'isolation des clients (*AP isolation*) : les appareils ne se voient pas entre eux.
- **[RECO]** Plan A : un **routeur de voyage dédié** apporté en cours (aucune dépendance au réseau de l'école ; le PC enseignant en filaire ou en Wi-Fi sur ce routeur). Plan B : le **point d'accès mobile de Windows** (limité à environ 8 appareils, à vérifier selon la carte). Plan C : le Wi-Fi de l'école si un test préalable le permet.
- Le lanceur doit vérifier et proposer d'ouvrir le **pare-feu Windows** sur le port choisi, et afficher l'adresse en clair et en QR code.
- Pas de HTTPS en local (certificats impossibles sans domaine) : on évite donc toute fonctionnalité navigateur exigeant un *secure context*. Authentification par code de session + code d'équipe + jeton signé en cookie.

---

## 9. Méthodologie recommandée (amendements à la vôtre)

Votre séquencement est sain. Deux amendements :

1. **Playtester très tôt, sans interface.** Ne pas attendre la Phase 3 pour voir des humains jouer. Dès le jalon J1, une partie « papier » : décisions saisies dans un tableur ou un notebook, moteur exécuté, rapports générés en Markdown ou Excel. Vous-même et deux ou trois collègues jouez contre des bots. On découvre ainsi les problèmes de design des mois plus tôt.
2. **Bots dès la Phase 1.** Ils sont indispensables à l'équilibrage (Phase 2) : les écrire tôt, en les restreignant aux mêmes informations que les humains.

**Calibration [RECO]** en trois niveaux :
- *Faits stylisés* (tests qualitatifs automatisés) : une baisse de prix augmente les ventes avec une élasticité dans les fourchettes publiées ; la publicité a des rendements décroissants ; la courbe de diffusion du marché émergent est en S ; une marque mal positionnée perd des parts même avec un gros budget, etc.
- *Ordres de grandeur* : marges, ratios pub/CA, durées de cycle de vie cohérents avec le secteur choisi.
- *Équilibrage* : tournois de milliers de parties entre archétypes de bots ; aucune stratégie pure ne doit gagner plus de X % des parties ; analyse de sensibilité globale (indices de Sobol) pour repérer les paramètres qui dominent les résultats.

**Documentation source de vérité** (arborescence proposée) :

```
docs/
  00-analyse-critique.md        ← ce document
  01-vision-et-objectifs-pedagogiques.md
  02-game-design-document.md
  03-specification-mathematique/  (un fichier par mécanisme : équations, paramètres, sources, tests)
  04-registre-parametres.yaml
  05-modele-de-donnees.md
  06-architecture.md
  07-protocole-calibration-equilibrage.md
  08-etudes-de-marche.md
  09-console-enseignant.md
  adr/                          (décisions d'architecture et de design numérotées)
```

Chaque mécanisme du moteur fait l'objet d'une fiche : intention pédagogique, équations, paramètres avec classe et provenance, interactions, risques d'exploitation, tests attendus. C'est ce format qui permettra à des agents de développement de travailler sans dériver.

---

## 10. Décisions structurantes à prendre ensemble

| # | Décision | Options | Ma recommandation |
|---|---|---|---|
| D1 | **Univers produit** | (a) abstrait façon Markstrat ; (b) catégorie réelle existante ; (c) catégorie fictive mais plausible | **(c)** : un produit physique connecté + un service d'abonnement (par ex. un appareil domestique et son application premium). Cela permet R&D physique, distribution retail, DTC, abonnement, churn, CLV et growth loops dans un même univers, sans les biais des connaissances préalables. |
| D2 | Marché émergent | Oui / non ; date d'apparition | Oui, révélé vers le tour 3–4, avec des signaux faibles disponibles en études dès le tour 1. |
| D3 | Statut de l'entreprise | BU avec budget alloué / entreprise autonome | BU avec budget lié à la performance + financement possible (§3.5). |
| D4 | Pas de temps | Décision annuelle / semestrielle ; pas interne mensuel | Période de décision configurable, pas interne mensuel. |
| D5 | Modèle de choix | MNL / nested / mixed logit / ABM pur | Mixed logit par population synthétique pondérée à tirages fixes, avec étape de considération. |
| D6 | Profondeur financière | Contribution marketing / trois états | Trois états en partie double, avec un profil « simplifié » pour le Bachelor. |
| D7 | Nombre d'entreprises | 4 / 5 / 6 / variable | 5 par défaut, de 3 à 8 configurables, complétées par des bots. |
| D8 | Objectif de classement | Indice composite / valeur d'entreprise / multi-critères | Valeur actionnariale (DCF + multiples), éclairée par un *balanced scorecard* affiché. Distinct de la note. |
| D9 | Rôles en équipe | Cloisonnés / proposition-validation | Proposition-validation, visibilité totale dans l'équipe. |
| D10 | Périmètre du jalon J1 | — | 1 marché, 5 segments, R&D, prix, pub (avec positionnement), force de vente/distribution 2 canaux, production, finance complète, 6 études, 3 bots. Digital et marché émergent en J3. |
| D11 | Stack | — | Python/FastAPI/SQLite + React/TS/ECharts, un seul exécutable (§8). |
| D12 | Usage des LLM | Aucun / optionnel | Aucun dans le moteur ; éventuellement plus tard, local et optionnel, pour la rédaction de rapports ou des bots « bavards ». |

---

## 11. Prochaines étapes proposées

1. Vous tranchez (ou contestez) D1 à D12.
2. Recherche documentaire vérifiée sur Markstrat et les simulateurs concurrents (sources publiques uniquement), pour lever les **[À VÉRIFIER]**.
3. Rédaction de `01-vision-et-objectifs-pedagogiques.md` : objectifs d'apprentissage mesurables par niveau. Chaque mécanisme futur devra s'y rattacher.
4. Cartographie des interdépendances des variables (graphe causal), puis rédaction des fiches mécanismes de la spécification mathématique, en commençant par le modèle de choix.

---

## Références

- Albers, S., Mantrala, M. K., & Sridhar, S. (2010). Personal selling elasticities: a meta-analysis. *Journal of Marketing Research*, 47(5).
- Bass, F. M. (1969). A new product growth for model consumer durables. *Management Science*, 15(5).
- Bass, F. M., Krishnan, T. V., & Jain, D. C. (1994). Why the Bass model fits without decision variables. *Marketing Science*, 13(3).
- Bijmolt, T. H. A., van Heerde, H. J., & Pieters, R. G. M. (2005). New empirical generalizations on the determinants of price elasticity. *Journal of Marketing Research*, 42(2).
- Broadbent, S. (1979). One way TV advertisements work. *Journal of the Market Research Society*, 21(3).
- Dutton, J. M., & Thomas, A. (1984). Treating progress functions as a managerial opportunity. *Academy of Management Review*, 9(2).
- Edelman, B., Ostrovsky, M., & Schwarz, M. (2007). Internet advertising and the generalized second-price auction. *American Economic Review*, 97(1).
- Fader, P. S., & Hardie, B. G. S. (2007). How to project customer retention. *Journal of Interactive Marketing*, 21(1).
- Guadagni, P. M., & Little, J. D. C. (1983). A logit model of brand choice calibrated on scanner data. *Marketing Science*, 2(3).
- Gupta, S., Lehmann, D. R., & Stuart, J. A. (2004). Valuing customers. *Journal of Marketing Research*, 41(1).
- Hanssens, D. M., Parsons, L. J., & Schultz, R. L. (2001). *Market Response Models* (2nd ed.). Kluwer.
- Hardie, B. G. S., Johnson, E. J., & Fader, P. S. (1993). Modeling loss aversion and reference dependence effects on brand choice. *Marketing Science*, 12(4).
- Hauser, J. R., & Wernerfelt, B. (1990). An evaluation cost model of consideration sets. *Journal of Consumer Research*, 16(4).
- Jin, Y., Wang, Y., Sun, Y., Chan, D., & Koehler, J. (2017). Bayesian methods for media mix modeling with carryover and shape effects. Google Inc.
- Kahneman, D., & Tversky, A. (1979). Prospect theory. *Econometrica*, 47(2).
- Kalyanaram, G., & Winer, R. S. (1995). Empirical generalizations from reference price research. *Marketing Science*, 14(3).
- Keller, K. L. (1993). Conceptualizing, measuring, and managing customer-based brand equity. *Journal of Marketing*, 57(1).
- Larréché, J.-C., & Gatignon, H. (1977). *Markstrat: A Marketing Strategy Game*. Scientific Press.
- Lilien, G. L., Kotler, P., & Moorthy, K. S. (1992). *Marketing Models*. Prentice Hall.
- McFadden, D. (1974). Conditional logit analysis of qualitative choice behavior. In Zarembka (ed.), *Frontiers in Econometrics*.
- Nerlove, M., & Arrow, K. J. (1962). Optimal advertising policy under dynamic conditions. *Economica*, 29(114).
- Roberts, J. H., & Lattin, J. M. (1991). Development and testing of a model of consideration set composition. *Journal of Marketing Research*, 28(4).
- Sethuraman, R., Tellis, G. J., & Briesch, R. A. (2011). How well does advertising work? *Journal of Marketing Research*, 48(3).
- Sultan, F., Farley, J. U., & Lehmann, D. R. (1990). A meta-analysis of applications of diffusion models. *Journal of Marketing Research*, 27(1).
- Train, K. (2009). *Discrete Choice Methods with Simulation* (2nd ed.). Cambridge University Press.

> Les références ci-dessus sont citées de mémoire ; les détails bibliographiques (volume, pages) seront vérifiés lors de la passe documentaire de l'étape 2.
