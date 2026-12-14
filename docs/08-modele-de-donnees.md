# 08 — Modèle de données

> Statut : **v0.1, à valider** (2026-12-14).
> Entrées : `05-graphe-causal.md` (ordre canonique, propriétaire unique de chaque variable d'état), `07-registre-parametres.yaml`, fiches M01 à M12, GDD §7 (formulaires), journal Q18 (verrous par formulaire et historique des modifications), Q20 (noms libres, identifiants système).
> Ce document définit **quoi** est stocké et **pourquoi**. Les choix techniques de stockage (formats de sérialisation, bibliothèques) sont tranchés dans `09-architecture.md` et ses ADR.

## 1. Principes

1. **La partie est une suite de décisions, pas une suite d'états.** La source de vérité d'une partie est :
   - le scénario ;
   - la version du registre et la version du moteur ;
   - la graine maîtresse ;
   - les **décisions** de chaque période ;
   - les **actions de la console** (événements, prêts, reprises par un bot).
   
   Les états de chaque période se **recalculent** à l'identique à partir de ces éléments, ce qui rend la partie rejouable, auditable et vérifiable. Les états sont aussi enregistrés, comme **cache** contrôlé par empreinte (§8).
2. **Deux couches séparées** :
   - le **modèle du moteur** : objets Python purs, sans base de données, immuables pour une période donnée ;
   - le **modèle applicatif** : tables SQLite pour les sessions, les équipes, les saisies, les rapports publiés et le journal d'audit.
   
   Le moteur ne connaît pas SQLite.
3. **Un seul module écrivain par variable d'état** (`05-graphe-causal.md` §4). L'état d'une période est composé de sous-états, un par module propriétaire.
4. **Chaque champ porte une étiquette de visibilité** : public, privé, étude ou console. Les vues d'équipe sont **construites** à partir de ces étiquettes, jamais écrites à la main. C'est la base du test de non-fuite (M09 §7, M11 §3.3).
5. **Ajout seul.** Décisions, événements de console, écritures comptables et journal d'audit ne sont jamais modifiés ni supprimés : une correction est une nouvelle entrée qui annule ou remplace la précédente.
6. **Données personnelles minimales** (§10).

## 2. Vue d'ensemble

```mermaid
erDiagram
  SESSION ||--o{ ENTREPRISE : comprend
  SESSION ||--o{ PERIODE : "se déroule en"
  SESSION ||--o{ EVENEMENT_CONSOLE : "reçoit"
  ENTREPRISE ||--o{ MEMBRE : "regroupe"
  ENTREPRISE ||--o{ MARQUE : possede
  ENTREPRISE ||--o{ PROJET_RD : developpe
  PERIODE ||--o{ SAISIE_FORMULAIRE : "contient"
  ENTREPRISE ||--o{ SAISIE_FORMULAIRE : "soumet"
  PERIODE ||--|| ETAT_PERIODE : "produit (cache)"
  PERIODE ||--o{ RESULTAT_ETUDE : "produit (syndiqué)"
  ENTREPRISE ||--o{ COMMANDE_ETUDE : passe
  COMMANDE_ETUDE }o--|| RESULTAT_ETUDE : "donne accès à"
  PERIODE ||--o{ RAPPORT : publie
  ENTREPRISE ||--o{ ENTREE_JOURNAL : redige
  PERIODE ||--o{ ECRITURE : "comptabilise"
  SESSION ||--o{ AUDIT : trace
```

## 3. Modèle du moteur

### 3.1 Identifiants

Les identifiants du moteur sont **déterministes** : ils ne dépendent que de la session et de l'ordre des décisions, jamais de l'horloge ni du hasard du système.

| Objet | Forme | Exemple |
|---|---|---|
| Entreprise | `F{n}`, n = 1 à 6 (ordre de création) | `F3` |
| Marque | `{entreprise}-{marché}-{séquence}` | `F3-D-02` |
| Projet R&D | `{entreprise}-P{marché}-{séquence}` | `F3-PC-005` |
| Segment, canal, média, attribut | clés du registre (`grand_public`, `app`, `contenus`, `memoire`…) | — |

- Les **noms** choisis par les équipes (entreprise, marques, versions de modèle) sont des **libellés** (Q20). Ils ne servent jamais de clé.
- Toute itération sur des collections suit l'**ordre des identifiants**, jamais l'ordre d'insertion d'un dictionnaire ou d'une base : c'est une condition du déterminisme.

### 3.2 État d'une période

`EtatPeriode(t)` est un objet immuable composé de sous-états, chacun écrit par un seul module :

| Sous-état | Propriétaire | Contenu principal | Dimensions indicatives (scénario de référence) |
|---|---|---|---|
| `env` | M10 | IPC, π, y, z̄, ω̄, p̂ par segment ; prix du calcul ; Φ ; règles réglementaires actives ; effets d'événements en cours | 8 segments × 5 attributs |
| `demande` | M05 | M_s, A_s, P_s, V0_s | 8 segments |
| `portefeuille` | M06 | marques (marché, entreprise, projet de base, statut, périodes de lancement et de retrait, conformité) ; projets (spécification x, I_req, I_min, I⁰, **budget requis BR**, dépenses cumulées, statut, période d'achèvement) ; résultats des faisabilités et estimations | ≤ 6 × 10 marques ; ≤ 6 × 2 × 5 projets actifs |
| `perceptions` | M02 | B, Δ, q, G, coordonnées des axes Ax | marques × 5 attributs |
| `communication` | M03 | notoriété a par segment, stocks d'adstock par catégorie, Act, G_b, M^eff, dépense digitale de l'industrie | marques × segments × 5 catégories |
| `distribution` | M04 | couverture par canal, effectifs (par canal et par marque, y compris les recrues de l'année), prix nets | marques × 4 canaux |
| `capacite` | M07 | parc par lot (génération, UC, date d'achat, VNC) ; cumul d'expérience par projet ; intensité I ; réservation cloud ; K, S, U ; coûts par marque ; coût unitaire estimé publié | lots ≤ 6 × 10 |
| `marche` | M01 | état de fidélité H (archétype × marque achetée) ; demande D, ventes Q, ventes perdues L par marque × segment × canal | 8 × 1 000 archétypes × (marques + 1) |
| `finance` | M08 | compte de résultat par marque, marché et entreprise ; budget de t+1 ; prêts ; indice et composantes | 6 entreprises |
| `bots` | M12 | croyances lissées de chaque bot | par bot |

Ne fait **pas** partie de l'état, car régénéré de façon déterministe à partir du scénario et de la graine : la **population d'archétypes** (idéaux, importances, prix de réserve individuels). Seule son **empreinte** est enregistrée, pour vérifier qu'elle est identique au rejeu.

Le **grand livre** (§6.6) est tenu par M08 dans la couche applicative : il est écrit une fois par période, à partir des écritures produites par M08b.

### 3.3 Étiquettes de visibilité

Chaque champ des sous-états et des sorties est déclaré avec une étiquette :

| Étiquette | Qui le voit | Exemples |
|---|---|---|
| `public` | toutes les équipes | prix conseillés, caractéristiques des marques commercialisées, ventes et parts totales par marque, CA, contribution et indice de chaque entreprise, environnement publié |
| `prive` | l'entreprise propriétaire | compte de résultat détaillé, effectifs, capacité, ventes par canal de ses marques, ventes perdues, projets R&D (sauf BR et I_min) |
| `etude:E{n}` | les acheteurs de l'étude E{n} | uniquement par les sorties de M09, jamais par lecture directe du champ |
| `exact_declare` | l'entreprise propriétaire | décomposition causale en 4 barres (M11) |
| `console` | l'enseignant seulement | idéaux réels, perceptions réelles, notoriété réelle, BR, paramètres, croyances des bots |

Un champ sans étiquette fait échouer le chargement du moteur : aucune donnée n'est visible « par défaut ».

### 3.4 Vues dérivées

- `VuePublique(t)` : champs `public` des périodes ≤ t.
- `VuePrivee(f, t)` : champs `prive` et `exact_declare` de f, pour les périodes ≤ t.
- `VueEtudes(f, t)` : résultats des études commandées par f, pour les périodes ≤ t.
- **𝓘_{f,t}** = VuePublique ∪ VuePrivee ∪ VueEtudes ∪ journal et plan de f.

C'est le **seul** objet que reçoivent l'interface étudiante, le coach (M11) et les bots (M12).

## 4. Entrées du moteur

### 4.1 Jeu de décisions d'une entreprise pour une période

Structure validée par un schéma, versionnée avec le moteur. Exemple abrégé :

```json
{
  "entreprise": "F3",
  "periode": 4,
  "portefeuille": [
    {"marque": "F3-D-01", "action": "maintenir"},
    {"marque": "F3-D-02", "action": "modifier", "projet": "F3-PD-004"},
    {"action": "lancer", "marche": "codeq", "nom": "Forgeline", "projet": "F3-PC-002"}
  ],
  "rd": [
    {"projet": "F3-PC-005", "nouveau": true, "nom": "Forgeline 2", "marche": "codeq",
     "x": {"autonomie": 7, "precision": 72, "integrations": 18, "vitesse": 6, "conformite": 8},
     "intensite_visee": "minimale", "budget": 1800000},
    {"projet": "F3-PD-006", "faisabilite": true}
  ],
  "estimations_immediates": ["F3-PC-005"],
  "mix": {
    "F3-D-01": {
      "prix": 24.0, "plan_capacite": 410000,
      "pub": {"budget": 3200000, "part_recherche": 0.10,
              "segments": {"pme": 0.6, "grands_comptes": 0.4},
              "medias": {"evenements": 0.4, "contenus": 0.3, "digital_payant": 0.2, "rp_influence": 0.1, "traditionnels": 0.0}},
      "objectifs_perceptuels": [{"dimension": "securite", "cible": 6.2}]
    }
  },
  "force_commerciale": {
    "F3-D-01": {"etp_grands_comptes": 14, "etp_integrateurs": 6, "budget_app": 0, "budget_direct": 150000}
  },
  "capacite": {"achat_parc_uc": 0, "priorite": ["F3-D-01", "F3-D-02"]},
  "initiatives": [{"type": "certification_securite", "marque": "F3-D-01"}],
  "etudes": [{"type": "E5", "marche": "dialoq", "renforce": false}, {"type": "E7", "marche": "dialoq"}]
}
```

- Un **jeu de décisions par défaut** existe toujours : c'est la reconduction de la période précédente, sans nouveau lancement, projet ni étude. Il s'applique à une équipe qui n'a rien soumis, et sert de référence à la décomposition causale (M11 §4.2).
- Le journal et le plan marketing ne font **pas** partie du jeu de décisions : ils n'entrent jamais dans le moteur.

### 4.2 Actions de console

Les actions de console sont des entrées du moteur au même titre que les décisions. Toutes sont datées, attribuées à l'enseignant et rejouables.

| Type | Contenu |
|---|---|
| Événement | code du catalogue (M10 §4.6), paramètres, période d'annonce, période d'effet ; annulation éventuelle avant effet |
| Prêt | entreprise, montant, taux, durée |
| Reprise | entreprise, passage humain → bot (archétype, niveau) ou bot → humain, période |
| Réglage | pondérations de l'indice, visibilité du coach et de la décomposition, révélation des bots |
| Correction | remplacement d'une décision déjà soumise (erreur de saisie signalée par une équipe), avec motif. Entraîne le recalcul des périodes concernées |

## 5. Sorties du moteur

| Sortie | Granularité | Stockage |
|---|---|---|
| Résultats d'étude | (période, type, marché, option renforcée) : **un seul résultat syndiqué**, partagé par tous les acheteurs | `resultat_etude` + `commande_etude` (§6.4) |
| Résultats de faisabilité et d'estimation | (entreprise, projet, période) | dans `portefeuille`, étiquette `prive` |
| Actualités du marché | période | `rapport` (type public) |
| Rapport d'entreprise | (entreprise, période) | `rapport` (type privé) |
| Décomposition causale et analyse des écarts | (entreprise, période) ; détail par levier et par concurrent | `rapport` (avec la visibilité M11 §9) |
| Messages du coach | (entreprise, période), y compris les masqués | `message_coach` |
| Raisonnement des bots | (entreprise bot, période) | `raisonnement_bot` (console) |
| Pack de débriefing | session | généré à la demande, non stocké |

## 6. Modèle applicatif (SQLite)

Les colonnes listées sont les colonnes **métier** principales. Toutes les tables ont aussi une clé primaire et une date de création.

### 6.1 Session et participants

| Table | Colonnes principales | Remarques |
|---|---|---|
| `session` | nom, profil de niveau, scénario (identifiant + empreinte SHA-256), version du registre, version du moteur, graine maîtresse, nombre d'entreprises, statut, période courante, réglages (JSON) | Une session = une partie |
| `entreprise` | session, identifiant moteur (`F3`), nom choisi, couleur, logo (référence), type (humain ou bot), archétype et niveau si bot, code d'accès d'équipe (haché) | |
| `membre` | entreprise, pseudonyme, appareil (empreinte de navigateur, facultative) | Aucun nom réel requis (§10) |
| `enseignant` | identifiant, mot de passe (haché), rôle | Un seul compte enseignant suffit en V1 |

### 6.2 Périodes

| Table | Colonnes principales |
|---|---|
| `periode` | session, numéro, statut (§7), date d'ouverture, date limite affichée, date de clôture, date de publication, empreinte de l'état calculé |

### 6.3 Saisies et soumissions (verrous par formulaire, Q18)

| Table | Colonnes principales | Remarques |
|---|---|---|
| `saisie_formulaire` | session, période, entreprise, formulaire (`portefeuille`, `rd`, `mix`, `force_commerciale`, `capacite`, `initiatives`, `etudes`, `journal`), version (entier croissant), contenu (JSON), auteur (membre), date, statut (`brouillon`, `verrouille`) | **Ajout seul** : chaque enregistrement crée une nouvelle version, ce qui donne l'historique des modifications |
| `soumission` | session, période, entreprise, versions retenues de chaque formulaire, date, auteur | La soumission fige un ensemble de versions. Elle peut être rouverte par l'enseignant avant la clôture |
| `rapport_validation` | session, période, entreprise, liste des écrêtages, rejets et coupes (étape 0) | Affiché dans le rapport d'entreprise |

**Concurrence entre coéquipiers.** Chaque formulaire porte un numéro de version. Un enregistrement fondé sur une version périmée est refusé (verrouillage optimiste) : l'interface affiche « modifié par un coéquipier », avec la différence. Un membre peut **verrouiller** un formulaire pour signaler qu'il le considère comme terminé ; un autre membre peut le déverrouiller, et l'opération est tracée.

### 6.4 Études

| Table | Colonnes principales | Remarques |
|---|---|---|
| `resultat_etude` | session, période, type, marché, renforcé (oui/non), contenu (JSON typé), empreinte | Généré à chaque période, acheté ou non (M09 §2.1) |
| `commande_etude` | session, période, entreprise, type, marché, renforcé, coût | Donne accès au résultat correspondant ; le coût est passé en charge par M08 |

### 6.5 Rapports, coach, journal

| Table | Colonnes principales |
|---|---|
| `rapport` | session, période, type (`actualites`, `entreprise`, `decomposition`, `ecarts`), entreprise (vide si public), visibilité, contenu (JSON), date de publication |
| `message_coach` | session, période, entreprise, règle (`CO-RUPT`…), gravité, texte, affiché (oui/non), données citées (JSON) |
| `entree_journal` | session, période, entreprise, hypothèses (texte), objectifs (JSON), prévisions (JSON : variable, marque, valeur, borne basse, borne haute), analyse rétrospective (texte), version |
| `plan_marketing` | session, entreprise, période de saisie, horizon, contenu (JSON), version |
| `score_prevision` | session, période, entreprise, variable, erreur, couverture, score d'intervalle (M11 §4.5) |
| `raisonnement_bot` | session, période, entreprise, lignes (JSON) |

### 6.6 Grand livre

| Table | Colonnes principales |
|---|---|
| `ecriture` | session, période, entreprise, marque (facultative), compte débité, compte crédité, montant, module émetteur, libellé |
| `compte` | code, libellé, nature (charge, produit, compte courant du groupe, immobilisation…) |

**Invariant** : pour chaque (session, période, entreprise), la somme des débits est égale à la somme des crédits ; le compte de résultat stocké dans `finance` est égal à celui **recalculé** depuis les écritures.

### 6.7 Console et audit

| Table | Colonnes principales | Remarques |
|---|---|---|
| `evenement_console` | session, type (§4.2), contenu (JSON), période d'annonce, période d'effet, statut (`programme`, `annule`, `applique`), auteur | Entrée du moteur |
| `audit` | session, horodatage, acteur (enseignant, membre, système, bot), action, objet, détail (JSON), **empreinte chaînée** | Chaque entrée contient l'empreinte de la précédente : une modification a posteriori de la trace est détectable |
| `evaluation` | session, entreprise, critère de la grille académique (03 §6), note, commentaire, évaluateur | **Séparée** du moteur et de l'indice |

### 6.8 Cache des états

| Table | Colonnes principales |
|---|---|
| `etat_periode` | session, période, conteneur sérialisé (sous-états du moteur), empreinte SHA-256, version du moteur |

## 7. Cycle de vie

**Session** : `preparation` → `en_cours` → `terminee` → `archivee`.

**Période** :

```
ouverte ──(clôture par l'enseignant)──▶ verrouillee ──(simulation)──▶ simulee ──(publication)──▶ publiee
   ▲                                          │                          │
   └────────(réouverture avant simulation)────┘                          │
   └──────────────(annulation de la simulation, avant publication)───────┘
```

- **Ouverte** : les équipes saisissent ; les bots soumettent.
- **Verrouillée** : plus aucune saisie. Les équipes sans soumission reçoivent le jeu par défaut (§4.1).
- **Simulée** : étapes 0 à 13 exécutées (`05-graphe-causal.md` §2). L'enseignant peut consulter les résultats dans la console, puis les publier ou annuler la simulation. L'annulation est permise parce que l'état est entièrement recalculable.
- **Publiée** : rapports et études visibles par les équipes. La période suivante s'ouvre.
- Une **correction** après publication (§4.2) est possible mais exceptionnelle : elle recalcule les périodes concernées, republie les rapports et est signalée à toutes les équipes.

## 8. Déterminisme, versions et reproductibilité

- **Graines** : `SeedSequence(graine maîtresse)` dérivée par (période, module) ; un flux supplémentaire par bot ; une graine par résultat d'étude (période, type, marché). Les rejeux contrefactuels (M09, M11) réutilisent les mêmes flux.
- **Empreintes** : chaque état de période est sérialisé de façon **canonique** (clés triées, flottants en représentation exacte), puis haché. Au rejeu, l'empreinte recalculée doit être identique à l'empreinte stockée. Un écart signale une non-reproductibilité, qui est un défaut bloquant.
- **Versions** : une session enregistre les versions du moteur, du registre et du scénario. Elle est toujours rejouée avec **ses** versions. Une mise à jour du moteur ne s'applique pas à une partie en cours, sauf version corrective déclarée compatible (mêmes empreintes sur les parties de test).
- **Rejouabilité complète** : l'export d'une session (§9) contient tout ce qu'il faut pour la rejouer sur une autre machine. Avec la même version empaquetée de l'application, les empreintes sont identiques au bit près. Avec d'autres versions de bibliothèques ou un autre processeur, la comparaison se fait avec une tolérance (ADR-004, ADR-010).

## 9. Persistance, volumes, export

- **SQLite en mode WAL**, un seul processus serveur écrivain (choix validé ; détails dans `09-architecture.md`).
- **Volume estimé** pour une partie de 6 entreprises et 8 périodes :
  - le cache des états (dominé par l'état de fidélité H, environ 1 à 3 Mo par période compressée) ;
  - les études et les rapports en JSON, d'environ 1 Mo par période ;
  - au total, **moins de 100 Mo par partie**. Un PC de 16 Go de mémoire et un disque ordinaire suffisent largement.
- **Export d'une session** : un fichier unique (archive contenant le JSON des tables de la session et les états en cache) pour :
  - l'archivage ;
  - le transfert vers une autre machine ;
  - la future version en ligne ;
  - la reprise d'une partie interrompue.
- **Import** : vérification des versions et des empreintes avant activation.
- **Sauvegarde automatique** : copie de la base à chaque publication de période, dans un dossier choisi par l'enseignant.

## 10. Données personnelles (RGPD)

- **Aucune donnée nominative n'est requise.** Les étudiants rejoignent leur équipe par un code d'accès et choisissent un pseudonyme. L'enseignant fait la correspondance avec ses listes hors de l'application, s'il le souhaite.
- Toutes les données restent **sur la machine de l'enseignant** : aucun service externe, aucun traceur.
- **Conservation** : l'enseignant peut supprimer une session, ou l'anonymiser (pseudonymes remplacés par « Membre 1 », « Membre 2 »…). Une durée de conservation par défaut est proposée à la création de la session (par exemple un an), avec un rappel.
- Les textes libres (journal, plan, analyses) peuvent contenir des données personnelles saisies par les étudiants : ils suivent la même politique de conservation.
- Pour la future version en ligne, ces principes restent valables ; l'hébergement et les mentions légales seront traités à ce moment-là.

## 11. Invariants et tests

- **Propriétaire unique** : chaque champ des sous-états a un module écrivain déclaré ; une écriture par un autre module fait échouer les tests.
- **Visibilité** : tout champ a une étiquette ; la sérialisation d'une vue d'équipe ne contient aucun champ `console` (test de non-fuite, par propriété).
- **Comptabilité** : équilibre des écritures ; égalité entre compte de résultat stocké et recalculé ; budget de t+1 cohérent avec M08.
- **Rejeu** : rejouer une session depuis ses entrées redonne les mêmes empreintes d'état, période par période.
- **Ajout seul** : aucune requête de mise à jour ni de suppression sur `saisie_formulaire`, `evenement_console`, `ecriture` et `audit` (vérifié par le code d'accès aux données, avec un test qui recherche ces requêtes).
- **Audit** : la chaîne d'empreintes est vérifiable de bout en bout.
- **Export / import** : aller-retour sans perte ; empreintes identiques.
- **Concurrence** : deux enregistrements simultanés du même formulaire produisent une version acceptée et un refus explicite, jamais une perte silencieuse.
