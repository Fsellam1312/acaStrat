# acaStrat

Simulation de stratégie marketing pour l'enseignement supérieur (Master, MBA). Des équipes dirigent chacune une entreprise d'assistants IA sur deux marchés fictifs, Dialoq et Codeq, pendant plusieurs périodes.

- **Moteur déterministe** : même scénario, mêmes décisions, même graine, même résultat. Chaque partie se rejoue et s'audite.
- **Gratuit et hors ligne** : un exécutable sur le PC de l'enseignant, les étudiants jouent dans leur navigateur sur le réseau local.
- **Aucun modèle de langage** dans le fonctionnement du produit.

## État d'avancement

La conception est dans `docs/` : analyse critique, journal des décisions, GDD, spécification mathématique M01 à M12, registre des paramètres, modèle de données, architecture, ADR.

Le développement suit les incréments de `docs/02-plan-de-developpement.md` :
- **E1** (squelette du moteur) : registre, scénario, graines, état immuable, grand livre, ordre d'exécution, contrôle des décisions, coupes budgétaires, budget de la période suivante, commandes `simuler` et `rejouer` ;
- **E2** (demande et choix sur Dialoq) : population synthétique, modèle de choix (logit à archétypes, option de non-achat, similarité, inertie), rationnement et second choix, demande de catégorie, prix de référence, chiffre d'affaires. Faits stylisés vérifiés : élasticités-prix, substitution non proportionnelle, clones, positionnement, fidélité.
- **E3** (perceptions et communication) : apprentissage de la réalité, repositionnement publicitaire borné (part de voix, recherche publicitaire, cohérence de cible, frein de familiarité), écart de promesse, axes de la carte perceptuelle ; expositions par média et par segment, adstock, notoriété avec oubli et encombrement, activation, initiatives Éducation, Grand événement et Certification. Faits stylisés vérifiés : rendements décroissants, part de voix, habitudes médias, élasticité publicitaire, une marque mal positionnée ne gagne pas avec un gros budget.
- **E4** (distribution et force commerciale) : couverture des canaux Grands comptes, Intégrateurs et Magasins d'applications (ETP, publicité, dynamique de ventes, budget de mise en avant, programme partenaires), attrition accélérée sans commerciaux, par compression de marge et par conflit de canal ; recrutements et départs sur l'effectif total, rampe de productivité ; ventes par canal dans le rapport.
- **E5** (capacité et coûts de service) : intensité de calcul et courbe d'expérience, plan de capacité (servi jusqu'à 1,2 × plan, sans stock reporté), parc GPU propre (achat livré l'année suivante, amortissement sur 3 ans, charge de capital, exploitation, plafond d'investissement), réservation cloud (engagement de 80 %, dépassement à la demande), baisse du prix du calcul et générations de GPU, surcoût de sécurité, capacité inutilisée ; anti-dumping sur le coût de revient estimé ; tableau de capacité dans le rapport.
- **E6** (R&D et portefeuille) : projets R&D (intensité minimale, budget requis caché selon complexité, nouveauté, pression sur le coût et expérience), achèvement certain, incertain ou manqué avec tirage reproductible, étude de faisabilité, estimation immédiate biaisée à la hausse ; opérations de portefeuille (modifier, lancer, retirer) et leurs effets sur perceptions, notoriété, couverture, fidélité et expérience ; coût de retrait ; projets et opérations dans le rapport.
- **E7** (finance et indice) : compte de résultat par marque, par marché et pour la division, au centime, dérivé du grand livre ; prêts accordés par l'enseignant (échéancier, intérêts, remboursement sur le budget) ; indice de performance publié à chaque période (contribution, part en valeur, croissance, renouvellement) et règle de fin de partie ; classeur Excel des rapports.
- **E8** (études, rapports et coach) : les 14 études de marché, estimées sur des échantillons de la population simulée (intervalles de Wilson, panel, funnel, échelles sémantiques, carte perceptuelle MDS, analyse conjointe, attribution, expérimentations par rejeu contrefactuel, prévision) ; vues d'équipe filtrées par visibilité ; actualités et rapport d'entreprise ; décomposition causale des variations (valeur de Shapley sur rejeux contrefactuels) et analyse des écarts ; journal de prévisions noté ; coach à règles. Sorties par équipe dans `equipes/<entreprise>/`. Tests de non-fuite et de validité statistique.
- **E9** (bots concurrents) : entreprises virtuelles qui décident à partir de la seule vue d'une équipe et des règles publiées (croyances tirées des études achetées, diagnostic des menaces, cinq archétypes stratégiques et un Réactif, tactique par levier, lissage, conformité budgétaire, journal de prévisions et raisonnement en console) ; trois niveaux (Facile, Normal, Expert) ; bots de test Reconduction et Aléatoire ; mode tournoi parallèle (100 parties de 8 périodes en moins d'une minute sur 4 cœurs). Tests de non-triche, de validité, de budget, de déterminisme et de réaction.
- **E10** (Codeq et événements) : marché émergent Codeq, sans marque au départ, avec diffusion en S (innovation, imitation par l'usage, ordre d'adoption Pionniers, Startups, Équipes d'entreprise) ; dérive des besoins (tendances, influence des acteurs, incidents) ; catalogue d'événements annoncés par le scénario ou la console (réglementation avec exclusion ou amende, génération de GPU, alternatives gratuites, conjoncture, incident, hausse de coûts, contrôle des prix, accélérateur Codeq), contrôlés (préavis, bornes) et publiés ; étude des besoins avant lancement ; coach CO-REG ; bots qui entrent sur Codeq selon leur archétype et se mettent en conformité. Vérifié : courbe de diffusion en S, entrée tardive possible mais plus coûteuse.
- **Jalon PP1** (partie papier) : commandes `papier preparer` et `papier tour` ; classeur Excel de décisions prérempli par équipe et par période, relu et contrôlé avant simulation (erreurs rapportées à la feuille et à la cellule) ; rapport d'équipe Excel ; bots pour les autres entreprises ; partie rejouable. Guide d'animation et questionnaire dans `docs/pp1/`.
- **P1** (plateforme en réseau local, premier incrément) : serveur `acastrat serveur` (API, base SQLite, calculs dans un processus séparé, reprise après redémarrage) ; les étudiants se connectent depuis leur navigateur avec le code de leur entreprise ; console de l'enseignant sur son poste (création de session avec équipes et bots, codes, clôture et simulation, publication, réouverture). Les formulaires de décision détaillés arrivent en P2.
- **P2** (décisions dans le navigateur) : huit onglets (marques et publicité, force commerciale, capacité, R&D, portefeuille, études, initiatives, journal de prévisions) ; enregistrement automatique partagé par l'équipe ; contrôle par le serveur à chaque enregistrement (erreur signalée sur le champ et l'onglet, prix ajustés par les règles, coupes budgétaires) ; panneau de budget détaillé par poste ; remise des décisions.
- **P4** (console complète) : événements et prêts contrôlés par le moteur, résultats internes, exports Excel et manifeste, sauvegardes automatiques et restauration, mises à jour en temps réel.
- **P5** (poste de l'enseignant) : `acaStrat.exe` pour Windows, construit et contrôlé automatiquement ; onglet « Salle et réseau » (adresse et QR code à projeter, pare-feu, test du réseau depuis un téléphone, appareils connectés) ; jalon PP2 scripté, 30 et 60 clients (`docs/pp2/`).
- **P3** (résultats dans le navigateur) : huit onglets par période publiée (synthèse et classement, marchés et environnement, études, comptes, opérations, R&D, analyse, tendances) ; les 14 études en tableaux croisés filtrables avec marge d'erreur au survol ; carte perceptuelle ; décomposition causale et analyse des écarts en barres ; prévisions comparées au réalisé ; courbes d'évolution par entreprise et par marque.

## Démarrage rapide

```bash
uv sync
uv run pytest
uv run acastrat simuler --scenario scenarios/test-minimal.yaml --periodes 4 --graine 1 --sortie sorties/essai
# sorties/essai/rapport.md et sorties/essai/rapports.xlsx
# sorties/essai/equipes/F1/rapport.md : actualités, études, décomposition, coach de l'équipe F1
# décisions : --decisions <dossier> (periode-<t>/<entreprise>.yaml, periode-<t>/journal.yaml)
uv run acastrat rejouer --manifeste sorties/essai
# entreprises virtuelles : --bots F2=volume:normal,F3=defenseur:expert,F4=aleatoire (raisonnement dans console/bots/)
uv run acastrat tournoi --scenario scenarios/test-minimal.yaml --parties 100 --periodes 8 --sortie sorties/tournoi
# --composition rotation|niveaux|fixe ; sorties/tournoi/tournoi.md
# événements de l'enseignant : <dossier>/periode-<t>/console.yaml, par exemple
#   - {type: evenement, code: EV-REG, marche: dialoq, attribut: securite, seuil: 6, periode_effet: 4}
# partie papier (PP1) : voir docs/pp1/guide-animation.md
uv run acastrat papier preparer --scenario scenarios/test-minimal.yaml --periodes 6 --graine 7 --bots F2=volume:normal,F3=defenseur:normal --partie parties/pp1
# distribuer parties/pp1/periode-1/<F>.xlsx et parties/pp1/rapports/<F>/rapport-periode-00.xlsx, remettre les classeurs rendus à leur place
uv run acastrat papier tour --partie parties/pp1
```

## Partie en réseau local

Tous les postes sont sur le même Wi-Fi.

**Sous Windows, sans rien installer** : téléchargez l'exécutable depuis l'onglet *Actions* du dépôt GitHub (dernière exécution réussie de « Exécutable Windows », artefact `acaStrat-windows`), décompressez-le, puis double-cliquez sur `acaStrat.exe` (détails dans `LISEZMOI.txt`, à côté de l'exécutable). La console s'ouvre dans le navigateur ; les données et sauvegardes sont dans `Documents\acaStrat`. Avant le premier cours, faites la répétition de `docs/pp2/repetition-en-salle.md`.

**Depuis les sources** (Windows, macOS, Linux), sur le poste de l'enseignant :

```bash
uv run acastrat serveur            # options : --port 8000 --donnees donnees --scenarios scenarios
```

Le serveur affiche deux adresses : la console de l'enseignant (`http://127.0.0.1:8000/console`, utilisable sur ce poste seulement) et l'adresse à donner aux étudiants (`http://<adresse IP du poste>:8000/`). Au premier lancement, la console demande de choisir un mot de passe. Créez la session (scénario, nombre de périodes, équipe ou bot pour chaque entreprise), puis distribuez les codes d'équipe affichés. Pour une classe, choisissez le scénario `classe-depart-identique` : 5 entreprises qui partent à égalité stricte, aux montants calibrés (voir `docs/calibration/rapport-v0.1.md`) ; `test-minimal` sert aux tests du moteur. La partie est enregistrée dans `donnees/acastrat.sqlite` et reprend après un redémarrage.

La console a cinq onglets. **Partie** : codes, clôture, publication, réouverture. **Salle et réseau** : adresse et QR code à projeter (affichage plein écran), test du réseau depuis un téléphone, règle du pare-feu de Windows en un clic, appareils connectés par équipe. **Événements et prêts** : annoncez un événement (réglementation, génération de GPU, conjoncture…) ou accordez un prêt pour la période en cours ; le moteur contrôle chaque action à l'ajout, et un prêt apparaît aussitôt dans le budget de l'équipe. **Résultats internes** : les valeurs exactes du moteur, que les équipes n'estiment que par leurs études, et le raisonnement des bots. **Exports et sauvegardes** : classeur Excel de la partie et de chaque équipe, manifeste rejouable, sauvegardes. Les écrans des équipes et de la console se mettent à jour d'eux-mêmes.

Une sauvegarde est faite automatiquement à chaque publication dans `donnees/sauvegardes` (les 30 dernières sont gardées). Pour changer de poste ou revenir en arrière, téléchargez une sauvegarde puis restaurez-la depuis l'onglet « Exports et sauvegardes » (ou depuis l'écran d'accueil de la console) ; l'état courant est sauvegardé avant toute restauration.

Si les étudiants n'atteignent pas l'adresse : autorisez acaStrat dans le pare-feu (onglet « Salle et réseau ») et vérifiez que le Wi-Fi n'isole pas les appareils entre eux (fréquent sur les réseaux d'établissement ou « invités » ; un routeur de voyage ou un partage de connexion règle le problème).

Lanceur depuis les sources : `uv run acastrat-lanceur` (port libre, ouverture de la console ; `--verifier` joue une période de contrôle). Construire l'exécutable soi-même, sous Windows : `uv sync --group paquet` puis `uv run --group paquet pyinstaller --noconfirm tools/windows/acaStrat.spec` (résultat dans `dist/acaStrat/`). Partie à blanc scriptée (jalon PP2) : `uv run python tools/pp2/charge.py --clients 30`.

L'interface est déjà compilée dans `src/acastrat/app/static/`. Pour la modifier : `cd web && npm install && npm run build` (Node 20 ou plus).

Voir `CONTRIBUTING.md` pour les règles de développement.
