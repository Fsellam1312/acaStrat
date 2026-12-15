# 02 — Plan de développement

> Statut : **v1.0, proposition** (2026-12-14). S'appuie sur les décisions de `01-journal-grilling.md`, qui fait foi en cas de conflit avec `00-analyse-critique.md`.

## 1. Principes directeurs

1. **La documentation précède le code.** Aucun mécanisme n'est codé sans sa fiche de spécification validée : équations, paramètres, tests d'acceptation.
2. **Le moteur est une bibliothèque Python pure**, sans dépendance à l'API, à la base de données ou à l'interface. Il est utilisable par les tests, les notebooks, les tournois de bots et le serveur.
3. **On avance par incréments verticaux.** Chaque incrément produit un moteur exécutable de bout en bout (décisions → simulation → rapport), même incomplet.
4. **Humains et bots jouent très tôt.** Une partie « papier » (décisions saisies dans un tableur, rapports exportés) est possible dès la fin de la Phase 1, avant toute interface web.
5. **La calibration est continue.** Chaque fiche définit des faits stylisés testés automatiquement dès son implémentation, sans attendre la Phase 2.
6. **Au plus près de Markstrat**, sauf les écarts actés : parc de GPU, univers IA, études calculées comme de vrais sondages.

## 2. Vue d'ensemble

```
Phase 0  Conception        ── docs 03 à 09 + fiches M01 à M12 + registre de paramètres
Phase 1  Moteur (J1)       ── incréments E1 à E10, CLI + export Excel, bots
           └─ Jalon PP1 : partie papier interne (vous + 2 ou 3 collègues contre des bots)
Phase 2  Calibration       ── tournois, sensibilité, chasse aux exploits
           └─ Jalon G1 : « go » interface si critères d'équilibrage atteints
Phase 3  Plateforme (J2)   ── serveur LAN, interface étudiants, console enseignant
           └─ Jalon PP2 : partie en réseau local à blanc (charge, coupures, crash)
Phase 4  Pilote            ── une classe réelle (Master), puis itération
V2       Extensions        ── digital structurel, rôles, freemium, bilan/DCF Executive,
                              effets de réseau bornés, LLM optionnel
```

Ordres de grandeur, inchangés depuis `00-analyse-critique.md` §1 (hypothèse) : Phases 0 et 1 en 3 à 4 mois, Phase 2 en 1 à 2 mois, Phases 3 et 4 en 3 à 4 mois.

## 3. Phase 0 — Conception : livrables dans l'ordre

| # | Livrable | Contenu | Dépend de |
|---|---|---|---|
| 03 | `03-objectifs-pedagogiques.md` | Objectifs d'apprentissage mesurables par niveau (Bachelor → Executive MBA). Pour chacun : le mécanisme qui crée l'arbitrage, l'indice observable et la question de débriefing. | journal |
| 04 | `04-game-design-document.md` | Univers Dialoq/Codeq, entreprises, segments, attributs et plages, canaux, médias, décisions par tour (formulaires), rapports, études, déroulé d'une partie, scénario de référence qualitatif. | 03 |
| 05 | `05-graphe-causal.md` | Graphe des variables (décision → état → résultat) avec retards. Il sert à vérifier l'absence de boucle intra-période et de double comptage. | 04 |
| 06 | `06-specification-mathematique/` | Une fiche par mécanisme (voir §4). | 05 |
| 07 | `07-registre-parametres.yaml` | Chaque paramètre : valeur, plage, unité, classe (littérature / scénario / équilibrage), source et justification. | 06 |
| 08 | `08-modele-de-donnees.md` | État de partie, décisions, résultats, journal d'événements, versionnement moteur et scénario. | 06 |
| 09 | `09-architecture.md` + `adr/` | Moteur, serveur, persistance, réseau local, sécurité, empaquetage Windows. | 08 |
| 10 | `10-protocole-calibration.md` | Faits stylisés, cibles littérature, tournois, critères d'équilibrage chiffrés. | 06, 07 |

### Format imposé d'une fiche mécanisme (`06-specification-mathematique/Mxx-*.md`)

1. Intention pédagogique (objectifs de `03` couverts).
2. Comportement observable attendu (comme le décrirait un manuel étudiant).
3. Variables d'entrée et de sortie, avec unités.
4. Équations, avec justification et références.
5. Paramètres (renvoi au registre).
6. Interactions avec les autres fiches et position dans l'ordre d'exécution.
7. Risques d'exploitation identifiés et garde-fous.
8. Tests : unitaires, faits stylisés, cas limites.
9. Ce qui est visible par les équipes et ce qui reste caché.

## 4. Fiches de la spécification mathématique

Ordre d'exécution d'une période (annuelle) et fiches correspondantes :

> Ordre canonique détaillé dans `05-graphe-causal.md` §2. Il a été révisé lors de la rédaction du graphe : M05 passe en étape 2, car M03 a besoin de la population de l'année ; M06 et M07 s'exécutent en deux temps ; M08 applique les coupes budgétaires à l'étape 0.

| Ordre | Fiche | Mécanisme |
|---|---|---|
| 0 et 11 | M08 Finance et budget | Compte de résultat jusqu'à la contribution nette, grand livre interne, budget = % de la contribution précédente (plancher et plafond), coupes automatiques, prêts, indice composite |
| 1 | M10 Environnement et événements | Inflation, croissance, dérive des points idéaux, événements annoncés, progrès exogène (coût du calcul) |
| 2 | M05 Demande de catégorie | Taille des segments, option de non-achat et alternatives gratuites, diffusion sur Codeq (bouche-à-oreille retardé et plafonné) |
| 3 et 10 | M06 R&D et portefeuille | Versions de modèle, budget requis caché, intensité minimale, achèvement (certain / probabiliste / échec), faisabilité contre estimation immédiate, lancement / modification / retrait, plafond de 5 marques |
| 4 | M02 Perceptions et positionnement | Attributs physiques → perçus, objectifs perceptuels (≤ 2 dimensions), limite de repositionnement liée à la notoriété, recherche publicitaire |
| 5 | M03 Communication et notoriété | Budgets média par catégorie et par segment, débordement, notoriété (stock avec oubli), part de voix, initiatives, effet sur la demande totale |
| 6 | M04 Distribution et force commerciale | ETP par canal et par marque, coûts d'embauche et de licenciement, couverture par canal, marges, remises |
| 7 et 9 | M07 Capacité et coûts | Plan cloud ±20 %, parc GPU commun (achat t+1, amortissement 3 ans, charge de capital), allocation entre marques, sous-capacité, courbe d'expérience, intensité de calcul |
| 8 | **M01 Population et choix** | Population synthétique pondérée, utilité par distance au point idéal (prix asymétrique + plafond), inertie, logit, filtres notoriété × couverture × capacité |
| 12 | M09 Études de marché | Les 14 types, échantillonnage, biais, délais, coûts |
| 13 | M11 Coach et rapports | Retours automatiques, rapports publics et privés, décomposition causale des variations (cascade) |
| 14 | M12 Bots concurrents | Archétypes stratégiques, accès restreint aux mêmes rapports et études que les humains |

**Priorité de rédaction : M01 → M02 → M05 → M03 → M04 → M07 → M06 → M08 → M09 → M10 → M11 → M12.** Le modèle de choix conditionne tout le reste.

## 5. Phase 1 — Moteur : incréments

Chaque incrément est livré avec ses tests et un rapport Markdown/Excel généré par la ligne de commande.

| Incr. | Contenu | Critère d'acceptation |
|---|---|---|
| E1 | Squelette : état de partie, chargement du scénario, graines (`SeedSequence` par période et par module), grand livre, ordre d'exécution, CLI `simuler`, rejouabilité | Deux exécutions identiques produisent des sorties identiques au bit près ; invariants comptables verts |
| E2 | M01 + M05 sur Dialoq avec perceptions = attributs (sans publicité) | Faits stylisés : part décroissante avec la distance à l'idéal ; élasticités-prix émergentes dans la fourchette cible ; cannibalisation non proportionnelle (pas d'effet IIA) |
| E3 | M02 + M03 | Repositionnement borné ; notoriété en S avec oubli ; rendements décroissants ; une marque mal positionnée ne gagne pas avec un gros budget |
| E4 | M04 | La couverture répond aux ETP avec saturation ; arbitrage marges/canaux visible |
| E5 | M07 | Pas de stock reporté ; surcapacité coûteuse ; sous-capacité = ventes perdues ; arbitrage parc propre contre cloud non trivial |
| E6 | M06 | Cas de référence du type Markstrat (budget suffisant / insuffisant / coût visé sous le minimum) reproduits |
| E7 | M08 + export Excel des rapports | Contribution nette cohérente au centime ; budget suivant correct ; indice calculé |
| E8 | M09 (les 14 études) + M11 | Les erreurs d'échantillonnage suivent la théorie ; aucune variable cachée n'apparaît dans une sortie d'équipe (test de non-fuite) |
| E9 | M12 (au moins 4 archétypes de bots) | Un tournoi de 100 parties tourne en moins de quelques minutes sur votre PC |
| E10 | Codeq (marché émergent) + M10 événements | Courbe de diffusion en S ; entrée tardive possible mais plus coûteuse |

**Jalon PP1, partie papier** : 6 à 8 tours, décisions dans un classeur Excel modèle, rapports exportés. Objectif : vérifier la compréhension, la charge cognitive, la durée d'un tour et le ressenti de justice. Les retours sont consignés et la spécification est amendée avant la Phase 2.

*État :* outillage prêt (commande `acastrat papier`, classeurs et rapports Excel, `docs/pp1/` ; journal D29). La séance reste à tenir.

## 6. Phase 2 — Calibration et équilibrage

- **Faits stylisés** : suite de tests qualitatifs, exécutée en intégration continue.
- **Cibles littérature** : élasticité-prix, élasticité publicitaire, élasticité de la force commerciale, paramètres de diffusion. Ce sont des cibles de validation, pas des entrées (voir `00-analyse-critique.md` §3.1).
- **Tournois** : des milliers de parties entre archétypes, avec des graines et des scénarios variés.
- **Critères de go (G1), à chiffrer dans `10`** : aucune stratégie pure ne gagne plus d'un seuil de parties ; au moins 3 archétypes distincts figurent dans le premier quartile ; pas de faillite structurelle d'un archétype raisonnable ; écart de classement explicable par la décomposition causale.
- **Sensibilité** : indices de Sobol, pour identifier les paramètres qui dominent les résultats.
- **Chasse aux exploits** : bots « adversariaux » qui cherchent les extrêmes (prix plancher, tout en publicité, parc GPU maximal, marques clones…).

## 7. Phase 3 — Plateforme

- Serveur FastAPI unique qui sert l'API, les WebSockets (avec repli en polling) et le front React compilé, sur un seul port.
- SQLite en mode WAL ; journal d'événements des décisions ; instantané par tour ; clôture de tour atomique.
- Interface étudiants : tableaux de bord, formulaires de décision verrouillés par formulaire, études, plan marketing prévu/réalisé, journal de décisions avec prévisions chiffrées.
- Console enseignant : sessions, scénarios, modules, événements, verrouillage, simulation, variables internes, sauvegarde et restauration, exports CSV/Excel, rejeu contrefactuel, outils de débriefing.
- Lanceur Windows : IP locale, QR code, vérification du pare-feu, diagnostic d'isolation Wi-Fi.
- **Jalon PP2** : partie à blanc sur routeur de voyage avec 30 clients simulés, coupure Wi-Fi et arrêt brutal du serveur.

Incréments (D30) :

| Incrément | Contenu | État |
|---|---|---|
| P1 | Base SQLite, service de calcul dans un processus séparé, API équipe et console, sécurité (codes, cookies signés, console locale), commande `acastrat serveur`, squelette d'interface (connexion, accueil équipe avec résultats publiés, console : mot de passe, création de session, codes, clôture, publication, réouverture) | Fait |
| P2 | Formulaires de décision étudiants (mix, médias, force commerciale, capacité, R&D, portefeuille, études, initiatives, journal), contrôle en direct et budget restant | Fait |
| P3 | Rapports et études dans l'interface, graphiques (carte perceptuelle, tendances, décomposition, écarts) | Fait |
| C1 | Calibration du scénario de classe (D33) : départ identique à 5 entreprises, coûts du calcul et budgets ; premier relevé des critères d'équilibre (`docs/calibration/rapport-v0.1.md`) | Fait (équilibre des stratégies à poursuivre) |
| P4 | Console complète (D34) : événements, prêts, résultats internes, exports, sauvegarde et restauration, temps réel (flux SSE) | Fait |
| P5 | Lanceur Windows (D35) : `acaStrat.exe` construit et contrôlé par GitHub Actions, onglet « Salle et réseau » (QR code, pare-feu, test du réseau, appareils connectés), jalon PP2 scripté (`docs/pp2/`) | Fait (répétition dans la salle réelle à faire) |

## 8. Phase 4 — Pilote

Une classe de Master, 6 à 8 tours. Observation, questionnaire, analyse des journaux de décisions, ajustements, puis rédaction des manuels étudiant et enseignant.

## 9. Gouvernance de la documentation (pour les agents de développement)

- Les documents `docs/` font foi. Toute divergence code/documentation est un bug de l'un ou de l'autre, tranché explicitement.
- Toute décision nouvelle donne lieu à une ligne dans le journal ou à un ADR.
- Un `CONTRIBUTING.md` à la racine sera créé au début de la Phase 1 : conventions de code, commandes de test, règles de non-fuite et de déterminisme. Il s'adresse à tout développeur, humain ou assisté par un outil. Aucun fichier propre à un outil d'IA n'est ajouté au dépôt (D16).

## 10. Prochaine étape proposée

Rédiger `03-objectifs-pedagogiques.md` (court), puis la fiche **M01 Population et choix**, la plus structurante. Le GDD (`04`) sera rédigé en parallèle de M01, car les segments et les attributs y sont figés.
