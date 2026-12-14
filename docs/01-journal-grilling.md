# 01 — Journal de l'interrogatoire de conception (« grilling »)

> Objectif : ne laisser aucune zone d'ombre, aucune incohérence et aucun choix médiocre avant d'écrire le plan.
> Méthode : remonter l'arbre des décisions des racines vers les feuilles. Une question = une décision, accompagnée d'une recommandation argumentée. Chaque réponse est consignée ici et devient source de vérité.
> Règle directrice fixée par le porteur du projet : **se rapprocher au maximum de Markstrat**, produit éprouvé, sans copier son expression (voir `recherche/markstrat-synthese-manuel.md` §11).

## A. Décisions déjà actées

| Réf. | Décision | Date |
|---|---|---|
| D1 | Univers : marché établi = **assistants conversationnels (chatbots)** ; marché émergent = **assistants de code**. Transposition du couple marché établi / marché émergent de Markstrat. | 2026-12-14 |
| D2–D12 | Validées en bloc (voir `00-analyse-critique.md` §10), **sous réserve des conflits listés en B**, que la règle « au plus près de Markstrat » rouvre. | 2026-12-14 |
| D13 | **Prix d'ordre de grandeur réaliste** en euros (option A de `10-protocole-calibration.md` §3.1). Le manuel précise que les prix sont plausibles, mais que seules les études du jeu renseignent sur ce marché fictif. Tranche la réserve de Q24. | 2026-12-14 |
| D14 | **Détail de la décomposition causale par levier** : console pendant la partie, révélé à toutes les équipes en fin de partie, ouvert pendant la partie en profil Bachelor (M11 §4.2). | 2026-12-14 |
| D15 | **Bots** : le nombre d'entreprises virtuelles est public ; leur identité ne l'est pas, sauf décision de l'enseignant ; toujours révélée au débriefing (M12 §7). | 2026-12-14 |
| D16 | **Aucune IA dans le produit.** acaStrat est un logiciel entièrement déterministe, sans modèle de langage ni service d'IA, à l'exécution comme dans le code livré. Les conventions de développement sont dans un fichier neutre, `CONTRIBUTING.md`, et non dans un fichier propre à un outil. | 2026-12-14 |
| D17 | **Écart de prix linéaire à coude (M01 §4.3, correction de la fiche).** La forme quadratique des deux côtés du prix idéal pénalisait tout prix bas, pour tous les segments : une marque bon marché vendait plus en augmentant son prix. Forme retenue (Hardie, Johnson & Fader 1993) : perte β↑·max(0, x) au-dessus du prix idéal, gain β↓·max(0, −x) en dessous, β↓ ≈ β↑/2 (aversion à la perte). Nouveau paramètre σ^Q_s (« prix signal de qualité ») : β↓_s = (1 − σ^Q_s)·β↑/ratio ; un σ^Q > 1 rend un prix trop bas pénalisant (Indépendants, Grands comptes). | 2026-12-14 |
| D18 | **État initial du marché (incrément E2).** En période 0, V0 est calibré par segment pour atteindre la pénétration de référence, et la fidélité H est la distribution stationnaire de l'offre initiale (sans contrainte de capacité). Le potentiel P représente les **acheteurs plausibles** (marché adressable, pénétration ≈ 50 %), et non la population totale : sinon presque tout client perdu part vers le non-achat, et l'élasticité de la catégorie égale celle des marques. Le poids du facteur de similarité est fixé par segment avec μ_s·θ_s ≈ 0,5 (deux clones ≈ 1,3 fois une marque seule). | 2026-12-14 |
| D19 | **Lecture des fiches M02 et M03 (incrément E3).** M02 : la notoriété ā du frein de familiarité et les importances ω̄ de l'écart de promesse sont des moyennes pondérées par la population des segments du marché ; l'apprentissage accéléré u ne s'applique qu'aux attributs visés par la campagne (directement ou par les saturations d'un axe) ; pour un objectif sur un axe, la norme ‖L‖² ne compte que les attributs (le prix n'est pas déplaçable) ; la cohérence compare une cible d'axe à la position de l'idéal du segment sur cet axe, ramenée à l'échelle 1–7 (× 6/20) ; le prix de référence de la carte est la moyenne géométrique des prix idéaux, pondérée par la population. M03 : cpe est un coût **par millier** d'expositions (e = M·κ·τ'·H·ε^R·1 000/cpe) ; D^ref est fixé par marché ; la dépense digitale de l'industrie comprend le budget de performance directe ; le plancher U est la part du segment cliente de la marque en t−1 (moyenne de H × éveil) ; les initiatives Éducation et Grand événement sont des **budgets média équivalents** (contenus ciblés Étudiants ; événements répartis au prorata de la population), sans effet de recherche publicitaire ; en période 0, l'adstock est stationnaire (S = g/(1 − λ)) et la notoriété reste celle du scénario. Reportés : petite inertie de l'éducation et programme partenaires (E4), offre d'essai (E6), communauté développeurs (E10) ; tests de rentabilité « branding / performance » et des initiatives quand les coûts de service seront en place (E5). | 2026-12-14 |
| D20 | **« Notoriété en S » (critère d'acceptation E3 du plan).** La fiche M03 spécifie une réponse **concave** à la pression publicitaire (acquisition 1 − exp(−ρĜ), sans seuil), conforme à Vidale-Wolfe, Nerlove-Arrow et aux méta-analyses, qui trouvent peu de preuves d'une réponse en S. Le critère est donc vérifié comme « montée saturante puis oubli » : une marque inconnue qui communique gagne de la notoriété avec des gains décroissants, puis la perd géométriquement à l'arrêt, jusqu'au plancher de ses clients. Une vraie forme en S (seuil d'efficacité) demanderait de modifier la fiche M03. | 2026-12-14 |
| D21 | **Disponibilité de la marque achetée l'an passé (M01 §4.5, correction de la fiche).** Avec la forme d'attraction, un client fidèle rachetait sa marque presque sans égard à sa couverture : l'élasticité des ventes à la couverture plafonnait vers 0,2 et la force de vente n'avait presque pas d'effet. Pour la marque de l'an passé, la disponibilité est désormais traitée exactement (présente avec la probabilité cov, sinon choix parmi les autres options) ; les autres marques restent sous la forme d'attraction. Avec cov = 1, rien ne change. Conséquence technique : N_s passe à 1 024 (puissance de 2, séquence de Sobol équilibrée). | 2026-12-14 |
| D22 | **Lecture de la fiche M04 et calibration de la couverture (incrément E4).** Mouvements de l'effectif sur le total de l'entreprise (réallocation gratuite) ; N^ref = nombre d'entités du canal ; visibilité en magasins pilotée par les expositions par habitant ; couverture stationnaire en période 0. Pour que les ventes répondent à l'effectif commercial dans la fourchette publiée (0,2 à 0,4), le scénario de test retient une attrition de 0,35 en Grands comptes et Intégrateurs (registre : 0,15 et 0,2). L'élasticité atteint ≈ 0,2 après 4 périodes d'effectif accru ; elle reste de 0,02 à 0,08 la première année (stock de couverture, recrues à mi-productivité), sous la valeur de court terme d'Albers et al. (0,31). | 2026-12-14 |
| D23 | **Lecture de la fiche M07 (incrément E5), à valider.** (1) Le prix d'achat du parc se déduit de c^res_0, opex_0 et du ratio parc/cloud de 0,65 : le seuil de rentabilité d'un lot vaut 70 % d'utilisation hors génération, plus de 100 % pour un lot acheté juste avant une génération. (2) L'engagement cloud non utilisé est une ligne de coût de service distincte et **n'entre pas dans le coût de revient estimé** qui fonde l'anti-dumping : sinon une marque qui vend peu aurait un prix minimal absurde (> 1 000 € par siège). (3) Anti-dumping : un prix soumis sous le coût est refusé ; un prix reconduit par défaut est relevé au minimal. (4) L'achat de parc est un actif financé par le groupe : il ne réduit pas la contribution de la période d'achat ; l'amortissement et la charge de capital la réduisent ensuite. (5) L'exploitation variable est répartie entre lots au prorata de leur capacité. | 2026-12-14 |

## B. Incohérences et faiblesses détectées dans la v0.1 (auto-critique)

La lecture du manuel public de Markstrat (édition 2023) et le nouveau choix d'univers font apparaître les problèmes suivants dans `00-analyse-critique.md` :

| # | Problème | Gravité |
|---|---|---|
| B1 | **D3, D6 et D8 sont incompatibles entre eux.** Une business unit financée par un budget alloué (D3) n'a pas de trésorerie, de dette ni de capitaux propres propres : un bilan complet (D6) et une valorisation DCF (D8) n'y ont pas de sens. Markstrat est cohérent : centre de profit, compte de résultat jusqu'à la contribution nette, indice boursier composite. | Critique |
| B2 | J'avais introduit **capacités industrielles, coûts fixes et économies d'échelle**. Markstrat les exclut délibérément : production externe flexible à ±20 %, seulement une courbe d'expérience. Ce n'était pas « plus profond », mais un autre jeu. | Élevée |
| B3 | Le **pas mensuel interne** (D4) ne correspond à rien dans Markstrat (pas annuel). Il ne se justifie que si l'on modélise churn, saisonnalité ou adstock digital fin. | Moyenne |
| B4 | Le **modèle de choix** était présenté comme un logit mixte « générique ». Or le comportement observable de Markstrat repose sur la **distance au point idéal dans l'espace perçu, prix inclus** (axe « Économie »), avec des filtres de notoriété, de disponibilité et de stock. Notre modèle doit reproduire ces propriétés en premier. | Élevée |
| B5 | La **profondeur digitale** proposée (enchères SEA, SEO en stock, attribution biaisée) dépasse de loin Markstrat Digital (menu de 3 initiatives par an). C'est une extension, pas une transposition : il faut décider de sa place. | Moyenne |
| B6 | **Le passage aux LLM casse trois hypothèses de Markstrat** : (a) il n'y a pas de stock physique ; (b) les attributs d'un LLM sont surtout monotones (« plus de capacité, c'est mieux »), alors que Markstrat repose sur des **points idéaux intérieurs** ; (c) le modèle économique est l'abonnement, souvent freemium, et non l'achat d'un bien durable. | Critique |
| B7 | Les deux marchés de Markstrat sont **indépendants**, sans substitution. Un chatbot généraliste code pourtant déjà : l'indépendance devient discutable. | Élevée |
| B8 | Le marché des LLM est **majoritairement B2B**, alors que Markstrat B2C segmente des consommateurs. Le mélange doit être tranché. | Élevée |
| B9 | **Biais des connaissances préalables** : les étudiants connaissent les produits réels, leurs prix (≈ 20 €/mois) et leurs acteurs. Markstrat évitait ce biais par l'abstraction. | Moyenne |
| B10 | **Vitesse du progrès** : le coût d'inférence des LLM baisse bien plus vite que −15 % par doublement, et les attentes montent très vite. Les dérives des points idéaux et la courbe d'expérience doivent être recalibrées, ou assumées comme stylisées. | Moyenne |
| B11 | Oublis par rapport à Markstrat : **retours automatiques d'un « coach »**, **outil de plan marketing** prévu/réalisé, **requêtes R&D immédiates mais biaisées** face aux études de faisabilité exactes mais lentes, **règle anti-dumping**, **écrêtage des variations de prix supérieures à 30 %**, **plafond de 5 marques par marché**, **perte sur liquidation de stock**, **coût d'embauche et de licenciement** de la force commerciale. | Moyenne |
| B12 | Absence d'**option de non-achat** explicite dans le modèle de choix. Sans elle, la taille du marché ne réagit ni au prix ni à la qualité de l'offre, contrairement à ce que décrit Markstrat. | Élevée (technique, je la tranche : option de non-achat incluse) |

## C. Arbre des questions

**Toutes les questions Q1 à Q23 sont tranchées au 2026-12-14** : voir la section D, qui fait foi. Les tableaux ci-dessous ne conservent que l'historique des recommandations initiales.

### Niveau 1 — Fondations (dont tout le reste dépend)

| Q | Question | Recommandation | Statut |
|---|---|---|---|
| Q1 | Modèle économique de l'entreprise : centre de profit façon Markstrat ou entreprise autonome ? | **Centre de profit façon Markstrat** (budget = % de la contribution précédente, plancher et plafond, prêts accordés par l'enseignant, compte de résultat jusqu'à la contribution nette, indice boursier composite). On abandonne le bilan et le DCF en V1 et on les garde comme module « Executive » ultérieur. | tranché |
| Q2 | Modèle d'achat : achat annuel (Markstrat) ou base d'abonnés avec churn ? | **Licence annuelle re-décidée chaque période** : chaque client choisit chaque année parmi les offres, avec un **terme d'inertie ou de coût de changement** pour les clients existants. Cela garde la mécanique Markstrat tout en restant crédible pour un abonnement annuel. | tranché |
| Q3 | Marchés indépendants (Markstrat) ou substitution partielle ? | **Indépendants en V1**, avec une justification dans l'univers : besoins et acheteurs différents (grand public et métiers d'un côté, équipes de développement de l'autre). On garde une substitution paramétrable désactivée par défaut. | tranché |
| Q4 | Noms des deux catégories | Voir les propositions dans la conversation. | tranché |

### Niveau 2 — Transposition des mécanismes (dépend de Q1–Q3)

| Q | Question | Recommandation |
|---|---|---|
| Q5 | Clients B2C, B2B ou mixtes ? | Segments **mixtes** sur le marché des chatbots (particuliers, étudiants, professionnels indépendants, PME, grands comptes) ; segments par **ordre d'adoption** sur le marché du code, comme Markstrat. |
| Q6 | Les 5 « caractéristiques physiques » d'un LLM, avec un point idéal intérieur | Choisir au moins 3 attributs à optimum intérieur (par exemple niveau d'autonomie, prudence ou filtrage, verbosité, personnalité) et 2 attributs monotones dont le coût équilibre l'attrait (capacité de raisonnement, latence). |
| Q7 | Que devient la production / le stock ? | **Réservation de capacité de calcul** en « sièges-année servis » : plan à ±20 %, coût de capacité réservée inutilisée (non stockable : capacité périssable), dégradation du service ou clients perdus en cas de sous-capacité, courbe d'expérience sur le coût d'inférence. |
| Q8 | Canaux de distribution | 4 canaux, comme Markstrat : vente directe web/app (équivalent eStore), magasins d'applications (commission), **vente directe grands comptes** (force commerciale), intégrateurs et places de marché cloud (marge partenaire). |
| Q9 | Freemium ? | **Exclu de la V1** : la règle anti-dumping de Markstrat interdit le prix nul. Les alternatives gratuites (open source) sont modélisées comme **option extérieure** concurrente. |
| Q10 | Vitesse de dérive des idéaux et courbe d'expérience | Stylisée et **plus rapide que Markstrat** (pédagogie de l'obsolescence), mais bornée et documentée comme choix de game design. |
| Q11 | Effets de réseau / volant de données | **Exclus de la V1** (risque de boucle explosive). Éventuellement un module borné plus tard. |
| Q12 | Événements réglementaires | Transposition de la taxe carbone : **réglementation IA** annoncée 1 à 2 ans à l'avance (exigences de transparence et de sécurité → seuil sur un attribut), incidents publics, souveraineté des données. |

### Niveau 3 — Mécanique fine et périmètre

| Q | Question | Recommandation |
|---|---|---|
| Q13 | Pas de temps | **Annuel, comme Markstrat**, sans pas interne en V1. On revient au mensuel seulement si le module digital avancé l'exige. |
| Q14 | Place du digital avancé (enchères, SEO, attribution) | **Module d'extension V2.** En V1 : répartition média traditionnel / digital par segment + menu d'initiatives, au niveau de Markstrat Digital. |
| Q15 | Modèle de choix | Distance pondérée au point idéal dans l'espace perçu (prix inclus) → utilité ; logit avec option de non-achat ; hétérogénéité intra-segment ; filtres notoriété × disponibilité × stock. |
| Q16 | Prix : point idéal ou désutilité monotone ? | Point idéal sur l'axe prix, comme Markstrat (un prix trop bas inquiète les segments qui y lisent un signal de qualité), combiné à un plafond de disposition à payer. |
| Q17 | Objectif et classement | Indice boursier composite propre, à formule publiée à l'enseignant, distinct de la note. |
| Q18 | Rôles dans l'équipe | Pas de rôles imposés en V1 (Markstrat n'en a pas). Verrouillage par formulaire et journal des modifications, ce que Markstrat ne fait pas. |
| Q19 | Nombre d'entreprises et départ | 5 par défaut (de 4 à 6, comme Markstrat), positions initiales différenciées, mode « départ identique » disponible. |
| Q20 | Convention de nommage des marques | Libre, avec un préfixe d'entreprise affiché automatiquement, pour ne pas reprendre la convention de Markstrat. |

## D. Réponses consignées

| Q | Réponse | Conséquences |
|---|---|---|
| Q1 | **Centre de profit façon Markstrat.** | D3 confirmé. D6 révisé : compte de résultat jusqu'à la contribution nette (le grand livre en partie double reste en interne pour la cohérence). D8 révisé : indice boursier composite propre. Bilan et DCF passent dans un futur module Executive. |
| Q2 | **Licence annuelle re-décidée chaque période**, avec coût de changement. | Unité de vente = siège-année. Pas de stock d'abonnés en V1. |
| Q3 | **Marchés indépendants.** | Substitution paramétrable, désactivée par défaut. |
| Q4 | **Dialoq** (assistants conversationnels, marché établi) et **Codeq** (assistants de code, marché émergent). | Vérification de marques à faire avant toute diffusion publique. |
| Q5 | **Segments Dialoq mixtes B2C/B2B** : Grand public, Étudiants, Indépendants et créateurs, PME, Grands comptes. | Unité = siège-année ; les entreprises achètent des sièges. Codeq : segments par ordre d'adoption (à nommer sans reprendre ceux de Markstrat). |
| Q6a | **Dialoq** : Profondeur de raisonnement (1–10, idéal intérieur), Ton (1–10, nominal), Prudence / modération (1–10, idéal intérieur), Mémoire de contexte (8–1 000 k tokens, monotone et coûteuse), **Sécurité des données** (1–10, monotone, coûteuse, seuil réglementaire possible). Coût de base ≥ 40. | Ajout de la sécurité à votre demande ; elle remplace Intégrations, qui reste un attribut de Codeq. |
| Q6b | **Codeq** : Autonomie (1–10, idéal intérieur), Précision (20–90 %, monotone et coûteuse), Intégrations (3–40), Vitesse (1–10, idéal intérieur), Conformité / sécurité (1–10, coût croissant, seuil réglementaire possible). Coût de base ≥ 60. | La conformité joue le rôle de l'empreinte carbone de Markstrat. |
| Q7 | **Hybride cloud + parc GPU propre.** Cloud : réservation à ±20 %, disponible dans l'année, plus cher, capacité inutilisée payée mais non stockable. Parc propre : acheté, livré en t+1, amorti sur 3 ans, avec une charge de capital au taux du groupe ; il devient obsolète quand une nouvelle génération de GPU fait baisser le coût du cloud. | Écart volontaire par rapport à Markstrat, introduit à votre demande. Le capex est financé par le groupe, hors budget marketing ; amortissement et charge de capital réduisent la contribution, donc le budget suivant. Ajoute les arbitrages make or buy, surcapacité et obsolescence technologique. Nouvelle question Q21 (mutualisation). |
| Q8 | **4 canaux** : Direct web/app (≈ 10 % de frais), Magasins d'applications (≈ 30 % de commission), Vente grands comptes (ETP dédiés), Intégrateurs et places de marché cloud (≈ 20 % de marge, couverture par la force commerciale). | Valeurs à calibrer. |
| Q21 | **Parc GPU commun aux deux marchés, plan de capacité par marque.** Chaque marque est servie d'abord par le parc propre, puis par le cloud. | Synergie entre marchés : le parc acheté pour Dialoq abaisse le coût d'entrée sur Codeq. Règle d'allocation du parc entre marques à spécifier (au prorata des plans, ou ordre de priorité décidé par l'équipe). |
| Q10 | **Rythme rapide mais borné.** Les idéaux dérivent et les coûts baissent plus vite que dans Markstrat, sans dépasser des bornes, de façon régulière et prévisible par les études. | Choix de game design documenté ; un produit non mis à jour devient obsolète en 2 à 3 ans. |
| Q11 | **Effets de réseau exclus en V1.** Seul le bouche-à-oreille, retardé d'un an et plafonné, joue sur Codeq (les premiers adoptants influencent les suivants). | Module borné possible en V2. |
| Q13/Q14 | **Pas annuel ; digital au niveau de Markstrat Digital** : répartition par catégorie de média et par segment, plus un menu d'initiatives. | Le digital structurel (enchères, SEO, attribution, MMM) devient un module V2, dont les points d'extension sont prévus dès la V1. D4 révisé : pas de pas mensuel en V1. |
| Q16 | **Prix à point idéal asymétrique + plafond de disposition à payer.** | Les élasticités émergentes sont validées contre la littérature (Bijmolt et al. 2005). |
| Q17 | **Indice composite propre, formule publiée**, pondérations paramétrables par l'enseignant (contribution nette cumulée, croissance, part de marché, rentabilité du capital GPU). | Distinct de la note académique. |
| Q18 | **Pas de rôles imposés** ; verrou par formulaire, historique des modifications, soumission finale explicite. | Rôles possibles en V2. D9 révisé. |
| Q19 | **Scénario de référence : 5 entreprises** (4 à 6 configurables, bots pour les places libres), **2 marques Dialoq chacune**, positions différenciées, mode « départ identique » disponible, **8 tours**. Codeq ouvert en R&D dès le départ, sans marque. | D7 révisé : de 4 à 6 entreprises au lieu de 3 à 8. |
| Q12 | **Événements annoncés à l'avance dans le scénario** (réglementation IA avec seuil de sécurité ou de conformité, nouvelle génération de GPU, montée des alternatives gratuites), **plus déclenchement depuis la console enseignant**, avec un préavis d'au moins un tour pour les chocs structurels. | Aucun choc imprévisible par défaut. |
| Q20 | **Noms de marque libres** (unicité contrôlée), badge entreprise et pastille de marché affichés automatiquement. Projets R&D = « versions de modèle » nommées librement, avec un identifiant système. | Aucune reprise de la convention de Markstrat. |
| Q22 | **Segments Codeq** : Pionniers (*hackers* ; autonomie maximale, prix secondaire), Startups tech (vitesse, rapport qualité-prix), Équipes d'entreprise (conformité, intégrations, contrôle), avec une dynamique de diffusion des premiers vers les suivants. | Noms définitifs à valider dans le GDD. |
| Q23 | **Les 14 types d'études transposés en V1**, plus l'étude de faisabilité R&D (exacte mais lente), l'estimation R&D immédiate (biaisée) et des retours automatiques d'un « coach » masquables par l'enseignant. | Chaque étude est une procédure statistique sur un échantillon de la population simulée. |
| Q24 | **Monnaie : l'euro.** Pays fictif d'environ 65 millions d'habitants. | Risque d'ancrage sur les prix réels des services d'IA (≈ 20 €/mois) : il faut soit des prix de scénario cohérents avec le réel, soit l'annoncer explicitement dans le manuel. **Tranché : prix d'ordre de grandeur réaliste (D13).** |
| Q9 | **Freemium exclu en V1.** Les alternatives gratuites sont modélisées comme une **option extérieure** dont l'attrait évolue. | Le modèle de choix doit intégrer cette option extérieure (déjà prévue par B12). |

## E. Décisions techniques tranchées par l'architecte (cohérence interne)

| Réf. | Décision | Raison |
|---|---|---|
| T1 | **Option de non-achat** dans le modèle de choix, qui inclut l'attrait des alternatives gratuites (Q9). | Sans elle, la taille du marché ne réagit ni au prix ni à la qualité (B12). |
| T2 | Le **coût de base** d'une version de modèle devient une **intensité de calcul par siège-année** (heures GPU). Le coût unitaire est cette intensité × le coût du calcul, qui provient du parc propre puis du cloud. | Relie proprement la R&D (Q6), la capacité (Q7, Q21) et la marge. Plus de raisonnement ou de mémoire demande plus de calcul : c'est l'arbitrage coût/attrait. |
| T3 | Le **projet de réduction de coût** de Markstrat devient une **optimisation ou distillation** : mêmes attributs, intensité de calcul plus faible, budget R&D d'autant plus élevé que l'écart à l'intensité minimale est faible. | Transposition directe. |
| T4 | La **courbe d'expérience** s'applique à l'intensité de calcul selon les sièges cumulés servis par la marque. Le **progrès exogène** (nouvelle génération de GPU) s'applique au coût du calcul. | Sépare l'apprentissage propre à l'entreprise du progrès de l'industrie (Q10). |
| T5 | Modèle de choix : utilité = −distance pondérée au point idéal dans l'espace perçu (prix compris, Q16) + inertie pour les clients de l'an passé (Q2) ; logit avec hétérogénéité intra-segment (population synthétique pondérée) ; filtres notoriété × couverture de distribution × capacité. | Reproduit les propriétés observables de Markstrat (B4). |
| T6 | Aucune rétroaction intra-période. Les boucles (budget = % de la contribution, bouche-à-oreille, notoriété) passent par t+1 et sont bornées. | Stabilité. |

## F. Points de spécification restant à concevoir (pas des décisions de principe)

1. Règle d'allocation du parc GPU entre marques : au prorata des plans, ou priorité fixée par l'équipe.
2. Formule exacte et pondérations par défaut de l'indice composite (Q17).
3. Fonctions perception = f(caractéristiques) et nombre d'axes de la carte MDS par marché (Markstrat : 3 axes pour son marché établi).
4. Règles de repositionnement publicitaire : au plus 2 dimensions, effet borné et décroissant avec la notoriété, part de voix.
5. Mécanique de couverture de distribution en fonction de la force commerciale et de la publicité, par canal.
6. Catalogue des initiatives marketing et digitales (Q14) et leurs effets sur le funnel.
7. Valeurs du scénario de référence : tailles et croissance des segments, points idéaux, dérives, coûts, budgets.
8. Spécification des bots concurrents : archétypes, et restriction aux mêmes informations que les équipes humaines.

