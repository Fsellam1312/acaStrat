# 01 — Journal de l'interrogatoire de conception (« grilling »)

> Objectif : ne laisser aucune zone d'ombre, aucune incohérence et aucun choix médiocre avant d'écrire le plan.
> Méthode : remonter l'arbre des décisions des racines vers les feuilles. Une question = une décision, accompagnée d'une recommandation argumentée. Chaque réponse est consignée ici et devient source de vérité.
> Règle directrice fixée par le porteur du projet : **se rapprocher au maximum de Markstrat**, produit éprouvé, sans copier son expression (voir `recherche/markstrat-synthese-manuel.md` §11).

## A. Décisions déjà actées

| Réf. | Décision | Date |
|---|---|---|
| D1 | Univers : marché établi = **assistants conversationnels (chatbots)** ; marché émergent = **assistants de code**. Transposition du couple marché établi / marché émergent de Markstrat. | 2026-12-14 |
| D2–D12 | Validées en bloc (voir `00-analyse-critique.md` §10), **sous réserve des conflits listés en B**, que la règle « au plus près de Markstrat » rouvre. | 2026-12-14 |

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

Statut : `ouvert` / `tranché`. Les recommandations sont les miennes ; la décision vous appartient.

### Niveau 1 — Fondations (dont tout le reste dépend)

| Q | Question | Recommandation | Statut |
|---|---|---|---|
| Q1 | Modèle économique de l'entreprise : centre de profit façon Markstrat ou entreprise autonome ? | **Centre de profit façon Markstrat** (budget = % de la contribution précédente, plancher et plafond, prêts accordés par l'enseignant, compte de résultat jusqu'à la contribution nette, indice boursier composite). On abandonne le bilan et le DCF en V1 et on les garde comme module « Executive » ultérieur. | ouvert |
| Q2 | Modèle d'achat : achat annuel (Markstrat) ou base d'abonnés avec churn ? | **Licence annuelle re-décidée chaque période** : chaque client choisit chaque année parmi les offres, avec un **terme d'inertie ou de coût de changement** pour les clients existants. Cela garde la mécanique Markstrat tout en restant crédible pour un abonnement annuel. | ouvert |
| Q3 | Marchés indépendants (Markstrat) ou substitution partielle ? | **Indépendants en V1**, avec une justification dans l'univers : besoins et acheteurs différents (grand public et métiers d'un côté, équipes de développement de l'autre). On garde une substitution paramétrable désactivée par défaut. | ouvert |
| Q4 | Noms des deux catégories | Voir les propositions dans la conversation. | ouvert |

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

*(rempli au fil de l'interrogatoire)*
