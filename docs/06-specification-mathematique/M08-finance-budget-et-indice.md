# M08 — Finance, budget et indice de performance

> Statut : **v0.2** (2026-12-14) : précisions de lecture de l'incrément E7 en §4.7 (journal D25).
> Décisions amont : journal Q1 (centre de profit), Q7 (capex du groupe, amortissement et charge de capital dans la contribution), Q17 (indice composite publié, pondérations paramétrables), T6 ; GDD §7.
> Équivalent Markstrat : compte de résultat jusqu'à la contribution nette, budget = 20 % de la contribution précédente (plancher et plafond), coupes automatiques, prêts, indice boursier composite. **Écarts** : le parc GPU (amortissement et charge de capital) et la formule de l'indice, publiée.

## 1. Intention pédagogique

Objectifs servis : **E1** (court terme / long terme sous budget contraint), **E2** (ne dépenser que ce qui rapporte), **E3** (piloter par indicateurs), **D2** (rentabilité du capital), **D3** (économie unitaire), **G1** (prévisions chiffrées comparées aux résultats).

Le mécanisme doit faire comprendre :
- la **cascade de la marge** : du chiffre d'affaires à la contribution par marque, puis à la contribution nette ;
- qu'un **budget dépend de la performance passée** : une mauvaise année réduit les moyens de la suivante (spirale à éviter, ou à rompre par un prêt) ;
- que **tout dépenser n'est pas une obligation** : un euro dépensé doit rapporter plus d'un euro ;
- qu'un **actif coûte son capital**, même s'il est financé par le groupe (logique EVA) ;
- que l'indice récompense un **équilibre** entre rentabilité, croissance, part de marché et renouvellement.

## 2. Comportement observable attendu

- Le rapport financier présente, par marque, par marché et pour la division : chiffre d'affaires, coût de service, contribution avant marketing, coûts marketing et commerciaux, contribution après marketing ; puis, au niveau division : études, R&D, capacité inutilisée, intérêts, éléments exceptionnels, **contribution nette**.
- Le budget de la période suivante vaut **20 % de la contribution nette**, entre un plancher et un plafond indexés. Le non-dépensé est perdu. Un dépassement est **coupé automatiquement**, en commençant par la publicité.
- L'enseignant peut accorder un **prêt** : le principal augmente le budget de la période d'octroi ; les intérêts réduisent la contribution ; le principal est remboursé par annuités sur les budgets suivants.
- L'**indice** est publié avec sa formule. Il est calculé chaque période pour chaque entreprise et rendu public, comme dans Markstrat.

## 3. Variables

### 3.1 Entrées (par période)

| Élément | Source |
|---|---|
| Sièges servis S_{b,s,c}, prix nets pn_{b,c} | M01, M04 |
| Ventes au prix client p_b (1 − δ_c) (chiffre d'affaires « marché », pour les parts en valeur) | M01, M04 |
| Coût de service par marque ; coût de capacité inutilisée ; amortissements ; charges de capital ; investissement | M07 |
| Budgets publicitaires (média + recherche) | décisions (M03) |
| Effectif commercial, recrutements, licenciements, Bd^app, Bd^dir | M04 |
| Initiatives | M03 |
| Études commandées | M09 |
| Budgets R&D, études de faisabilité, coûts de retrait | M06 |
| Amendes réglementaires (paramètres M10, statut de conformité M06, chiffre d'affaires du périmètre M01) et coûts exceptionnels d'événements | M10, M06, M01 |
| Prêts accordés | console enseignant |

### 3.2 Sorties

Compte de résultat (marque / marché / division), grand livre, budget de t+1, échéancier des prêts, indice et ses composantes, indicateurs de pilotage (vers M11).

## 4. Équations

### 4.1 Grand livre interne (partie double)

La division n'a ni trésorerie ni bilan visibles (Q1). Le moteur tient pourtant un **grand livre en partie double** pour garantir la cohérence comptable. Comptes minimaux :

| Compte | Nature |
|---|---|
| Produits : chiffre d'affaires net par marque et par canal | produit |
| Charges : une par ligne du compte de résultat (§4.2) | charge |
| Parc GPU (valeur brute, amortissements cumulés) | actif interne |
| Compte courant groupe | contrepartie de tous les flux : le groupe encaisse les ventes, paie les dépenses et finance le parc |
| Prêts du groupe (principal restant dû) | dette interne |

Chaque flux est une écriture équilibrée. Le compte de résultat **est dérivé** du grand livre ; il n'est jamais calculé séparément. Seul le compte de résultat est montré aux équipes ; la console enseignant voit tout.

### 4.2 Compte de résultat

Par marque b (puis agrégé par marché et pour la division) :

```
CA_b       = Σ_{s,c} S_{b,s,c} · pn_{b,c}                                    (chiffre d'affaires net de remises et de marges de canal)
CS_b       = coût de service de b (M07 : calcul utilisé + cloud facturé + surcoût sécurité + initiative « réussite client » par siège)
CAvM_b     = CA_b − CS_b                                                        (contribution avant marketing)
Mk_b       = publicité média + recherche publicitaire + ETP affectés à b (coût annuel) + Bd^app_b + Bd^dir_b + initiatives fixes rattachées à b
CApM_b     = CAvM_b − Mk_b                                                      (contribution après marketing)
```

Division :

```
CN = Σ_b CApM_b
     − recrutements et licenciements
     − études de marché
     − R&D (budgets de projets + études de faisabilité)
     − coût de capacité inutilisée du parc (M07)
     − intérêts des prêts
     − éléments exceptionnels (retraits de marques, amendes, événements)
```

- Le coût du parc **utilisé** (amortissement, charge de capital, exploitation) est inclus dans CS_b au prorata de l'usage (M07). La part **inutilisée** est une ligne de la division.
- La **charge de capital** n'est pas un décaissement : c'est le coût d'opportunité du capital du groupe. La contribution nette est donc une **contribution économique**, dans l'esprit de l'EVA. C'est par elle que l'indice intègre la rentabilité du capital GPU (Q17).
- Les dépenses de R&D sont passées en charges dans la période, comme dans Markstrat (pas d'immobilisation).

### 4.3 Budget de la période suivante

```
B_{t+1} = clip( β_B · CN_t ,  B^min_{t+1} ,  B^max_{t+1} )  +  principal des prêts accordés en t+1  −  remboursements de principal dus en t+1
```

- β_B = 20 % (Markstrat). B^min et B^max sont indexés sur l'inflation. B^min est le **filet de sécurité** du groupe : une division en difficulté garde de quoi agir, ce qui joue le rôle de plan de sauvetage (`00-analyse-critique.md` §3.6).
- **Le budget couvre** : publicité (média + recherche), force commerciale (ETP, recrutements, licenciements), budgets digitaux commerciaux, initiatives (les coûts par siège sont évalués sur le plan de capacité), études de marché, R&D et études de faisabilité.
- **Le budget ne couvre pas** : le coût de service (payé par le chiffre d'affaires, comme le coût de transfert de Markstrat), l'investissement GPU (groupe, sous plafond, M07), les intérêts, les éléments exceptionnels.
- **Le non-dépensé est perdu.**

### 4.4 Contrôle et coupes automatiques

- **À la saisie** : le serveur affiche en continu le budget restant. Une soumission en dépassement est **acceptée avec avertissement explicite**, comme dans Markstrat.
- **À la clôture**, si les engagements dépassent B_t, l'excédent est coupé dans cet ordre, au prorata entre marques à chaque étape :
  1. publicité média ;
  2. recherche publicitaire ;
  3. budgets digitaux commerciaux ;
  4. initiatives (de la dernière saisie à la première) ;
  5. études (de la dernière commandée à la première) ;
  6. budgets R&D (au prorata).

  La force commerciale n'est pas coupée : c'est un engagement contractuel. Si elle dépasse à elle seule le budget, le manque est imputé en éléments exceptionnels.
- Chaque coupe est journalisée et signalée dans le rapport.

### 4.5 Prêts

Paramètres saisis par l'enseignant : principal K, taux r^p, durée n, période d'octroi P.

```
Période P : budget + K ; intérêts = r^p · K
P+1 … P+n : annuité constante A = K · r^p / (1 − (1 + r^p)^{−n}) ; intérêts = r^p · capital restant dû ; principal = A − intérêts
```

Les intérêts sont une charge de la contribution nette ; le principal est déduit du budget de la période (§4.3). L'échéancier est publié dans le rapport privé (même logique que l'exemple de Markstrat).

### 4.6 Indice de performance (formule publiée)

L'indice vaut **1 000** pour l'entreprise de référence en t = 0. Il est calculé chaque période :

```
Indice_{f,t} = 1 000 · Σ_c w_c · clip( R_{c,f,t} , R_min , R_max )
```

| Composante | Formule | Ce qu'elle récompense | Poids par défaut |
|---|---|---|---|
| R1 Contribution | CN moyenne par période depuis t = 1 / CN^ref (contribution d'une entreprise moyenne en t = 0, indexée) | Rentabilité économique, coût du capital inclus | 0,45 |
| R2 Part de marché | part de marché en valeur, tous marchés confondus / (1 / nombre d'entreprises) | Poids concurrentiel | 0,20 |
| R3 Croissance | CA_{f,t} / ( CA_{f,0} · (1 + g^ref)^t ) | Croître plus vite que le marché de référence | 0,20 |
| R4 Renouvellement | part du CA issue de marques lancées ou modifiées depuis 3 périodes au plus / 0,5 | Innovation et adaptation (équivalent de la « qualité des projets » de Markstrat) | 0,15 |

- Bornes : R_min = −0,5 et R_max = 3, pour éviter qu'une composante écrase les autres.
- Les pondérations sont **paramétrables** par l'enseignant (avec une somme égale à 1) et affichées aux équipes.
- **Règle de fin de partie** (anti-court-termisme) : pour l'indice final, les dépenses de publicité, de force commerciale et de R&D de la **dernière** période sont remplacées, dans R1, par la moyenne des 3 périodes précédentes de l'équipe. Couper tous les investissements au dernier tour ne rapporte donc rien. Cette règle est **annoncée dès le début**.
- L'indice est distinct de la note académique (`03-objectifs-pedagogiques.md` §6).

### 4.7 Précisions de lecture (incrément E7)

Choix d'implémentation qui complètent les équations ci-dessus (journal D25).

**Grand livre.**
- Prêt : l'octroi débite le compte courant du groupe et crédite le compte de prêts (dette) ; un remboursement fait l'inverse. Ni l'un ni l'autre ne touche la contribution ; seuls les intérêts sont une charge.
- L'initiative « réussite client » (coût par siège du plan) est passée en **coût de service** de la marque, conformément à §4.2 ; elle reste couverte par le budget.
- Le compte de résultat est aussi agrégé **par marché** (somme des lignes des marques du marché).
- Le dépassement dû à la seule force commerciale reste en charge de force commerciale ; il est signalé au rapport, sans reclassement en éléments exceptionnels (la contribution nette est la même).

**Prêts (actions de console).** Une action `{type: pret, entreprise, montant (€), taux, duree}` d'une période accorde le prêt au début de cette période. L'échéancier est calculé à l'octroi, en centimes : intérêts r^p · K en P, puis n annuités constantes ; le dernier principal solde exactement le capital. Budget de la période = budget publié en fin de période précédente + principal accordé − principal dû, sans descendre sous zéro.

**Indice.**
- **Entreprise de référence** : celle dont les quatre composantes valent 1 (contribution moyenne égale à CN^ref, part en valeur égale à 1 / nombre d'entreprises, CA sur la trajectoire de référence, moitié du CA renouvelé) ; son indice vaut 1 000 par construction.
- **CN^ref** : valeur du registre si elle est fixée ; sinon, contribution implicite du budget initial moyen, CN^ref = B_1 / β_B (dans le scénario de test : 15 M€ / 0,2 = 75 M€), indexée sur l'indice des prix de la période.
- **R1** : contribution nette cumulée depuis t = 1, divisée par t, rapportée à CN^ref indexé.
- **R2** : ventes au prix client p_b (1 − δ_c), avant la marge des partenaires, tous marchés confondus.
- **R3** : CA_{f,0} est le chiffre d'affaires de l'équilibre de la période 0 (ventes initiales × prix nets).
- **R4** : marques lancées ou modifiées en cours de partie (période ≥ 1) depuis moins de 3 périodes ; les marques initiales ne comptent pas.
- **Règle de fin de partie** : `indice_final` recalcule R1 pour la dernière période en remplaçant, dans sa contribution, la publicité (média et recherche), la force commerciale et la R&D par leur **moyenne simple** sur les périodes précédentes (au plus 3). La moyenne n'est pas corrigée de l'inflation, comme dans la formule.

**Sorties.** Le rapport Markdown publie le compte de résultat de la division et l'indice de chaque période, puis l'indice final. Le classeur `rapports.xlsx` (vue console) contient l'indice et ses composantes, les comptes de résultat par marque, marché et division, les marques, les échéanciers de prêts, les coupes et écrêtages, et le grand livre.

## 5. Paramètres

| Paramètre | Sens | Classe | Valeur indicative |
|---|---|---|---|
| β_B | part de la contribution allouée en budget | S (repris de Markstrat) | 20 % |
| B^min, B^max | plancher et plafond | S | même ordre de grandeur que Markstrat : 10 à 20 M€ indexés |
| Ordre des coupes | — | S | §4.4 |
| r^p, n | prêts | console | — |
| w_c, R_min, R_max, g^ref, CN^ref | indice | S (paramétrable) | §4.6 |
| Horizon de renouvellement | — | S | 3 périodes |

## 6. Interactions et ordre d'exécution

Position : **étape 11** (ordre canonique : `05-graphe-causal.md` §2), après le règlement de M07 et l'achèvement des projets de M06. Le coût des études est connu dès les commandes (décisions) : M08 n'attend pas les résultats de M09, qui s'exécute après lui. M08 ne modifie aucune variable de marché : il **enregistre**, **agrège** et calcule le **budget de t+1** et l'**indice**.

Les coupes automatiques (§4.4) sont appliquées **avant** la simulation (étape 0 de la clôture), sur les décisions, afin que le marché soit simulé avec les montants réellement dépensés.

## 7. Risques d'exploitation et garde-fous

| Exploit potentiel | Garde-fou |
|---|---|
| Sacrifier tous les investissements au dernier tour | Règle de fin de partie |
| Spirale de crise (mauvais résultat → petit budget → pire résultat) | Plancher B^min ; prêts ; coach |
| Prix cassés pour gonfler part de marché et croissance | R1 pèse 45 % ; marge réduite ; bornes R_max |
| Gonfler R4 par des modifications cosmétiques | Une modification exige un projet R&D achevé (coût, délai) ; R4 borné |
| Investir massivement en GPU hors budget | Plafond d'investissement (M07) ; amortissement et charge de capital dans CN |
| Soumettre en dépassement en espérant que le moteur coupe ailleurs | Ordre de coupe publié et déterministe |

## 8. Tests

- **Partie double** : à chaque écriture, débits = crédits ; à chaque période, Σ produits − Σ charges = CN.
- **Cohérence** : Σ_b CA_b = Σ des écritures de produits ; parc : brut − amortissements cumulés = Σ des VNC (M07) ; prêts : capital restant dû ≥ 0, et la somme des principaux remboursés égale K.
- **Pas de double comptage** : chaque euro de décision apparaît dans exactement un compte de charge (test par traçage des identifiants de décision).
- **Budget** : B_{t+1} ∈ [B^min, B^max] (hors prêts) ; le non-dépensé n'est pas reporté.
- **Coupes** : en dépassement, l'ordre §4.4 est respecté et le total final est ≤ budget (sauf force commerciale journalisée).
- **Indice** : vaut 1 000 pour l'entreprise de référence en t = 0 ; monotone croissant dans chaque composante ; la règle de fin de partie neutralise une coupe des investissements au dernier tour.
- **Inflation** : les montants nominaux augmentent avec l'indice des prix ; les rapports en euros constants sont cohérents.
- **Déterminisme** : aucun aléa dans M08.

## 9. Visibilité

| Élément | Visible ? |
|---|---|
| Compte de résultat complet (marque, marché, division), budget, échéancier des prêts | Rapport privé de l'entreprise |
| Grand livre, comptes internes, VNC du parc | Console enseignant (et export) |
| Indice de chaque entreprise, CA et contribution nette de chaque entreprise | Public (tableau de bord de l'industrie), comme dans Markstrat |
| Formule et pondérations de l'indice, règle de fin de partie | Public dès le début |
| Détail des coûts des concurrents (production, marketing, R&D) | Étude benchmark |

## Références

- Larréché, J.-C., & Gatignon, H. *Markstrat Participant Handbook* (édition Digital 2023), chap. III §12 et IV §2 (compte de résultat, budget, prêts, indice).
- Stewart, G. B. (1991). *The Quest for Value*. HarperBusiness, sur l'EVA et la charge de capital.
- Kaplan, R. S., & Norton, D. P. (1996). *The Balanced Scorecard*. Harvard Business School Press, sur le pilotage multi-critères.
