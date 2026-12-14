# 04 — Game Design Document

> Statut : **v0.1, socle** (2026-12-14). Cette version fige ce dont dépendent les premières fiches mathématiques : univers, segments, attributs, canaux, médias, décisions, rapports et déroulé d'une partie. Les valeurs chiffrées du scénario de référence sont à produire en calibration (Phase 2) ; seuls les ordres de grandeur sont donnés ici.
> Source de vérité des décisions : `01-journal-grilling.md`.

## 1. Pitch

Les étudiants prennent la direction marketing d'une **division d'assistants d'IA** au sein d'un grand groupe technologique. Leur marché historique est celui des **Dialoq** (assistants conversationnels), mature et disputé. Un marché émergent, celui des **Codeq** (assistants de code), s'ouvre : il faut décider si, quand et comment y aller. Leur performance se mesure par un indice composite publié ; leur note, par la qualité de leur raisonnement.

## 2. Monde

- **Pays fictif** d'environ 65 millions d'habitants. Monnaie : l'**euro (€)** (décision Q24). Les niveaux de prix du scénario sont fictifs et cohérents entre eux ; ils ne cherchent pas à reproduire les tarifs réels.
- Inflation de référence d'environ 2 %, croissance d'environ 3 %. Ces valeurs sont modifiables par le scénario et par les événements.
- **5 entreprises** dans le scénario de référence (4 à 6 configurables). Les places libres sont tenues par des bots. Chaque équipe nomme son entreprise et reçoit une couleur et un logo.
- Les entreprises démarrent avec **2 marques Dialoq** chacune, dans des positions différenciées (un mode « départ identique » existe).
- **Aucune marque Codeq au départ.** Les projets R&D Codeq sont possibles dès le tour 1 ; le marché commence à acheter dès qu'une marque existe.
- Les deux marchés sont **indépendants** côté demande (Q3), mais partagent le **parc GPU** et le **budget** de la division.

## 3. Marché Dialoq (établi)

### 3.1 Attributs du produit (caractéristiques techniques d'une version de modèle)

| Attribut | Unité / plage | Type | Effet sur l'intensité de calcul (coût) |
|---|---|---|---|
| Profondeur de raisonnement | indice 1–10 | Optimum intérieur : trop profond rend le produit lent et verbeux | Forte hausse |
| Ton (sobre → chaleureux) | indice 1–10 | Nominal : aucun niveau n'est « meilleur » | Neutre |
| Prudence (refus et modération) | indice 1–10 | Optimum intérieur : trop strict agace, trop laxiste inquiète | Légère hausse |
| Mémoire de contexte | 8–1 000 k tokens | Monotone : l'idéal est une attente minimale | Forte hausse |
| Sécurité des données | indice 1–10 | Monotone, peut être soumise à un seuil réglementaire | Hausse (non par calcul, mais par coût d'infrastructure) |
| Intensité de calcul de base | heures GPU / siège-année | Équivalent du coût de base de Markstrat | — |

### 3.2 Segments

Les profils sont qualitatifs ; les valeurs relèvent du scénario. Les flèches indiquent l'importance relative d'un attribut pour le segment.

| Segment | Qui ? | Priorités | Prix | Canaux préférés | Médias |
|---|---|---|---|---|---|
| **Grand public** | Particuliers, usage personnel | Ton chaleureux ↑, prudence moyenne, raisonnement modéré | Très sensible ; prix idéal bas | Direct, Magasins d'applications | Traditionnels, digital payant, influence |
| **Étudiants** | Lycéens et étudiants | Raisonnement ↑, mémoire ↑ (documents longs), ton neutre | Très sensible ; prix de réserve bas | Magasins d'applications, Direct | Digital payant, contenus, influence |
| **Indépendants et créateurs** | Freelances, créateurs de contenu, professions libérales | Polyvalence : raisonnement ↑, mémoire ↑, ton ajustable | Sensible ; lit un peu le prix comme un signal de qualité | Direct | Contenus, digital payant, événements |
| **PME** | Équipes de 5 à 250 personnes | Sécurité ↑, prudence ↑, mémoire moyenne | Modérément sensible | Intégrateurs, Direct | Événements et salons, contenus, digital payant |
| **Grands comptes** | Entreprises de plus de 250 salariés, secteur public | Sécurité ↑↑, prudence ↑↑, raisonnement ↑↑, mémoire ↑↑ | Peu sensible ; un prix trop bas inquiète | Vente grands comptes, Intégrateurs | Événements et salons, relations presse |

Tendances de fond prévues dans le scénario de référence (dérives régulières, M10) :
- les attentes en raisonnement et en mémoire montent dans tous les segments ;
- la sécurité devient critique pour les PME ;
- l'attrait des alternatives gratuites augmente pour Grand public et Étudiants.

## 4. Marché Codeq (émergent)

### 4.1 Attributs

| Attribut | Unité / plage | Type | Effet sur l'intensité de calcul |
|---|---|---|---|
| Autonomie (de la complétion à l'agent) | indice 1–10 | Optimum intérieur | Forte hausse |
| Précision (tâches résolues) | 20–90 % | Monotone | Forte hausse |
| Intégrations (IDE, outils) | 3–40 | Monotone | Faible (coût R&D surtout) |
| Vitesse | indice 1–10 | Optimum intérieur : vitesse contre qualité | Hausse |
| Conformité et sécurité | indice 1–10 | Monotone, coût croissant, peut être soumise à un seuil réglementaire | Hausse |
| Intensité de calcul de base | heures GPU / siège-année | — | — |

### 4.2 Segments (ordre d'adoption, Q22)

| Segment | Priorités | Prix | Rôle dans la diffusion |
|---|---|---|---|
| **Pionniers** (développeurs passionnés, *hackers*) | Autonomie ↑↑, précision ↑, vitesse ↑ | Peu sensibles | Premiers acheteurs ; leur bouche-à-oreille entraîne les suivants |
| **Startups tech** | Vitesse ↑, précision ↑, rapport qualité-prix | Sensibles | Suivent les pionniers ; influencent les équipes d'entreprise |
| **Équipes d'entreprise** | Conformité ↑↑, intégrations ↑↑, autonomie modérée (garder le contrôle) | Peu sensibles, achat via les commerciaux | Majorité tardive, le plus gros volume à terme |

La taille potentielle de Codeq croît selon une dynamique de diffusion (M05). Les études de prévision du marché sont **optimistes** sur Codeq, comme dans Markstrat pour le marché émergent.

## 5. Distribution (Q8)

| Canal | Fonctionnement | Coût ou marge | Levier de l'équipe |
|---|---|---|---|
| **Direct web / app** | Abonnement sur le site ou l'application de la marque | ≈ 10 % (paiement, infrastructure) | Toujours disponible ; le trafic dépend de la notoriété |
| **Magasins d'applications** | Distribution par les plateformes mobiles et de bureau | ≈ 30 % de commission | Budget commercial digital (mise en avant, mots-clés) |
| **Vente grands comptes** | Commerciaux dédiés, cycle de vente long | Coût des ETP | ETP par marque |
| **Intégrateurs et places de marché cloud** | Revendeurs, intégrateurs, catalogues cloud | ≈ 20 % de marge partenaire | ETP « partenaires » par marque (référencement, couverture) |

Remises moyennes pratiquées par canal (prix effectif < prix conseillé) : paramètres de scénario.

## 6. Communication

### 6.1 Catégories de médias (Q14, niveau Markstrat Digital)

1. **Médias traditionnels** (télévision, radio, presse)
2. **Événements et salons** (fort en B2B)
3. **Digital payant** (search, display, social)
4. **Contenus propriétaires** (site, blog, documentation, communauté)
5. **Relations presse et influence**

Chaque segment a ses habitudes médias. L'efficacité de chaque catégorie, et sa contribution à la notoriété ou à la conversion, est cachée et estimable par les études médias et par les expérimentations.

### 6.2 Initiatives (au plus 3 par an et par entreprise)

Elles proviennent d'un menu ; leur liste détaillée reste à concevoir (fiche M03). La V1 inclut au minimum :
- **Réussite client / support premium** (levier de fidélisation) : coût par siège servi ; augmente l'inertie des clients de la marque (γ × (1 + ρR), M01). C'est la réponse à la lacune §7.1 des objectifs pédagogiques.
- Programme partenaires (accélère la couverture du canal Intégrateurs)
- Programme éducation (offre aux établissements, notoriété chez les Étudiants)
- Hackathons et communauté développeurs (Codeq : accélère le bouche-à-oreille des Pionniers)
- Certification de sécurité (rehausse la perception de la sécurité, dans la limite de la réalité)

## 7. Décisions par tour (formulaires)

| Formulaire | Décisions | Contraintes |
|---|---|---|
| **Portefeuille** | Maintenir, modifier, lancer ou retirer chaque marque ; rôle de la marque (texte, sans effet sur le moteur) | ≤ 5 marques par marché ; nom unique |
| **R&D** | Versions de modèle : nom, 5 attributs, intensité de calcul visée (ou « minimale »), budget ; étude de faisabilité ; estimations immédiates | ≤ 5 projets par marché et par tour ; ≤ 5 estimations par tour |
| **Mix par marque** | Prix conseillé ; plan de capacité (sièges) ; budget média et % de recherche publicitaire ; répartition par segment (%) ; répartition par catégorie de média (%) ; objectifs perceptuels (≤ 2 dimensions) | Anti-dumping ; écrêtage des variations de prix > 30 % ; les répartitions totalisent 100 % |
| **Force commerciale** | ETP par canal (Grands comptes, Intégrateurs) et par marque ; budget de mise en avant en magasins d'applications (visibilité) ; budget de performance sur le canal direct (conversion) | Coûts d'embauche et de licenciement sur la variation de l'effectif total |
| **Capacité GPU** | Achat de capacité propre (livrée en t+1, amortie sur 3 ans) ; ordre de priorité des marques sur le parc | Capex financé par le groupe ; amortissement et charge de capital imputés |
| **Initiatives** | Jusqu'à 3 initiatives du menu | Coûts selon l'initiative |
| **Études** | Commande d'études pour la période | Facturées seulement si elles ont un objet |
| **Journal** | Hypothèses, objectifs, prévisions chiffrées (ventes, part, contribution) avec intervalles | Obligatoire selon le profil de niveau |
| **Soumission** | Validation finale explicite | Verrou jusqu'à la clôture par l'enseignant |

**Budget** : 20 % (paramétrable) de la contribution nette de la période précédente, avec plancher et plafond. Le non-dépensé est perdu ; un dépassement est coupé automatiquement, en commençant par la publicité. Des prêts peuvent être accordés par l'enseignant.

## 8. Information et rapports

- **Actualités du marché** (publiques) : tableau de bord de l'industrie, environnement économique, coûts de la période suivante, événements annoncés, ventes, parts, prix et caractéristiques de toutes les marques.
- **Résultats de l'entreprise** (privés) : tableau de bord, compte de résultat jusqu'à la contribution nette (par marque et par marché), capacité et coûts, R&D, rappel des décisions, retours du coach (masquables), décomposition causale des variations.
- **Études** : les 14 types transposés (fiche M09), dont 4 sont fournies dans le rapport de la période 0.
- **Outils** : graphiques, tableau de bord par domaine, plan marketing prévisionnel non relié au moteur, avec comparaison prévu/réalisé.

## 9. Déroulé d'une partie (scénario de référence)

| Tour | Événement de jeu |
|---|---|
| 0 | Rapport de la période 0 (décisions de « l'ancienne direction ») ; 4 études offertes ; découverte de l'interface |
| 1 | Premières décisions ; signaux sur Codeq dans les prévisions de marché |
| 2–3 | Premières marques Codeq possibles ; annonce d'une réglementation sur la sécurité (échéance au tour 5) |
| 4 | Nouvelle génération de GPU annoncée pour le tour 5 (baisse du coût du cloud, obsolescence relative des parcs anciens) |
| 5–8 | Maturation de Codeq ; montée des alternatives gratuites sur Dialoq ; fin de partie au tour 8 |

## 10. Points ouverts du GDD

1. Liste et effets chiffrés des initiatives (M03).
2. Positions initiales des 10 marques Dialoq et asymétries des entreprises (scénario).
3. Valeurs : tailles et croissances des segments, idéaux et dérives, prix idéaux, coûts, budgets (calibration).
4. Nombre d'axes de la carte perceptuelle par marché (fiche M02 ; proposition : 3 axes, comme Markstrat).
5. ~~Règle d'allocation du parc GPU~~ : tranchée dans M07 (ordre de priorité choisi par l'équipe, au prorata par défaut, puis cloud).
