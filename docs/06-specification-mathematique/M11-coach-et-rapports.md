# M11 — Coach, rapports et décomposition causale

> Statut : **v0.2** (2026-12-15) : précisions de lecture des incréments E8 en §10 (journal D26) et E10 en §11 (journal D28, à valider).
> Décisions amont : journal B11 (coach et outil de plan marketing repris de Markstrat), Q18 (pas de rôles, journal de décisions), Q23 (coach masquable) ; objectifs pédagogiques, principe 4 (« causalité lisible ») ; GDD §8.
> Équivalent Markstrat : actualités du marché (newsletter), rapport d'entreprise, retours automatiques du coach, outil de plan marketing (prévisions saisies par l'équipe et comparées au réalisé). **Ajouts propres au projet** :
> - une **décomposition causale** des variations par rejeu contrefactuel du moteur ;
> - une **analyse comptable des écarts** ;
> - un **score de qualité des prévisions** du journal.

## 1. Intention pédagogique

Objectifs servis :
- **E3** : piloter par indicateurs ;
- **G1** : formuler des hypothèses chiffrées et mesurer leur précision ;
- **G2** : diagnostiquer les causes d'un écart ;
- indirectement, tous les autres objectifs, puisque c'est par M11 que l'équipe **voit** les conséquences de ses décisions.

Le mécanisme doit garantir que :
- **tout résultat est explicable après coup** : « vous avez perdu 4 points de part : −1,5 venait de l'érosion naturelle de votre notoriété, −3,0 de l'arrivée d'un concurrent, +0,5 de votre baisse de prix » ;
- les rapports n'apprennent **rien de plus que ce qu'une entreprise réelle saurait** de ses propres comptes et du marché public : M11 ne contourne pas M09 ;
- le coach **alerte et questionne**, mais ne décide pas à la place de l'équipe.

## 2. Comportement observable attendu

- À l'ouverture de chaque période, l'équipe dispose :
  - des **actualités du marché** (publiques) ;
  - de son **rapport d'entreprise** (privé) ;
  - de ses **études** commandées (M09) ;
  - des **retours du coach** (si le profil les active) ;
  - de la **décomposition** des variations de ses ventes et de sa contribution ;
  - de la **comparaison prévu/réalisé** de son journal.
- Le tableau de bord par domaine montre les indicateurs de l'équipe avec leur tendance et les objectifs qu'elle s'est fixés.
- L'outil de plan marketing permet de projeter un compte de résultat à partir des **hypothèses de l'équipe**, sans interroger le moteur.
- La console enseignant affiche, pour le débriefing, la même chose pour toutes les équipes, avec en plus les vraies valeurs internes et le détail de la décomposition par levier.

## 3. Variables

### 3.1 Entrées

| Élément | Source |
|---|---|
| État de t−1 et de t, décisions de t−1 et de t de toutes les équipes | moteur (lecture seule) |
| Comptes de résultat, budget, coupes, prêts | M08 |
| Ventes, parts, ventes perdues pour cause de capacité L_b | M01 |
| Capacité, utilisation, coûts unitaires | M07 |
| Projets R&D, résultats d'études de faisabilité | M06 |
| Études achetées par l'équipe | M09 |
| Environnement, événements annoncés | M10 |
| Journal : objectifs et prévisions chiffrées avec intervalles | saisie de l'équipe |
| Plan marketing prévisionnel | saisie de l'équipe |

### 3.2 Sorties

Rapports publics et privés, décomposition causale, analyse des écarts, messages du coach, indicateurs de qualité des prévisions, pack de débriefing (console).

### 3.3 Vue d'information d'une équipe

On définit l'**ensemble d'information** 𝓘_{f,t} de l'entreprise f :

```
𝓘_{f,t} = données publiques (actualités du marché, jusqu'à t)
        ∪ données privées de f (comptes, décisions, capacité, R&D, ventes perdues, jusqu'à t)
        ∪ études achetées par f (jusqu'à t)
        ∪ journal et plan de f
        ∪ décomposition causale de f (§4.2, champs déclarés)
```

Le **coach** (§4.4) et les **bots** (M12) ne lisent **que** 𝓘_{f,t}, à travers la même interface typée que l'interface étudiante. C'est ce qui garantit l'absence de fuite.

## 4. Équations et règles

### 4.1 Contenu des rapports

**Actualités du marché** (publiques, toutes les équipes) :
- environnement : inflation, croissance du PIB, prévision à un an, coûts indexés de la période suivante, prix du calcul, événements annoncés avec leurs paramètres (M10) ;
- pour chaque marché :
  - taille totale en sièges et en valeur ;
  - pour chaque marque commercialisée : ventes en sièges et en valeur, part en volume et en valeur, prix conseillé, caractéristiques physiques, entreprise propriétaire, badge de type de marque (Q20) ;
- pour chaque entreprise : chiffre d'affaires, contribution nette, indice de performance et ses composantes (M08) ;
- nouvelles marques lancées et marques retirées.

Les ventes par **segment** et par **canal** ne sont **pas** publiques : elles relèvent des panels (E2, E4).

**Rapport d'entreprise** (privé) :
- compte de résultat par marque, par marché et pour la division (M08), budget de t+1, coupes automatiques, échéancier des prêts ;
- ventes par marque et par canal, ventes perdues pour cause de capacité L_b ;
- capacité : plan, cloud réservé et à la demande, parc par génération, taux d'utilisation, capacité inutilisée (M07) ;
- R&D : projets en cours, dépenses cumulées, projets aboutis et leurs caractéristiques, résultats des études de faisabilité, estimations immédiates (M06) ;
- force commerciale : effectifs par canal et par marque, recrutements et licenciements ;
- rappel des décisions de la période, avec les écrêtages et les rejets (prix ±30 %, anti-dumping, coupes) ;
- décomposition causale (§4.2) et analyse des écarts (§4.3) ;
- retours du coach (§4.4) ;
- comparaison prévu/réalisé du journal (§4.5).

### 4.2 Décomposition causale par rejeu contrefactuel

Le moteur est déterministe. On peut donc **rejouer la période t** en remplaçant une partie de ses entrées par celles de t−1. Pour l'entreprise f, les entrées de la période t sont partagées en trois **groupes** :

| Groupe | Contenu | Valeur de référence (« reconduction ») |
|---|---|---|
| **D** : vos décisions | Toutes les décisions de f en t : prix, publicité, objectifs perceptuels, initiatives, force commerciale, budgets digitaux, capacité, R&D, modifications, lancements, retraits | Décisions nominales de f en t−1 reconduites à l'identique : même prix, mêmes budgets en euros, même effectif, même plan de capacité, pas de nouveau lancement ni de nouvelle modification, mêmes budgets R&D |
| **C** : concurrents | Décisions de toutes les autres entreprises, bots compris | Leurs décisions de t−1 reconduites (une marque lancée en t est absente ; une marque retirée en t reste présente) |
| **E** : environnement | Sorties de M10 et trajectoires de scénario pour t : dérive des besoins et des importances, prix de référence, macroéconomie, inflation et coûts indexés, prix du calcul, alternatives gratuites, événements | Environnement de t−1 figé |

On note Y(·) un indicateur de f calculé par un rejeu pur de la période t (modules M01 à M08, sans M09 ni M11, copie de l'état, aucune persistance, mêmes graines : nombres aléatoires communs, comme pour les expérimentations de M09).

**Étape 1 : dynamique héritée.**

```
Y⁰_t = Y(D⁰, C⁰, E⁰)        (tout reconduit, environnement figé)
H    = Y⁰_t − Y_{t−1}
```

H mesure ce qui serait arrivé **sans aucun changement** : érosion de la notoriété, retour des perceptions vers la base, progression de l'adoption de Codeq, effet de l'inertie, livraison du parc commandé en t−1, poursuite des projets R&D. C'est l'« élan » de la marque.

**Étape 2 : partage de Shapley entre les trois groupes.**

L'écart restant Y_t − Y⁰_t est réparti entre D, C et E par la **valeur de Shapley** (Shapley 1953), sur les 2³ = 8 combinaisons de groupes :

```
φ_g = Σ_{S ⊆ G∖{g}}  |S|! (|G| − |S| − 1)! / |G|!  · [ Y(S ∪ {g}) − Y(S) ]
```

où Y(S) est le rejeu avec les groupes de S à leur valeur réelle de t et les autres à leur valeur de référence.

**Propriétés garanties** (elles justifient le choix de Shapley) :
- **efficacité** : H + φ_D + φ_C + φ_E = Y_t − Y_{t−1}, exactement ;
- **symétrie** : les interactions (par exemple, votre baisse de prix au moment où un concurrent lance une marque) sont partagées équitablement ;
- **nullité** : un groupe sans changement reçoit 0.

**Indicateurs décomposés**, pour chaque marque de f puis pour la division :
- ventes en sièges ;
- part de marché en valeur ;
- contribution après marketing CApM_b ;
- contribution nette CN (division).

**Détail par levier** (sous-décomposition de φ_D). Le groupe D est partagé en 5 leviers :
- prix ;
- communication : publicité, recherche publicitaire, objectifs perceptuels, initiatives ;
- distribution : effectifs commerciaux, Bd^app, Bd^dir ;
- produit : R&D, modifications, lancements, retraits ;
- capacité : plan, cloud, parc.

Le partage se fait par la **valeur d'Owen** (Shapley à deux niveaux, Owen 1977), qui conserve φ_D au total.

**Restitution** : un graphique en cascade, avec une phrase par barre.

```
Y_{t−1} → + dynamique héritée → + vos décisions → + concurrents → + environnement → Y_t
```

Les valeurs sont arrondies à 0,1 point de part et à 1 % des ventes de t−1.

**Visibilité de la décomposition (choix de conception)** :
- Les **4 barres agrégées** (H, D, C, E) sont des champs **déclarés exacts** dans la vue de l'équipe. Elles ne portent que sur ses propres marques et ne révèlent aucune décision concurrente individuelle : les concurrents forment un seul bloc.
- Le **détail par levier** est réservé par défaut à la **console enseignant**. Il équivaudrait à une expérimentation causale gratuite, alors que les expérimentations E12 et E13 sont payantes et donnent des effets **marginaux** et **prospectifs** (M09). Il est **révélé à toutes les équipes à la fin de la partie**, pour le débriefing : chacune confronte ce qu'elle croyait de l'effet de ses leviers à leur effet réel. Il peut aussi être ouvert pendant la partie dans le profil Bachelor, comme aide à l'apprentissage.
- Le détail **par concurrent** n'est jamais montré aux équipes. La console le propose au débriefing.

**Coût de calcul** :
- 1 rejeu de référence + 8 combinaisons par entreprise ;
- avec le détail par levier, 2² × 2⁵ = 128 rejeux par entreprise ;
- pour 5 entreprises, environ 700 rejeux d'une période sans études.

Budget : **moins de 60 s** sur la machine de référence (i7, 16 Go). Le calcul tourne en tâche de fond après la clôture, en parallèle de la génération des rapports. Si le budget de temps est dépassé, le détail par levier est calculé plus tard et signalé « en cours ».

### 4.3 Analyse comptable des écarts (prix, volume, mix, coûts)

C'est une analyse classique de contrôle de gestion, **exacte** et calculée uniquement sur les comptes de l'équipe. Notations pour la marque b :
- Q : sièges vendus ;
- p̄n : prix net moyen, égal à Σ_c w_c pn_c avec w_c la part du canal c ;
- c̄ : coût de service unitaire (CS_b / Q) ;
- Mk : dépenses marketing ;
- M : taille du marché en sièges ;
- s : part en volume.

```
ΔCApM_b = effet marché      (M_t − M_{t−1}) · s_{t−1} · (p̄n_{t−1} − c̄_{t−1})
        + effet part        M_t · (s_t − s_{t−1}) · (p̄n_{t−1} − c̄_{t−1})
        + effet prix        Q_t · Σ_c w_{c,t} (pn_{c,t} − pn_{c,t−1})
        + effet mix canal   Q_t · Σ_c (w_{c,t} − w_{c,t−1}) pn_{c,t−1}
        + effet coût unit.  − Q_t · (c̄_t − c̄_{t−1})
        + effet marketing   − (Mk_t − Mk_{t−1})
```

- L'identité est **exacte**, par construction (somme télescopique).
- Une marque nouvelle (Q_{t−1} = 0) n'a qu'un effet « lancement ».
- Au niveau de la division, s'ajoutent les écarts sur les autres lignes de M08 : recrutements, études, R&D, capacité inutilisée, intérêts, exceptionnels.

L'analyse des écarts dit **où** la contribution a bougé ; la décomposition causale (§4.2) dit **pourquoi**. Les deux sont présentées côte à côte.

### 4.4 Coach automatique

Le coach est un **système de règles déterministe**, sans modèle de langage. Chaque règle R est définie par :
- un identifiant ;
- une condition, évaluée **uniquement sur 𝓘_{f,t}** ;
- une gravité (information, attention, alerte) ;
- un objectif pédagogique lié ;
- un modèle de message en français, rédigé comme un **diagnostic ou une question**, jamais comme une valeur à saisir ;
- un lien vers le rapport ou l'étude qui permet de vérifier.

Catalogue initial :

| Id | Condition (sur 𝓘_{f,t}) | Message type | Objectif |
|---|---|---|---|
| CO-RUPT | L_b > 10 % des ventes de b | « Vous avez refusé X clients faute de capacité. Ils sont partis chez la concurrence et ne seront pas fidèles l'an prochain. » | D1 |
| CO-SURCAP | Capacité inutilisée > 30 % du parc, ou réservation cloud nettement supérieure à l'usage | « Une partie de votre capacité a été payée sans servir. Quelle hypothèse de ventes aviez-vous retenue ? » | D1, D2 |
| CO-BUDGET | Budget non dépensé > 10 %, ou coupe automatique | « Vous avez perdu / dépassé… Voici les postes coupés. » | E1 |
| CO-PRIX | Prix écrêté (±30 %) ou rejeté (anti-dumping) | « Votre décision de prix n'a pas été appliquée telle quelle. » | C1 |
| CO-REG | Réglementation annoncée et caractéristique d'une marque sous le seuil (données publiques et privées) | « La réglementation entre en vigueur au tour N. La marque X n'est pas conforme. Un projet R&D peut-il aboutir à temps ? » | F1 |
| CO-GPU | Nouvelle génération annoncée et achat de parc décidé pour la période qui précède | « Le parc acheté maintenant sera d'ancienne génération dans un an. » | D2 |
| CO-PERTE | CApM_b < 0 deux périodes de suite | « La marque X détruit de la valeur depuis deux ans. Repositionner, relancer ou retirer ? » | B4 |
| CO-AVEUGLE | Aucune étude achetée sur un marché depuis 2 périodes | « Vous décidez sans données récentes sur ce marché. » | A2 |
| CO-PROMESSE | E5 achetée et perception d'un attribut nettement supérieure à la valeur physique correspondante | « Votre communication promet plus que le produit. Attention à la déception des clients. » | B3 |
| CO-NOTO | Baisse de notoriété mesurée (E1) après une baisse du budget média | « Votre notoriété baisse ; votre budget média aussi. » | B2 |
| CO-CODEQ | Prévision E14 en croissance, ou annonce Codeq, et aucun projet Codeq à partir du tour 3 | « Le marché Codeq grandit. Quel est votre plan ? » | A4, D3 |
| CO-PREV | Erreur de prévision du journal > 30 %, ou intervalle manqué deux fois de suite | « Vos prévisions de ventes s'écartent de 35 % du réalisé. Quelle hypothèse était fausse ? » | G1 |

Règles de fonctionnement :
- au plus **5 messages par période** : tri par gravité, puis par enjeu estimé en euros sur les comptes de l'équipe ;
- **jamais de valeur prescrite** (« passez le prix à 42 € » est interdit) ;
- **jamais d'information hors 𝓘_{f,t}**, ce que vérifie un test (§8) ;
- activation selon le profil de niveau (03 §5) : activé en Bachelor et Master, masqué à partir du tour 3 en MBA, masqué en EMBA. L'enseignant peut surcharger ce réglage ;
- l'enseignant peut **désactiver une règle** ou **modifier le texte** d'un message, mais pas sa condition (V1) ;
- tous les messages, affichés ou masqués, sont journalisés. La console montre les **alertes ignorées**, utiles au débriefing (« le coach vous avait signalé la rupture au tour 4 »).

### 4.5 Journal : comparaison prévu/réalisé et qualité des prévisions

Avant de soumettre, l'équipe saisit pour chaque marque :
- une **prévision ponctuelle** ŷ ;
- un **intervalle à 80 %** [l, u], selon le profil.

Les prévisions portent au minimum sur les ventes en sièges, la part de marché et la contribution nette de la division. Après la clôture, M11 calcule :

```
erreur relative     e = (ŷ − y) / y
erreur moyenne      MAPE = moyenne |e|            (précision)
biais               moyenne e                      (optimisme si > 0)
couverture          part des y ∈ [l, u]            (cible : 80 %)
score d'intervalle  IS = (u − l) + (2/α)(l − y)·1[y < l] + (2/α)(y − u)·1[y > u],  α = 0,2
                    (Gneiting & Raftery 2007), normalisé par y
```

- Une couverture très inférieure à 80 % signale un **excès de confiance**, biais classique de décision.
- Ces indicateurs alimentent la grille d'évaluation académique (critère « pertinence des hypothèses ») et **jamais** l'indice économique.
- Les **objectifs** chiffrés du journal (par exemple « 25 % de part sur PME en T4 ») sont affichés dans le tableau de bord, avec leur statut : atteint, en cours, manqué.

### 4.6 Tableau de bord par domaine

Inspiré du tableau de bord prospectif (Kaplan & Norton 1992). Les indicateurs proviennent tous de 𝓘_{f,t} ; un indicateur dépendant d'une étude non achetée est affiché « non mesuré ».

| Domaine | Indicateurs |
|---|---|
| Marché | taille, croissance, parts en volume et en valeur (publiques) |
| Clients | notoriété, intention, fidélité (selon études E1, E2, E3) |
| Produit | caractéristiques, écart aux idéaux estimés (E5, E6, E7), projets R&D |
| Communication | budgets, part de voix estimée (E8, E10) |
| Distribution | effectifs, couverture mesurée (E4), part du direct |
| Opérations | capacité, utilisation, ventes perdues, coût unitaire |
| Finance | CA, CApM, CN, budget, indice et rang |
| Pilotage | objectifs du journal, qualité des prévisions |

Chaque indicateur affiche sa valeur, sa tendance sur les périodes jouées et, s'il existe, l'objectif du journal.

### 4.7 Outil de plan marketing prévisionnel

L'outil est **non relié au moteur** : c'est un tableur structuré.
- L'équipe saisit, pour chaque marque et pour 1 à 3 périodes à venir, ses hypothèses : taille de marché, part, répartition par canal, prix, coût unitaire, dépenses.
- L'outil calcule le compte de résultat prévisionnel avec les **mêmes identités comptables** que M08 (marges de canal publiques, coûts indexés publiés). Il n'appelle jamais le moteur de demande.
- Après la clôture, le plan est comparé au réalisé, ligne à ligne.
- Le plan peut pré-remplir les prévisions du journal (§4.5).

C'est l'équivalent de l'outil de plan marketing de Markstrat. Il n'existe **pas de simulateur « et si ? »** qui interrogerait le moteur : cela ferait fuir la fonction de demande.

### 4.8 Console enseignant et pack de débriefing

La console montre, pour toutes les équipes :
- les rapports ;
- les vraies valeurs internes face aux estimations des études (M09 §9) ;
- la décomposition détaillée par levier et par concurrent ;
- les alertes du coach, affichées et ignorées ;
- la qualité des prévisions ;
- l'historique des décisions (avec leurs modifications, Q18) ;
- les événements déclenchés.

**Pack de débriefing** exportable : graphiques et tableaux de fin de partie, trajectoires des marques sur les cartes perceptuelles réelles, questions de débriefing de `03-objectifs-pedagogiques.md` associées aux moments clés repérés automatiquement :
- plus forte variation de part ;
- plus grande erreur de prévision ;
- alerte ignorée la plus coûteuse ;
- entrée sur Codeq ;
- date de mise en conformité.

**Contrefactuels à la demande** (console uniquement) : rejouer une période ou la fin de partie sans un événement ou avec une décision modifiée, sans persistance.

**Exports** : CSV pour les données, PDF par l'impression du navigateur (feuille de style dédiée, hors ligne).

## 5. Paramètres

| Paramètre | Sens | Classe | Valeur indicative |
|---|---|---|---|
| Arrondis de la décomposition | précision affichée | E | 0,1 point ; 1 % |
| Visibilité du détail par levier | par profil | S | console pendant la partie, équipes en fin de partie (Bachelor : ouvert) |
| Seuils des règles du coach | 10 % ; 30 % ; 2 périodes… | E | §4.4 |
| Nombre maximal de messages du coach | — | E | 5 |
| Activation du coach | par profil | S | 03 §5 |
| α de l'intervalle | niveau de l'intervalle du journal | S | 0,2 (80 %) |
| Budget de temps du calcul contrefactuel | — | E | 60 s |

## 6. Interactions et ordre d'exécution

- Position : **étape 13**, la dernière de la période, après M09 (ordre canonique : `05-graphe-causal.md` §2).
- M11 **lit** tout et **n'écrit rien** dans l'état du marché.
- Les rejeux contrefactuels utilisent le mode « contrefactuel pur » déjà défini pour M09 (copie de l'état, mêmes graines, aucune persistance) et n'appellent que M10 et M01 à M08.
- Les bots (M12) décident ensuite, à partir des rapports et des études produits par M11 et M09, par la même interface que les équipes.

## 7. Risques d'exploitation et garde-fous

| Risque | Garde-fou |
|---|---|
| La décomposition sert d'expérimentation gratuite | Détail par levier réservé à la console par défaut ; 4 barres agrégées et arrondies ; aucun détail par concurrent |
| Le coach révèle une variable cachée | Le coach ne lit que 𝓘_{f,t}, par une interface typée ; test de non-fuite |
| Le coach décide à la place de l'équipe | Messages diagnostiques, aucune valeur prescrite ; plafond de 5 ; masquable |
| Une équipe gonfle ses intervalles pour garantir la couverture | Le score d'intervalle pénalise la largeur |
| Le plan marketing sert à sonder le moteur | Le plan n'appelle jamais le moteur |
| Interprétation abusive de Shapley (« cause unique ») | Phrase d'explication dans l'interface : les interactions sont partagées par convention |
| Calcul trop long en classe | Budget de 60 s, détail par levier différé, calcul pendant la génération des rapports |

## 8. Tests

- **Efficacité** : H + φ_D + φ_C + φ_E = Y_t − Y_{t−1} à 10⁻⁹ près, pour chaque indicateur ; la somme des leviers vaut φ_D.
- **Nullité** : si les concurrents reconduisent exactement leurs décisions, φ_C = 0 ; même chose pour E en environnement constant.
- **Signe** : une baisse de prix isolée, toutes choses égales, donne une contribution positive du levier prix aux ventes en sièges.
- **Analyse des écarts** : la somme des effets est égale à ΔCApM_b exactement.
- **Absence d'effet de bord** : l'état après les rejeux est identique au bit près à l'état sans rejeu.
- **Non-fuite du coach** : la fonction du coach ne reçoit qu'un objet de vue 𝓘_{f,t}. Un test par propriété vérifie que modifier une variable hors de 𝓘_{f,t} (une vraie valeur cachée, une décision concurrente non publique) ne change aucun message.
- **Non-fuite des rapports** : chaque champ d'un rapport d'équipe est déclaré public, privé de f ou déclaré exact. Un test refuse tout champ non déclaré (comme M09 §7).
- **Score d'intervalle** : valeurs de référence sur des cas calculés à la main.
- **Performance** : décomposition complète de 5 entreprises en moins de 60 s sur la machine de référence.
- **Déterminisme** : même partie, mêmes rapports au bit près.

## 9. Visibilité

| Élément | Visible ? |
|---|---|
| Actualités du marché | Public |
| Rapport d'entreprise, analyse des écarts, journal et qualité des prévisions, plan | Privé de l'entreprise |
| Décomposition causale en 4 barres | Privé de l'entreprise (champs déclarés exacts) |
| Décomposition par levier | Console pendant la partie ; toutes les équipes en fin de partie ; ouvrable pendant la partie en Bachelor |
| Décomposition par concurrent, vraies valeurs, alertes ignorées, contrefactuels à la demande | Console uniquement |
| Messages du coach | Privé de l'entreprise, selon le profil |

## 10. Précisions de lecture (incrément E8)

Choix d'implémentation qui complètent la fiche (journal D26).

**Vues.** Chaque champ de l'état porte une étiquette de visibilité. La vue d'une équipe (`VueEquipe`) contient la vue publique, sa vue privée (ses marques, projets, décisions retenues et écritures), les actualités, son rapport, ses études, sa décomposition et son journal. Aucun champ « console » n'y entre. Le coach ne lit que cette vue ; un test à base de propriétés vérifie qu'en perturbant les champs console et les données privées d'une autre équipe, la vue et les messages du coach restent identiques.

**Décomposition causale.**
- Les décisions « réelles » sont les décisions **retenues** après contrôle et coupes. La référence est la **reconduction** des décisions de t − 1, projets en cours poursuivis.
- Groupes : vos décisions, concurrents, environnement. Valeur de Shapley sur les 2³ coalitions (7 rejeux par entreprise), interactions partagées par convention. La « dynamique héritée » est l'écart entre la référence et la période précédente.
- Détail par levier (prix, communication, distribution, produit, capacité) par valeur d'Owen. Les études sont rattachées à la communication.
- Indicateurs : ventes en sièges, part en valeur en points, contribution après marketing par marque et contribution nette de la division, en euros. Ces deux derniers ne sont pas décomposés à t = 1, faute de compte en période 0.
- Arrondis publiés : 0,1 point, 1 % des ventes de t − 1, 1 000 €.

**Analyse des écarts.** Effets marché, part, prix, mix de canaux, coût unitaire et marketing ; effets lancement et retrait pour une marque qui apparaît ou disparaît. La division ajoute une ligne « autres lignes ». La somme des effets est exacte.

**Journal.** MAPE, biais, couverture de l'intervalle et score d'intervalle de Gneiting et Raftery (α = 0,2).

**Coach.** Règles mises en œuvre : CO-RUPT, CO-SURCAP, CO-BUDGET, CO-PRIX, CO-GPU, CO-PERTE, CO-AVEUGLE, CO-PROMESSE, CO-NOTO, CO-CODEQ, CO-PREV.
- CO-PROMESSE ne s'appuie que sur la régression de la perception sur le logarithme de la valeur physique, tirée de l'étude E5 de l'équipe.
- CO-REG : voir §11 (incrément E10).
- La clé de profil `emba` devient `executive_mba` ; un profil inconnu est refusé.

**Reporté.** Tableau de bord (§4.6), outil de plan marketing (§4.7) et dossier de débriefing.


## 11. Précisions de lecture (incrément E10)

Journal D28, à valider. Les actualités publient, dans la rubrique environnement, les **événements annoncés** jusqu'à la période (en vigueur ou à venir), la **croissance du PIB prévue** pour la période suivante et, pour chaque réglementation, les **marques non conformes**. La règle **CO-REG** est mise en œuvre : pour une réglementation annoncée qui n'est pas encore en vigueur et une marque de l'équipe sous le seuil, « La réglementation entre en vigueur au tour N (attribut ≥ seuil sur le marché). La marque X n'est pas conforme. Un projet R&D peut-il aboutir à temps ? » ; gravité « alerte » à un tour de l'échéance, « attention » avant ; enjeu : les ventes en valeur de la marque.

Correctif du rejeu : une coupe budgétaire touche le média avant la recherche publicitaire, si bien que la part de recherche **appliquée** peut dépasser le plafond du formulaire. Un rejeu contrefactuel accepte alors cette part (jusqu'à 1), pour que les décisions réelles redonnent la période à l'identique ; la reconduction, elle, la ramène au plafond.

Correctif de la décomposition (jalon PP1, journal D29) : une marque lancée dans la période n'existe pas dans les coalitions rejouées sans les décisions de l'équipe. Ses indicateurs y valent 0 (ventes, part en valeur, contribution) ; la somme Y_{t−1} + H + φ_D + φ_C + φ_E = Y_t reste exacte, et la marque apparaît avec « période précédente » = 0.

## Références

- Shapley, L. S. (1953). A value for n-person games. In *Contributions to the Theory of Games II*. Princeton University Press.
- Owen, G. (1977). Values of games with a priori unions. In *Mathematical Economics and Game Theory*. Springer.
- Lundberg, S. M., & Lee, S.-I. (2017). A unified approach to interpreting model predictions. *NeurIPS* (usage de Shapley pour expliquer un modèle).
- Gneiting, T., & Raftery, A. E. (2007). Strictly proper scoring rules, prediction, and estimation. *Journal of the American Statistical Association*, 102(477).
- Kaplan, R. S., & Norton, D. P. (1992). The Balanced Scorecard: measures that drive performance. *Harvard Business Review*, 70(1).
- Horngren, C. T., Datar, S. M., & Rajan, M. V. *Cost Accounting: A Managerial Emphasis* (analyse des écarts de prix, volume et mix).
- Larréché, J.-C., & Gatignon, H. *Markstrat Participant Handbook* (édition Digital 2023) : newsletter, rapport d'entreprise, outil de plan marketing, coach.
