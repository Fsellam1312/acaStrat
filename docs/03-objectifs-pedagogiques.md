# 03 — Objectifs pédagogiques

> Statut : **v1.0, proposition** (2026-12-14). Ce document est la référence à laquelle chaque mécanisme du moteur doit se rattacher : **un mécanisme sans objectif pédagogique n'a pas sa place dans le jeu**, et un objectif sans mécanisme ne sera pas atteint.
> Références de fiches : M01 à M12 (`02-plan-de-developpement.md` §4).

## 1. Principes de conception pédagogique

1. **Apprendre par l'arbitrage.** Chaque objectif est porté par un arbitrage réel, avec un coût d'opportunité. Une connaissance qui ne change aucune décision n'est pas un objectif du jeu ; elle relève du cours.
2. **Le framework doit payer.** Un étudiant qui applique correctement un cadre (STP, BCG, Rogers…) doit obtenir un avantage mesurable sur celui qui ne l'applique pas. Le jeu n'affiche jamais les frameworks comme des fiches.
3. **Plusieurs voies gagnantes.** Au moins trois stratégies distinctes doivent pouvoir finir dans le premier quartile ; c'est un critère d'équilibrage chiffré (`10-protocole-calibration.md`).
4. **Causalité lisible.** Tout résultat doit pouvoir être expliqué après coup par les rapports, les études et la décomposition causale (M11). L'échec doit être instructif, pas mystérieux.
5. **L'incertitude se réduit en payant et en réfléchissant**, jamais par chance. L'aléa ne sert qu'aux échantillons d'études et à l'achèvement probabiliste de la R&D en cas de budget limite.
6. **Le résultat et le raisonnement sont évalués séparément.** Le classement économique (indice composite) est distinct de la note académique (§6).

## 2. Objectifs d'apprentissage

Format : **verbe observable** — mécanisme porteur — indice observable dans les données — question de débriefing.

### A. Analyse de marché et valeur de l'information

| ID | L'étudiant sait… | Mécanismes | Indice observable | Question de débriefing |
|---|---|---|---|---|
| A1 | **trianguler** plusieurs études (échelles sémantiques, carte perceptuelle, analyse conjointe, panels) pour estimer besoins et perceptions, en tenant compte de leurs marges d'erreur | M09, M02 | Cohérence entre les études achetées et les décisions prises ; écart entre les positions visées et les idéaux réels | « Quelle étude a changé votre décision, et pourquoi lui avez-vous fait confiance ? » |
| A2 | **arbitrer le budget d'information** : acheter une étude seulement si sa valeur attendue dépasse son coût | M09, M08 | Dépenses d'études rapportées à la qualité des prévisions | « Quelle information vous a manqué ? Combien vous a-t-elle coûté ? » |
| A3 | **anticiper** la dérive des besoins des segments à 2 ou 3 ans et viser où le marché *sera* | M10, M02, M06 | Distance au point idéal *futur* des produits lancés | « Où était le segment quand vous avez lancé le projet ? Où était-il à la sortie ? » |
| A4 | **anticiper** les mouvements concurrents à partir de la veille et du benchmark | M09, M12 | Réactions préventives (lancement, prix) avant une attaque | « Qu'est-ce qui annonçait le lancement de votre concurrent ? » |

### B. Stratégie marketing (STP et portefeuille)

| ID | L'étudiant sait… | Mécanismes | Indice observable | Question de débriefing |
|---|---|---|---|---|
| B1 | **évaluer l'attractivité** des segments (taille, croissance, prix acceptable, intensité concurrentielle) et la confronter à ses forces | M01, M05 | Répartition des efforts entre segments rapportée à leur attractivité réelle | « Pourquoi ce segment plutôt qu'un autre ? Quelle était sa rentabilité potentielle ? » |
| B2 | **positionner** une marque en réduisant sa distance perçue au point idéal, et **choisir entre R&D et publicité** pour y parvenir | M02, M03, M06 | Trajectoire de la marque sur la carte perceptuelle ; coût par point de distance gagné | « Pourquoi avoir repositionné par la publicité plutôt que par la R&D, ou l'inverse ? » |
| B3 | **gérer un portefeuille** : lancer, modifier, retirer, maîtriser la cannibalisation, construire des barrières par le multi-marques | M01, M06 | Part de l'entreprise par segment ; ventes prises à ses propres marques | « Votre nouvelle marque a-t-elle pris des ventes aux concurrents ou à vous-mêmes ? » |
| B4 | **arbitrer exploitation et exploration** : moment et ampleur de l'entrée sur Codeq | M05, M06, M07 | Période d'entrée, investissement, part acquise auprès des premiers adoptants | « Trop tôt, trop tard ou au bon moment ? Qu'est-ce qui le montrait ? » |

### C. Mix marketing

| ID | L'étudiant sait… | Mécanismes | Indice observable | Question de débriefing |
|---|---|---|---|---|
| C1 | **fixer un prix fondé sur la valeur**, cohérent avec le positionnement, en tenant compte du prix idéal, du plafond de disposition à payer et du signal de qualité | M01 | Écart au prix idéal du segment cible ; marge unitaire | « Votre prix disait-il la même chose que votre produit ? » |
| C2 | **allouer la communication** selon l'objectif (notoriété ou repositionnement), la cible et la part de voix, en tenant compte des rendements décroissants | M03 | Notoriété par euro investi ; part de voix sur le segment cible | « À partir de quel montant votre euro publicitaire ne rapportait-il plus ? » |
| C3 | **allouer la force commerciale et les canaux** selon les habitudes d'achat des segments et les marges | M04 | Couverture par canal rapportée aux canaux préférés de la cible | « Vos clients achetaient-ils là où vous étiez présents ? » |

### D. Opérations et économie d'un produit d'IA

| ID | L'étudiant sait… | Mécanismes | Indice observable | Question de débriefing |
|---|---|---|---|---|
| D1 | **prévoir la demande** et dimensionner la capacité (cloud à ±20 %) | M07 | Erreur de prévision ; ventes perdues ; capacité inutilisée | « Combien vous ont coûté vos erreurs de prévision, d'un côté et de l'autre ? » |
| D2 | **arbitrer entre acheter et louer** de la capacité GPU, en intégrant charge de capital et obsolescence | M07, M08 | Rentabilité du parc ; taux d'utilisation | « Votre parc GPU a-t-il créé ou détruit de la valeur ? » |
| D3 | **raisonner en économie unitaire** : intensité de calcul, coût par siège, marge par canal, courbe d'expérience, optimisation (distillation) | M06, M07 | Marge unitaire par marque et par canal, dans le temps | « Quel attribut coûtait le plus cher à servir ? Valait-il ce coût ? » |

### E. Finance et pilotage

| ID | L'étudiant sait… | Mécanismes | Indice observable | Question de débriefing |
|---|---|---|---|---|
| E1 | **arbitrer entre court et long terme** sous budget contraint (le budget suivant dépend de la contribution présente) | M08 | Profil temporel de la contribution ; R&D rapportée au CA | « Qu'avez-vous sacrifié cette année pour l'année suivante ? » |
| E2 | **mesurer le retour** d'une dépense marketing et ne dépenser que ce qui rapporte | M08, M09 (expérimentations) | Contribution marginale estimée par les expérimentations rapportée aux dépenses | « Pourquoi ne pas avoir dépensé tout le budget, ou pourquoi l'avoir fait ? » |
| E3 | **piloter par indicateurs** : se fixer des objectifs chiffrés et les suivre | M11 | Objectifs du journal comparés aux résultats | « Vos indicateurs vous ont-ils alertés à temps ? » |

### F. Environnement et responsabilité

| ID | L'étudiant sait… | Mécanismes | Indice observable | Question de débriefing |
|---|---|---|---|---|
| F1 | **anticiper une réglementation annoncée** (seuils de sécurité ou de conformité) et en faire un avantage plutôt qu'une contrainte | M10, M06 | Conformité atteinte avant l'échéance ; coût du rattrapage | « La réglementation vous a-t-elle coûté, ou a-t-elle éliminé vos concurrents ? » |
| F2 | **intégrer les tendances macro** (inflation, croissance, alternatives gratuites, progrès des GPU) dans ses prévisions | M10, M05 | Prise en compte de l'inflation dans les prix ; réaction à l'option gratuite | « Quels signaux de l'environnement avez-vous ignorés ? » |

### G. Métacognition et décision collective

| ID | L'étudiant sait… | Mécanismes | Indice observable | Question de débriefing |
|---|---|---|---|---|
| G1 | **formuler des hypothèses chiffrées** avant de décider (journal, plan marketing prévisionnel) | M11 | Taux de remplissage du journal ; précision des prévisions (erreur moyenne en %, calibration des intervalles) | « Votre plus grosse erreur de prévision : qu'avez-vous mal compris ? » |
| G2 | **diagnostiquer les causes** d'un écart entre prévu et réalisé | M11 (décomposition causale) | Qualité de l'analyse rétrospective écrite | « Quelle part de l'écart vient de vous, des concurrents, du marché ? » |
| G3 | **décider en équipe** sous incertitude et contrainte de temps | plateforme (verrous, historique) | Répartition des contributions dans l'historique | « Comment avez-vous tranché vos désaccords ? » |

## 3. Les arbitrages et leurs mécanismes

| Arbitrage | Comment le jeu le rend réel | V1 ? |
|---|---|---|
| Court terme / long terme | Le budget dépend de la contribution passée ; la R&D, la notoriété et le parc GPU sont des investissements à effet différé | Oui |
| Croissance / rentabilité | Indice composite (croissance et contribution) ; baisser le prix gagne des parts mais réduit la marge et le budget suivant | Oui |
| Acquisition / fidélisation | L'inertie protège les clients existants ; un nouveau client coûte plus de notoriété et de couverture | **Partiel** : aucun levier de fidélisation dédié n'existe encore (voir §7) |
| Innovation / maîtrise du risque | Budget R&D à la limite → achèvement incertain ; entrée sur Codeq coûteuse et incertaine | Oui |
| Part de marché / marge | Prix idéal asymétrique ; règle anti-dumping ; coût par siège | Oui |
| Investissement / trésorerie (budget) | Achat de GPU contre location cloud ; budget non reportable ; prêts | Oui |
| Branding / performance | Répartition entre médias traditionnels et digitaux, et initiatives | **Partiel** en V1, complet en V2 (digital structurel) |
| Spécialisation / diversification | Plafond de 5 marques par marché ; ressources partagées entre segments et marchés | Oui |
| Exploitation / exploration | Dialoq contre Codeq | Oui |

## 4. Les frameworks et la situation de jeu qui les rend utiles

Légende de couverture : **V1** = le jeu crée la situation ; **Partiel** = situation incomplète en V1 ; **V2** = module ultérieur ; **Débrief** = mobilisé en analyse, sans mécanisme dédié.

| Framework | Situation de jeu où il donne un avantage | Couverture |
|---|---|---|
| PESTEL | Événements annoncés : réglementation IA, génération GPU, inflation, alternatives gratuites | V1 |
| SWOT | Diagnostic du tour 1 : chaque entreprise part d'une position différente | V1 |
| Cinq forces de Porter | Rivalité (5 entreprises), substituts (option gratuite), fournisseurs (prix du cloud et des GPU), clients (grands comptes, marges des intégrateurs), entrants (barrières multi-marques sur Codeq) | V1 |
| VRIO | Ressources difficiles à imiter : notoriété accumulée, expérience R&D, parc GPU | V1 |
| STP | Cœur du jeu : segments, ciblage publicitaire, positionnement perceptuel | V1 |
| Matrice BCG | Portefeuille Dialoq (mature) contre Codeq (croissance) | V1 |
| Matrice McKinsey/GE | Attractivité des segments × force relative (parts, perceptions) | V1 |
| Matrice d'Ansoff | Pénétration, nouveaux segments, nouveau marché Codeq | V1 |
| Blue Ocean | Zones vides de la carte perceptuelle ; premiers entrants sur Codeq | V1 |
| Chaîne de valeur de Porter | R&D, capacité, distribution, communication | Partiel (logistique et SAV non modélisés) |
| 4P | Produit, prix, publicité, distribution | V1 |
| 7P | People (force commerciale) ; process et preuve physique non modélisés | Partiel |
| Jobs to Be Done | Descriptions qualitatives des segments dans les études | Partiel |
| Modèle de Kano | Attributs à optimum intérieur et attributs monotones ; seuils réglementaires comme « attributs de base » | Partiel |
| Diffusion de Rogers | Segments Codeq par ordre d'adoption, influence des premiers sur les suivants | V1 |
| AARRR, boucles de croissance, cohortes | Nécessitent le digital structurel et un stock d'abonnés | V2 |
| Unit economics | Coût par siège, marge par canal, intensité de calcul | V1 |
| Customer lifetime value | Approchée par l'inertie et la licence annuelle | Partiel |
| Marketing mix modeling | Expérimentations publicitaires et commerciales en V1 ; MMM complet en V2 | Partiel |
| Balanced Scorecard, OKR | Journal de décisions avec objectifs chiffrés ; tableau de bord par domaine | V1 |
| Économie comportementale | Prix idéal asymétrique (aversion à la perte), inertie, signal prix-qualité | V1 |
| Théorie des jeux | Guerres de prix, course à la capacité, préemption de Codeq, part de voix | V1 |

## 5. Adaptation par niveau (un seul moteur)

Le niveau est un **profil de complexité** du scénario, sans changer le moteur.

| Paramètre | Bachelor | Master | MBA | Executive MBA |
|---|---|---|---|---|
| Niveau cognitif visé (Bloom) | Comprendre, appliquer | Appliquer, analyser | Analyser, évaluer | Évaluer, créer |
| Objectifs prioritaires | B1, B2, C1 à C3, E1, G1 | + A1 à A3, B3, D1 | + A4, B4, D2, D3, E2, F1 | Tous, avec un accent sur A4, D2, E2, F1 et F2 |
| Marchés | Dialoq (Codeq optionnel tardif) | Dialoq + Codeq | Dialoq + Codeq | Dialoq + Codeq |
| Parc GPU propre | Non (cloud seul) | Optionnel | Oui | Oui |
| Études | Sous-ensemble guidé | Les 14 | Les 14 | Les 14, avec plus de bruit |
| Coach automatique | Activé | Activé | Masqué à partir du tour 3 | Masqué |
| Événements | Aucun ou 1 | 1 ou 2, annoncés | Annoncés + console | Annoncés + console, plus denses |
| Nombre de tours | 5 à 6 | 6 à 8 | 8 | 6 à 8 (temps contraint) |
| Journal de décisions | Guidé (questions fixes) | Prévisions obligatoires | Prévisions + intervalles | Prévisions + intervalles + revue stratégique écrite |

## 6. Évaluation académique (distincte du classement)

| Critère | Preuves mobilisées | Pondération indicative |
|---|---|---|
| Qualité du diagnostic stratégique | Journal du tour 1, présentation | 15 % |
| Pertinence des hypothèses | Hypothèses écrites avant chaque tour | 10 % |
| Utilisation des données | Études achetées et citées dans le journal | 10 % |
| Cohérence des décisions | Alignement ciblage / positionnement / prix / canaux (indices §2) | 15 % |
| Qualité des arbitrages | Justifications écrites | 10 % |
| Précision des prévisions | Erreur moyenne en %, calibration des intervalles (automatique) | 10 % |
| Capacité d'adaptation | Réactions aux écarts et aux événements | 10 % |
| Analyse rétrospective et compréhension des erreurs | Analyse écrite des écarts prévu / réalisé | 10 % |
| Performance économique | Indice composite (rang ou progression) | 10 % |

Les pondérations sont modifiables par l'enseignant. Le moteur fournit automatiquement les indicateurs mesurables (précision des prévisions, cohérence, dépenses d'études) ; le reste relève du jugement de l'enseignant, appuyé sur le journal.

## 7. Lacunes identifiées à traiter dans le GDD

1. **Aucun levier de fidélisation dédié en V1.** Proposition : une initiative « réussite client / support premium » qui augmente l'inertie d'un segment, avec un coût par siège, et une satisfaction liée à l'écart entre perception promise et performance réelle. Sans ce levier, l'arbitrage acquisition/fidélisation reste théorique.
2. **CLV seulement approchée** tant qu'il n'y a pas de stock d'abonnés : à expliciter aux étudiants pour ne pas les induire en erreur.
3. **Process et preuve physique (7P)** : volontairement hors périmètre, à dire dans le manuel.
