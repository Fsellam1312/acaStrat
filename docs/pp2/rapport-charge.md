# Jalon PP2 : partie à blanc scriptée

Deux répétitions par `tools/pp2/charge.py` (serveur réel, avec son processus de calcul) : la cible de l'architecture
(30 clients, un étudiant saisit en moyenne toutes les 8 s) et la marge (60 clients, une saisie toutes les 3 s par client,
soit une charge environ cinq fois plus forte). Chaque client garde son flux temps réel ouvert et relit son formulaire à
chaque notification, comme l'interface. Cibles : `09-architecture.md` §1.

Mesures faites sur le poste de développement (Linux). Sur la machine Windows de l'intégration continue, la simulation
d'une période prend 3,4 s et le serveur est prêt en 2 s : même ordre de grandeur, bien sous les cibles. Il reste la
répétition dans la salle réelle, sur son réseau : `repetition-en-salle.md`.

## Cible : 30 clients

Produit par `tools/pp2/charge.py` (30 clients, 90.0 s de saisie, scénario `classe-depart-identique.yaml`, serveur réel avec son processus de calcul, sur le poste de développement). Les cibles viennent de `09-architecture.md` §1.

| Critère | Mesure | Résultat |
|---|---|---|
| Démarrage jusqu'au serveur prêt < 15 s | 0.9 s | atteint |
| 30 clients simultanés, flux temps réel ouverts | 30 flux à mi-parcours | atteint |
| API pendant la saisie < 300 ms au 95e centile (formulaire, enregistrement) | 11 ms | atteint |
| Simulation d'une période sous charge < 10 s | 2.1 s | atteint |
| Mémoire du serveur < 2 Go | 315 Mo | atteint |
| Coupure du Wi-Fi : flux libérés puis rouverts | 30 → 0 → 30 | atteint |
| Arrêt brutal pendant le calcul : période rouverte, brouillons intacts | calcul → ouverte, brouillons intacts | atteint |
| Après l'arrêt brutal, le calcul repris est identique au rejeu témoin | rejeu : code 0 | atteint |
| Aucune erreur serveur | aucune | atteint |

### Latences (ms)

| Requête | Nombre | Médiane | 95e centile | Maximum |
|---|---:|---:|---:|---:|
| connexion | 30 | 233 | 333 | 350 |
| enregistrer | 358 | 5 | 9 | 33 |
| etat | 30 | 29 | 41 | 42 |
| etat pendant le calcul | 90 | 14 | 33 | 36 |
| formulaire | 2163 | 5 | 11 | 42 |
| rapports | 30 | 18 | 22 | 23 |
| verifier | 355 | 11 | 19 | 32 |

Saisie : 355 enregistrements, 3 conflits entre coéquipiers (refusés puis relus, comportement attendu), 2130 notifications reçues par les flux. Lecture des rapports par tous les clients juste après la publication : 0.0 s. Redémarrage après l'arrêt brutal : 0.9 s ; libération des flux coupés : 2.4 s.

Le « contrôle » des décisions passe par l'unique processus de calcul : sous forte saisie simultanée, il attend son tour. Il ne bloque pas la saisie (l'enregistrement est immédiat) ; son délai est mesuré à part.

## Marge : 60 clients, saisie intensive

Produit par `tools/pp2/charge.py` (60 clients, 90.0 s de saisie, scénario `classe-depart-identique.yaml`, serveur réel avec son processus de calcul, sur le poste de développement). Les cibles viennent de `09-architecture.md` §1.

| Critère | Mesure | Résultat |
|---|---|---|
| Démarrage jusqu'au serveur prêt < 15 s | 1.1 s | atteint |
| 60 clients simultanés, flux temps réel ouverts | 60 flux à mi-parcours | atteint |
| API pendant la saisie < 300 ms au 95e centile (formulaire, enregistrement) | 30 ms | atteint |
| Simulation d'une période sous charge < 10 s | 2.3 s | atteint |
| Mémoire du serveur < 2 Go | 320 Mo | atteint |
| Coupure du Wi-Fi : flux libérés puis rouverts | 60 → 0 → 60 | atteint |
| Arrêt brutal pendant le calcul : période rouverte, brouillons intacts | calcul → ouverte, brouillons intacts | atteint |
| Après l'arrêt brutal, le calcul repris est identique au rejeu témoin | rejeu : code 0 | atteint |
| Aucune erreur serveur | aucune | atteint |

### Latences (ms)

| Requête | Nombre | Médiane | 95e centile | Maximum |
|---|---:|---:|---:|---:|
| connexion | 60 | 358 | 550 | 572 |
| enregistrer | 1824 | 5 | 27 | 74 |
| etat | 60 | 102 | 113 | 114 |
| etat pendant le calcul | 180 | 32 | 39 | 43 |
| formulaire | 20581 | 11 | 30 | 110 |
| rapports | 60 | 36 | 42 | 43 |
| verifier | 1700 | 20 | 44 | 119 |

Saisie : 1700 enregistrements, 124 conflits entre coéquipiers (refusés puis relus, comportement attendu), 20397 notifications reçues par les flux. Lecture des rapports par tous les clients juste après la publication : 0.1 s. Redémarrage après l'arrêt brutal : 1.0 s ; libération des flux coupés : 2.9 s.

Le « contrôle » des décisions passe par l'unique processus de calcul : sous forte saisie simultanée, il attend son tour. Il ne bloque pas la saisie (l'enregistrement est immédiat) ; son délai est mesuré à part.
