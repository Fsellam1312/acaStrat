# 09 — Architecture logicielle

> Statut : **v0.1, à valider** (2026-12-14).
> Entrées :
> - `00-analyse-critique.md` §8 (pile technique validée, modèle d'exécution, contrainte réseau) ;
> - `02-plan-de-developpement.md` (phases et jalons) ;
> - `05-graphe-causal.md` (ordre canonique, rejeu pur) ;
> - `07-registre-parametres.yaml` ;
> - `08-modele-de-donnees.md`.
>
> Les décisions structurantes sont détaillées dans `docs/adr/` (une fiche par décision : contexte, décision, alternatives, conséquences).

## 1. Exigences qui pilotent l'architecture

| Exigence (cahier des charges) | Conséquence d'architecture |
|---|---|
| Gratuit, sans licence par étudiant, sans API payante ni cloud obligatoire | Uniquement des composants libres sous licence permissive (ADR-010) ; aucun appel réseau sortant |
| Hébergé sur le PC Windows de l'enseignant (i7, 16 Go), hors ligne | Un seul processus serveur, SQLite, tous les fichiers servis localement, sans CDN (ADR-002, ADR-003, ADR-008) |
| Multijoueur par navigateur sur le réseau local | Serveur HTTP sur le réseau local, temps réel par WebSocket avec repli (ADR-002) |
| Lancement facile (un exécutable) | Empaquetage PyInstaller et lanceur graphique (ADR-007) |
| Moteur déterministe, reproductible, auditable, testable, sans modèle de langage | Moteur en bibliothèque Python pure, fonctions sans effet de bord ; décisions comme source de vérité (ADR-001, ADR-004) |
| Asymétrie d'information, bots qui ne trichent pas | Vues d'équipe construites à partir des étiquettes de visibilité, filtrage côté serveur uniquement (`08` §3.3, §7 ci-dessous) |
| Français d'abord, modulaire, déployable sur Internet plus tard | Textes dans des catalogues, couche de persistance isolée, authentification remplaçable (§13) |
| Ordinateur d'abord, adaptatif | Interface conçue pour 1 280 px et plus, utilisable sur tablette ; consultation des rapports possible sur téléphone |

**Objectifs chiffrés** (vérifiés au jalon PP2) :

| Mesure | Cible |
|---|---|
| Clients simultanés | 40 navigateurs (6 équipes de 4 à 6 étudiants + console), avec une marge jusqu'à 60 |
| Démarrage du lanceur jusqu'au serveur prêt | < 15 s |
| Simulation d'une période (étapes 0 à 12, sans décomposition par levier) | < 10 s |
| Décomposition causale complète (M11) | < 60 s, en tâche de fond |
| Temps de réponse de l'API pendant la saisie | < 300 ms au 95e centile |
| Mémoire du serveur | < 2 Go |
| Tournoi de 100 parties (incrément E9) | quelques minutes, sur tous les cœurs |

## 2. Vue de contexte

```mermaid
flowchart LR
  subgraph Salle["Salle de cours (réseau local, sans Internet)"]
    R(("Routeur de voyage<br/>(plan A)"))
    subgraph PC["PC de l'enseignant (Windows)"]
      L["Lanceur<br/>IP, QR code, pare-feu, diagnostic"]
      S["Serveur acaStrat<br/>(un processus, un port)"]
      DB[("SQLite<br/>mode WAL")]
      C["Console enseignant<br/>(navigateur local)"]
      L --> S
      S --- DB
      C -->|"127.0.0.1"| S
    end
    E1["Navigateurs<br/>équipe 1"] --> R
    E2["Navigateurs<br/>équipe n"] --> R
    R --> S
  end
```

## 3. Découpage du code

```
acastrat/                      dépôt
├── engine/                    bibliothèque pure : NumPy, SciPy ; aucune E/S
│   ├── registre/              chargement et validation du registre et des scénarios
│   ├── etat/                  sous-états, étiquettes de visibilité, sérialisation canonique, empreintes
│   ├── decisions/             schéma du jeu de décisions, validateurs (étape 0), jeu par défaut
│   ├── modules/               m01 … m11 (un paquet par fiche)
│   ├── bots/                  m12 : archétypes, niveaux (n'importe que engine.vues)
│   ├── pipeline.py            ordre canonique (05 §2), rejeu pur, graines
│   └── vues.py                VuePublique, VuePrivee, VueEtudes, InfoSet
├── app/                       serveur
│   ├── api/                   routes REST de l'équipe et de la console, WebSocket
│   ├── services/              sessions, périodes, clôture, publication, export, import
│   ├── persistance/           accès SQLite, migrations, cache des états
│   ├── auth/                  codes d'équipe, compte enseignant, cookies signés
│   └── travaux/               exécution des simulations hors de la boucle du serveur
├── web/                       interface React (compilée en fichiers statiques)
├── launcher/                  lanceur Windows
├── tools/                     ligne de commande : simuler, tournoi, partie papier (Excel), calibration
├── scenarios/                 scénarios (YAML), dont le scénario de référence
└── tests/                     unitaires, propriétés, faits stylisés, rejeu, non-fuite, API, bout en bout, charge
```

**Règles de dépendance**, vérifiées par un test qui analyse les imports :
- `engine` n'importe **rien** de `app`, `web`, `launcher` ou `tools` ;
- `engine.bots` n'importe que `engine.vues` et ses propres modules : un bot ne peut pas lire l'état brut ;
- `engine.modules.mXX` ne lit que les sous-états qu'il déclare (registre des modules, `05` §7) ;
- `app` utilise le moteur uniquement par son interface publique (§4) ;
- `web` ne communique qu'avec l'API.

## 4. Interface publique du moteur

Toutes les fonctions sont **pures** : mêmes entrées, mêmes sorties, aucune lecture d'horloge, de fichier ou de variable globale.

```python
charger_scenario(chemin_scenario, registre) -> Scenario            # valide les bornes et les classes
initialiser_partie(scenario, graine, config) -> EtatPeriode          # période 0
valider_decisions(etat, decisions, budget) -> (DecisionsValidees, RapportValidation)   # étape 0
simuler_periode(etat, decisions_par_entreprise, actions_console) -> ResultatPeriode
    # étapes 1 à 12 : nouvel état, études syndiquées, écritures comptables, empreinte
produire_rapports(resultat, options) -> Rapports                     # étape 13 (M11)
decomposer(etat_prec, resultat, entreprise, niveau) -> Decomposition  # M11 §4.2, par rejeux purs
vue_equipe(historique, entreprise, periode) -> InfoSet               # seule entrée des bots, du coach, de l'API équipe
decider_bot(info_set, config_bot, graine) -> (Decisions, Raisonnement)  # M12
rejouer(session_export) -> list[Empreinte]                           # vérification de reproductibilité
```

- `ResultatPeriode` contient tout ce que l'application doit persister.
- Le moteur ne décide **jamais** de ce qui est publié : l'application publie, à partir des étiquettes de visibilité.

## 5. Serveur

### 5.1 Modèle d'exécution

- **Un processus** Uvicorn exécute FastAPI (boucle asynchrone) sur **un port** : il sert l'API, les WebSockets et les fichiers statiques de l'interface (ADR-002).
- **Écritures sérialisées** : toutes les écritures en base passent par un écrivain unique (file d'attente asynchrone), ce qui évite les conflits de verrou SQLite (ADR-003).
- **Calculs lourds hors de la boucle** : simulation, décomposition causale, décisions des bots et rejeux s'exécutent dans un **pool de processus** (`ProcessPoolExecutor`, démarrage « spawn » sous Windows). Le serveur reste réactif pendant le calcul (ADR-009).

### 5.2 Clôture d'une période (atomique)

1. L'enseignant clôture : la période passe à `verrouillee`. Les saisies sont refusées et le jeu de décisions par défaut est complété pour les équipes sans soumission.
2. Le service charge l'état de t−1 (cache vérifié par empreinte, ou rejeu), les décisions et les actions de console. Il envoie le tout au pool.
3. Le processus de calcul exécute les étapes 0 à 12 et renvoie `ResultatPeriode`.
4. Le serveur écrit **en une transaction** l'état, les écritures, les études, les validations et l'empreinte, puis passe la période à `simulee`.
5. La décomposition causale et les rapports (étape 13) sont calculés ensuite, en tâche de fond. La console les affiche dès qu'ils sont prêts.
6. L'enseignant publie : `publiee`, notification aux équipes, sauvegarde automatique de la base, ouverture de la période suivante, déclenchement des bots.

En cas d'arrêt brutal pendant les étapes 2 à 4, rien n'est écrit : la période reste `verrouillee` et la clôture peut être relancée.

## 6. API

- **REST en JSON** sous `/api/v1`, schémas Pydantic. La description OpenAPI générée sert à produire les **types TypeScript** de l'interface, ce qui garde le contrat entre serveur et navigateur vérifié à la compilation.
- **Deux espaces** :
  - `/api/v1/equipe/...` : la session et l'entreprise sont déduites du jeton, jamais d'un paramètre ;
  - `/api/v1/console/...` : réservé à l'enseignant (§9).
- Groupes de routes côté équipe :
  - état de la session ;
  - formulaires (lecture, enregistrement avec numéro de version, verrouillage) ;
  - soumission ;
  - estimations R&D immédiates ;
  - rapports ;
  - études achetées ;
  - journal et plan ;
  - export CSV de ses propres données.
- Les réponses côté équipe sont construites **uniquement** à partir de `InfoSet` (`vue_equipe`). Aucune route d'équipe ne lit directement l'état du moteur. Un test parcourt toutes les routes d'équipe et vérifie l'absence de champ `console`.
- **Idempotence** : chaque soumission porte un identifiant de requête ; une soumission rejouée (réseau instable) n'est pas dupliquée.

## 7. Temps réel

- **WebSocket** `/ws` par client, abonné aux canaux de sa session et de son entreprise. Messages :
  - changement de statut de période ;
  - compte à rebours ;
  - formulaire modifié ou verrouillé par un coéquipier ;
  - présence des coéquipiers ;
  - rapports publiés ;
  - annonce d'événement.
- Les messages sont des **notifications**, pas des données : le client recharge l'information par l'API REST. L'état du serveur fait toujours foi.
- **Repli** : si le WebSocket échoue (réseau filtrant, mise en veille), le client interroge le serveur toutes les 5 secondes, puis retente le WebSocket. La reconnexion est automatique.

## 8. Interface

- **React + TypeScript**, compilée par Vite en fichiers statiques embarqués dans l'exécutable. Elle utilise :
  - Tailwind et des composants accessibles Radix ;
  - ECharts pour les graphiques : cartes perceptuelles, cascades, courbes, cartes de chaleur ;
  - TanStack Query pour le cache et la synchronisation avec l'API.
- **Aucune ressource externe** : polices, icônes et bibliothèques sont livrées dans l'application (ADR-008).
- **Écrans étudiants** :
  - accueil de la période ;
  - formulaires (portefeuille, R&D, mix, force commerciale, capacité, initiatives, études) ;
  - journal ;
  - soumission ;
  - rapports ;
  - études ;
  - tableau de bord ;
  - plan marketing ;
  - historique.
- **Écrans console** :
  - sessions et scénarios ;
  - suivi des équipes en direct ;
  - clôture, simulation, publication ;
  - événements, prêts, reprises par un bot ;
  - vraies valeurs et décompositions ;
  - pack de débriefing ;
  - évaluation académique ;
  - sauvegarde, export, import ;
  - diagnostic réseau.
- **Langue** : tous les textes sont dans un catalogue (français en V1), y compris les messages du coach et les libellés d'études. Les nombres et les montants sont formatés en français (`1 234,5 €`).
- **Ordinateur d'abord** : mise en page conçue pour 1 280 px et plus. Sur tablette, l'interface est complète ; sur téléphone, les rapports se consultent, mais la saisie des formulaires est déconseillée.
- **Accessibilité** : contrastes suffisants, navigation au clavier, graphiques accompagnés d'un tableau de données.

## 9. Sécurité (modèle de menace en classe)

| Menace réaliste | Parade |
|---|---|
| Un étudiant tente de voir les données d'une autre équipe | Filtrage côté serveur par `InfoSet` ; entreprise déduite du jeton ; tests de non-fuite sur toutes les routes |
| Un étudiant tente d'accéder à la console | Console **accessible uniquement depuis le PC de l'enseignant** (127.0.0.1) par défaut, plus un mot de passe ; ouverture au réseau sur option explicite |
| Deviner le code d'une autre équipe | Codes aléatoires de 8 caractères, limitation des tentatives, codes renouvelables par la console |
| Modifier les décisions d'une autre équipe | Jeton signé lié à l'entreprise ; aucune route ne prend d'identifiant d'entreprise en paramètre |
| Rejouer ou forger des requêtes | Cookies `HttpOnly` et `SameSite=Strict`, en-tête personnalisé exigé sur les écritures, idempotence |
| Saisie malveillante (scripts dans les textes libres) | Validation Pydantic, échappement systématique à l'affichage, aucune exécution de contenu |
| Absence de HTTPS sur le réseau local | Aucune donnée sensible (pas de nom réel, §10 de `08`) ; pas de fonctionnalité exigeant un contexte sécurisé |
| Fichier d'export altéré | Empreintes vérifiées à l'import ; chaîne d'audit |

## 10. Réseau et lanceur

**Lanceur** (fenêtre native simple) :
1. démarre le serveur et vérifie qu'il répond ;
2. détecte les adresses IP locales et propose celle du réseau de la salle ;
3. affiche l'adresse en clair et en **QR code** ;
4. vérifie la règle du **pare-feu Windows** pour le port et propose de la créer (une élévation de droits, une seule fois) ;
5. affiche un **diagnostic** : nombre de clients connectés, page de test `/ping` à ouvrir depuis un téléphone. Si le téléphone n'atteint pas la page alors qu'il est sur le même Wi-Fi, le lanceur explique l'isolation des clients et propose les plans B et C ;
6. ouvre la console dans le navigateur local ;
7. propose l'arrêt propre et la sauvegarde.

**Plans réseau** (`00` §8.3) :
- **A** : routeur de voyage dédié ;
- **B** : point d'accès mobile de Windows (environ 8 appareils) ;
- **C** : Wi-Fi de l'établissement, après test.

Le port par défaut est configurable, en cas de conflit.

## 11. Fiabilité

- **SQLite en mode WAL**, avec synchronisation sûre. La base survit à un arrêt brutal du PC.
- **Clôture atomique** (§5.2).
- **Sauvegarde automatique** à chaque publication, avec rotation des copies.
- **Reprise** : au redémarrage, le serveur reprend la session en cours dans l'état où elle était. Les clients se reconnectent seuls, et les brouillons déjà envoyés sont conservés en base.
- **Brouillons côté navigateur** : la saisie en cours est aussi gardée dans le stockage local du navigateur, jusqu'à confirmation par le serveur.
- **Journaux techniques** locaux, en rotation, consultables dans la console (page diagnostic).

## 12. Qualité et tests

| Niveau | Outil | Contenu |
|---|---|---|
| Unitaires | pytest | Équations de chaque module, cas calculés à la main |
| Propriétés | Hypothesis | Invariants : bornes, monotonies, comptabilité, efficacité de Shapley, non-fuite, non-triche des bots |
| Faits stylisés | pytest (suite dédiée) | Comportements attendus des fiches (§8 de chaque fiche) |
| Rejeu | fichiers de référence | Parties de référence dont les empreintes d'état sont figées ; tout changement d'empreinte doit être justifié |
| Architecture | test d'imports | Règles de dépendance (§3) |
| API | pytest + client HTTP | Contrat, autorisations, non-fuite sur toutes les routes d'équipe |
| Bout en bout | Playwright | Parcours étudiant et console |
| Charge | Locust | 60 clients simulés pendant une période complète |
| Chaos (jalon PP2) | manuel et scripté | Coupure du Wi-Fi, arrêt brutal du serveur, mise en veille des clients |

**Intégration continue** : GitHub Actions, avec des exécutions sous Linux et sous **Windows** (plateforme cible). Le quota gratuit des dépôts privés suffit pour la taille du projet, à surveiller.

## 13. Évolution vers Internet (V2)

L'architecture ne change pas de forme, seules des briques sont remplacées :

| Brique | Local (V1) | Internet (V2) |
|---|---|---|
| Transport | HTTP sur réseau local | HTTPS derrière un mandataire inverse (par exemple Caddy, certificats automatiques) |
| Base | SQLite | SQLite tant qu'un seul serveur suffit ; PostgreSQL derrière la même couche de persistance si besoin |
| Authentification | codes d'équipe, console locale | comptes enseignants, invitations, console à distance avec double authentification |
| Multi-sessions | une session active (plusieurs stockées) | plusieurs sessions simultanées, isolées |
| Données personnelles | sur le PC de l'enseignant | hébergement, mentions légales, registre RGPD |

Les décisions qui préparent cette évolution dès la V1 sont les suivantes :
- le moteur est indépendant ;
- la persistance est isolée derrière une interface ;
- l'entreprise est toujours déduite du jeton ;
- les textes sont dans un catalogue ;
- rien n'est codé en dur pour le réseau local.

## 14. Fiches de décision d'architecture (ADR)

| ADR | Décision |
|---|---|
| [ADR-001](adr/ADR-001-moteur-bibliotheque-python-pure.md) | Moteur en bibliothèque Python pure ; serveur seule source de vérité |
| [ADR-002](adr/ADR-002-un-processus-un-port.md) | Un processus, un port : API, WebSocket (avec repli) et interface statique |
| [ADR-003](adr/ADR-003-sqlite-wal-ecrivain-unique.md) | SQLite en mode WAL, écrivain unique |
| [ADR-004](adr/ADR-004-decisions-source-de-verite.md) | Les décisions sont la source de vérité ; les états sont un cache contrôlé par empreinte |
| [ADR-005](adr/ADR-005-serialisation-canonique.md) | Sérialisation canonique des états (JSON + tableaux NumPy), sans pickle |
| [ADR-006](adr/ADR-006-authentification-locale.md) | Codes d'équipe, cookies signés, console limitée au poste local |
| [ADR-007](adr/ADR-007-empaquetage-pyinstaller-lanceur.md) | PyInstaller en mode dossier et lanceur Tkinter |
| [ADR-008](adr/ADR-008-interface-react-hors-ligne.md) | Interface React + TypeScript entièrement hors ligne |
| [ADR-009](adr/ADR-009-calculs-dans-un-pool-de-processus.md) | Calculs lourds dans un pool de processus |
| [ADR-010](adr/ADR-010-dependances-et-determinisme.md) | Dépendances permissives, épinglées ; algorithmes sensibles implémentés en interne |
