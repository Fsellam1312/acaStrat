# ADR-007 — PyInstaller en mode dossier et lanceur Tkinter

- **Statut** : proposé (2026-12-14), à valider avec `09-architecture.md`.

## Contexte

L'enseignant doit lancer l'application d'un double-clic sous Windows, sans installer Python ni Node, et obtenir l'adresse à donner aux étudiants.

## Décision

- Empaquetage **PyInstaller en mode dossier** (`onedir`) : un dossier contenant `acaStrat.exe`, les bibliothèques et l'interface compilée. Il est distribué en ZIP, ou via un installateur **Inno Setup** (gratuit) qui crée un raccourci.
- **Lanceur** en Tkinter (inclus dans Python, sans dépendance) et `segno` pour le QR code. Il :
  - démarre le serveur ;
  - affiche l'adresse et le QR code ;
  - vérifie et propose la règle de pare-feu (`netsh`, élévation de droits une seule fois) ;
  - affiche un diagnostic du réseau ;
  - ouvre la console.
- Le support du multiprocessus sous Windows est activé dans l'exécutable (`freeze_support`).

## Alternatives examinées

- **Mode fichier unique** (`onefile`) : démarrage plus lent (décompression à chaque lancement) et davantage de faux positifs des antivirus ; rejeté.
- **Electron ou Tauri** : poids, double chaîne de compilation ; inutile, puisque le navigateur existe déjà.
- **Service Windows** : complexe à installer et à arrêter pour un enseignant ; rejeté.

## Conséquences

- Exécutable **non signé** : Windows SmartScreen affichera un avertissement au premier lancement. Une signature de code est payante : la documentation explique la procédure (« Informations complémentaires → Exécuter quand même »). La signature pourra être reconsidérée plus tard.
- Le build Windows est produit par l'intégration continue sur un exécuteur Windows.
