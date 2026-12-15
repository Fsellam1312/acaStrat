# Jalon PP2 : répétition dans la salle, avant le premier cours

La partie scriptée (`tools/pp2/charge.py`, résultats dans `rapport-charge.md`) vérifie le serveur : charge, coupures,
arrêt brutal. Elle ne remplace pas un essai **dans la salle réelle, sur son réseau réel, avec le PC du cours** : c'est
l'objet de cette liste, à dérouler une fois, idéalement une semaine avant la séance (compter 45 minutes).

## Matériel

- Le PC de l'enseignant, avec l'exécutable décompressé (dossier `acaStrat`, voir `LISEZMOI.txt`).
- Deux ou trois téléphones ou ordinateurs portables (collègues, étudiants volontaires), dont si possible un Mac avec Safari et un iPhone : les étudiants n'ont besoin que d'un navigateur, mais seul Chromium a été vérifié jusqu'ici.
- Si possible, le plan A : un routeur de voyage (environ 30 €), et le chargeur du PC.

## Déroulé

| # | Étape | Attendu | Si ça échoue |
|---|---|---|---|
| 1 | Lancer `acaStrat.exe` | La fenêtre de texte affiche les adresses ; la console s'ouvre en moins de 15 s | SmartScreen : « Informations complémentaires », « Exécuter quand même » |
| 2 | Choisir le mot de passe de la console, ouvrir l'onglet « Salle et réseau » | Une adresse en 192.168.…, 10.… ou 172.… ; pas de 169.254 | 169.254 : le PC n'a pas obtenu d'adresse ; reconnecter le Wi-Fi |
| 3 | Pare-feu : « Autoriser acaStrat dans le pare-feu » | Invite d'administrateur, puis « règle en place » | Sans droits d'administrateur : demander au service informatique, ou plan B |
| 4 | Sur un autre appareil que le poste (ordinateur portable, ou téléphone en Wi-Fi et pas en 4G), ouvrir l'adresse de test (ou la taper dans la barre d'adresse) | Page verte « Cet appareil atteint le serveur » ; la console l'affiche | Isolation des appareils probable : passer au plan A ou B, puis recommencer à l'étape 2 |
| 5 | Créer une session `classe-depart-identique`, 2 périodes, avec la période d'entraînement ; donner un code à chaque appareil | Chaque appareil se connecte ; « Appareils connectés » augmente | Vérifier l'adresse saisie (http, pas https ; le port) |
| 5 bis | Sur un Mac (Safari) et un iPhone, ouvrir chaque onglet de décision et de résultats, puis la page `/guide` | Tout s'affiche ; les tableaux défilent dans leur cadre sur le téléphone | Noter l'écran et le navigateur ; essayer Chrome ou Firefox en attendant |
| 6 | Sur deux appareils de la même équipe, modifier un prix | L'autre appareil se met à jour en quelques secondes | — |
| 7 | Accorder un prêt à une équipe (onglet « Événements et prêts ») | Le budget de l'équipe augmente aussitôt sur son écran | — |
| 8 | Couper le Wi-Fi d'un appareil 30 s, le rétablir | L'appareil retrouve son formulaire sans rien perdre | Recharger la page |
| 9 | Clôturer la période, puis publier | Calcul en quelques secondes ; les équipes voient leurs résultats | — |
| 9 bis | « Projeter le classement » sur le vidéoprojecteur, puis « Terminer l'entraînement et lancer la vraie partie » | Classement lisible du fond de la salle ; les appareils restent connectés et repartent en période 1 | — |
| 10 | Pendant une saisie, fermer brutalement la fenêtre de texte, puis relancer `acaStrat.exe` | La partie reprend où elle en était ; aucun brouillon perdu | — |
| 11 | Onglet « Exports et sauvegardes » : télécharger une sauvegarde, ouvrir le classeur Excel de la partie | Fichiers lisibles | — |
| 12 | Mettre le PC en veille 2 minutes, le réveiller | Les appareils retrouvent la partie | Désactiver la mise en veille pendant le cours (Paramètres, Alimentation) |

## Plans réseau

- **A, routeur de voyage** : branché sur secteur, le PC et les étudiants se connectent à son Wi-Fi (sans Internet si besoin : acaStrat n'en a pas besoin). Le plus fiable.
- **B, point d'accès mobile de Windows** : Paramètres, Réseau et Internet, Point d'accès sans fil mobile. Environ 8 appareils : un appareil par équipe.
- **C, Wi-Fi de l'établissement** : seulement si l'étape 4 réussit dans la salle même.

## À noter pendant la répétition

Le réseau retenu, le nombre d'appareils connectés, les temps de calcul affichés, tout incident (avec l'heure) : ces
notes complètent `rapport-charge.md` pour clore le jalon PP2.
