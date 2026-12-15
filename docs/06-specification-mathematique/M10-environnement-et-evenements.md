# M10 — Environnement, évolution des besoins et événements

> Statut : **v0.2** (2026-12-15) : précisions de lecture de l'incrément E10 en §10 (journal D28, à valider).
> Décisions amont : journal Q10 (rythme rapide mais borné), Q12 (événements annoncés + console, préavis d'au moins un tour pour les chocs structurels), Q24 (euro) ; GDD §2 et §9.
> Équivalent Markstrat : inflation et PNB stables, contrôle des prix possible, dérive graduelle des points idéaux (influencée aussi par les actions des concurrents), taxe carbone annoncée 1 à 2 ans à l'avance.

## 1. Intention pédagogique

Objectifs servis : **A3** (anticiper la dérive des besoins), **F1** (anticiper une réglementation), **F2** (intégrer inflation, conjoncture, alternatives gratuites, progrès technique), **D2** (obsolescence du parc), **C1** (prix de référence : les baisses de prix ont un coût durable).

Le mécanisme doit garantir que **l'environnement change, mais de façon lisible** : tout changement structurel est annoncé ou détectable dans les études, de sorte qu'une équipe attentive peut l'anticiper. Le hasard n'est pas une excuse disponible.

## 2. Comportement observable attendu

- L'inflation et la croissance suivent une trajectoire publiée chaque période dans les actualités, avec une prévision pour la période suivante.
- Les coûts (médias, commerciaux, études, R&D) sont **indexés sur l'inflation**. Les prix du calcul **baissent** (progrès technique), par paliers lors des nouvelles générations de GPU.
- Les besoins des segments **dérivent régulièrement**, visibles dans les tableaux d'évolution des études. Les grandes marques et les grandes campagnes « éduquent » un peu le marché.
- Les prix attendus par les clients suivent l'inflation **et** s'ajustent aux prix pratiqués : une guerre des prix fait durablement baisser le prix de référence.
- Les événements structurels (réglementation, génération de GPU, montée du gratuit, choc conjoncturel) sont **annoncés au moins une période à l'avance**, avec leurs paramètres.

## 3. Variables d'environnement (trajectoires de scénario)

| Variable | Sens | Utilisée par |
|---|---|---|
| π_t | inflation | indexation (§4.1) |
| IPC_t = Π (1 + π) | indice des prix | M03, M04, M06, M08, M09, M01 (prix idéaux) |
| y_t | croissance du PIB | M05 |
| r^grp_t | coût du capital du groupe | M07 |
| c^res_t, prix_parc_t, opex_g | prix du calcul (cloud, parc, exploitation) | M07 |
| Φ_t | qualité des alternatives gratuites | M05 |
| z̄_{s,k,t}, p̂_{s,t}, ω̄_{s,k,t} | idéaux, prix idéaux et importances des segments | M01, M02 |
| Règles réglementaires actives (seuil, périmètre, sanction) | — | M06 (statut de conformité), M01 (exclusion), M08 (amende) |

## 4. Équations

### 4.1 Indexation

Tout montant de scénario « indexé » X (coût d'un ETP, coût par millier d'expositions, prix des études, budget de base R&D, plancher et plafond de budget, prix de l'étude de faisabilité…) suit :

```
X_t = X_0 · IPC_t / IPC_0
```

Les prix du calcul ne sont **pas** indexés : ils suivent leur propre trajectoire technologique (§4.4). Les rapports présentent les montants en euros courants, avec une option en euros constants.

### 4.2 Dérive des besoins (points idéaux et importances)

```
z̄_{s,k,t} = clip( z̄_{s,k,t−1} + v_{s,k,t} + Ψ_{s,k,t} + e^evt_{s,k,t} ,  1 , 7 )
```

- v_{s,k,t} est la **tendance de scénario**, régulière (par exemple : la profondeur de raisonnement attendue monte de +0,3 point par an chez les Étudiants). Elle est volontairement plus rapide que dans Markstrat (Q10), mais constante par morceaux et documentée dans les notes du scénario.
- **Influence des acteurs du marché** Ψ (« le marché s'éduque ») :

```
Ψ_{s,k,t} = clip( υ · Σ_b w_{b,s,t−1} · ( q_{b,k,t−1} − z̄_{s,k,t−1} ) ,  −Ψ^max , +Ψ^max )
w_{b,s,t−1} ∝ part de marché de b dans s × pression publicitaire de b sur s (normalisé, Σ_b w = 1)
```

  avec υ ≈ 0,03 et Ψ^max ≈ 0,1 point par an. Un leader très présent tire légèrement les attentes vers sa position. C'est un avantage réel mais **borné**, qui ne peut pas créer de boucle explosive : cap par période, retard d'une période (T6).
- e^evt : effet ponctuel d'un événement (par exemple un incident de sécurité sectoriel).
- Les **importances moyennes** ω̄_{s,k,t} suivent des trajectoires de scénario (par exemple, la sécurité devient plus importante pour les PME) et les effets d'événements. Elles sont renormalisées pour conserver la somme des importances du segment.
- Les écarts individuels des archétypes (M01) restent fixes : seule la moyenne du segment bouge.

### 4.3 Prix de référence (prix idéaux)

```
ln p̂_{s,t} = ln p̂_{s,t−1} + ζ_π · ln(1 + π_t) + d_s + α_ref · ( ln p̄_{s,t−1} − ln p̂_{s,t−1} )
```

- ζ_π ≈ 0,8 est la transmission partielle de l'inflation.
- d_s est la pression de scénario sur les prix (négative pour les segments sensibles au prix, comme dans Markstrat).
- p̄_{s,t−1} est le **prix effectif moyen payé** par le segment l'an passé. Les clients ajustent leur prix de référence aux prix observés (Kalyanaram & Winer 1995) : une baisse de prix générale fait baisser p̂, ce qui rend les remontées de prix pénalisantes (aversion à la perte, M01).
- α_ref ≈ 0,3. La variation annuelle de p̂ est bornée à ±15 %.

### 4.4 Prix du calcul et générations de GPU

```
c^res_t = c^res_{t−1} · (1 − g_c) · (1 − φ_gen · 1[génération en t])
prix_parc_t = prix_parc_{t−1} · (1 − g_c) · (1 − φ_gen · 1[génération en t])
opex : fixé par génération ; un lot garde l'opex de sa génération (M07)
```

g_c ≈ 5 à 10 % par an de baisse tendancielle ; φ_gen ≈ 30 à 40 % lors d'une génération (annoncée au moins une période avant).

### 4.5 Réglementation

Un événement réglementaire définit :
- l'**attribut** (sécurité des données pour Dialoq, conformité pour Codeq) ;
- le **seuil** θ (valeur physique) ;
- la **date d'annonce** t_a et la **date d'effet** t_e (par défaut t_a + 2, au minimum t_a + 1) ;
- le **périmètre** (segments concernés : par défaut PME et Grands comptes ; Équipes d'entreprise) ;
- la **sanction**, au choix du scénario :
  - (a) **exclusion** : à partir de t_e, une marque non conforme n'est plus achetable dans les segments du périmètre (elle sort de l'ensemble de considération, M01). C'est la valeur par défaut, car un client entreprise ne peut pas acheter un produit non conforme ;
  - (b) **amende** proportionnelle au chiffre d'affaires réalisé dans le périmètre, imputée en éléments exceptionnels (M08), à l'image de la taxe carbone de Markstrat.

La seule mise en conformité possible est une **modification** de la marque avec un projet atteignant le seuil (M06 §4.7).

### 4.6 Catalogue d'événements

| Code | Événement | Paramètres | Modules affectés | Préavis minimal |
|---|---|---|---|---|
| EV-REG | Réglementation sécurité / conformité | attribut, θ, t_e, périmètre, sanction | M01, M06, M08 | 1 période (par défaut 2) |
| EV-GPU | Nouvelle génération de GPU | φ_gen, nouvel opex | M07 | 1 période |
| EV-FREE | Montée des alternatives gratuites | saut de Φ, segments | M05 | 1 période |
| EV-MACRO | Récession ou reprise | trajectoire de y_t sur 1 à 3 périodes | M05 | 1 période (publiée comme « prévision des économistes », avec une fourchette) |
| EV-INCIDENT | Incident de sécurité sectoriel (aucune marque nommée) | hausse de ω̄ et de z̄ sécurité / prudence | M01 | 0 (effet immédiat **borné** : ≤ 0,3 point d'idéal, ≤ 10 % d'importance) |
| EV-COST | Hausse des coûts médias ou salariaux | ±% sur des postes indexés | M03, M04 | 0 si ≤ 5 % ; sinon 1 période |
| EV-PRIX | Contrôle des prix (inflation au-dessus d'un seuil) | hausse maximale autorisée | M04 | 1 période |
| EV-CODEQ | Accélérateur d'adoption Codeq (salon, effet de mode) | hausse de p_s ou x_0 | M05 | 0 (effet favorable à tous) |

Règles :
- **Pas d'événement aléatoire** dans le mode par défaut (Q12). Un mode « chocs surprise » pourra exister en V2, désactivé par défaut.
- Aucun événement ne cible une entreprise ou une marque nommément.
- Les effets de tout événement sont **bornés** par des plafonds de paramètres, vérifiés à la saisie.

### 4.7 Déclenchement depuis la console enseignant

- L'enseignant choisit un événement du catalogue, ses paramètres (dans les bornes) et sa date d'effet.
- Le serveur **refuse** une date d'effet qui ne respecte pas le préavis minimal.
- L'annonce apparaît dans les actualités du marché de la période suivante (ou de la période courante si le tour est encore ouvert, avec notification à toutes les équipes).
- Tout événement est **journalisé** et versionné avec la partie (sauvegarde, rejeu, contrefactuel : « que se serait-il passé sans la réglementation ? »).

## 5. Paramètres

| Paramètre | Sens | Classe | Valeur indicative |
|---|---|---|---|
| π_t, y_t, r^grp_t | macroéconomie | S | ≈ 2 %, ≈ 3 %, 8 à 10 % |
| v_{s,k,t} | tendances des besoins | S | ≤ 0,4 point / an |
| υ, Ψ^max | influence des acteurs sur les besoins | E | 0,03 ; 0,1 |
| ζ_π, d_s, α_ref | prix de référence | L (forme : Kalyanaram & Winer) / E | 0,8 ; scénario ; 0,3 |
| g_c, φ_gen | progrès du calcul | S | 5 à 10 % ; 30 à 40 % |
| Bornes des événements | — | E | §4.6 |

## 6. Interactions et ordre d'exécution

Position : **étape 1** de chaque période (ordre canonique : `05-graphe-causal.md` §2). M10 lit l'état de t−1 (parts, prix payés, perceptions, pressions publicitaires) et les événements programmés. Il produit l'environnement de t, avant toute autre fiche. Il n'utilise aucune sortie de la période courante (T6).

## 7. Risques d'exploitation et garde-fous

| Risque | Garde-fou |
|---|---|
| Un leader « déplace » le marché vers lui sans fin | Ψ plafonné, faible, retardé |
| Guerre des prix qui fait s'effondrer le prix de référence | Variation de p̂ bornée à ±15 % par an ; anti-dumping (M04) |
| Événement perçu comme injuste | Préavis obligatoire ; aucun ciblage nominatif ; bornes ; journalisation |
| Enseignant qui casse l'équilibre par mégarde | Bornes à la saisie ; rejeu contrefactuel possible ; annulation avant clôture |

## 8. Tests

- **Indexation** : un montant indexé suit exactement l'IPC ; les prix du calcul ne le suivent pas.
- **Bornes** : z̄ ∈ [1,7] ; |Ψ| ≤ Ψ^max ; |Δ ln p̂| ≤ ln 1,15.
- **Prix de référence** : une baisse générale de 20 % des prix fait baisser p̂ la période suivante, dans la limite de la borne.
- **Réglementation** : avant t_e, aucun effet ; à partir de t_e, une marque non conforme a une demande nulle dans le périmètre (option a) ou paie l'amende attendue (option b) ; une marque conforme n'est pas affectée.
- **Génération GPU** : les prix du calcul chutent de φ_gen à la date annoncée.
- **Préavis** : la console refuse un événement structurel sans préavis.
- **Déterminisme** : aucun aléa dans M10 (mode par défaut).

## 9. Visibilité

| Élément | Visible ? |
|---|---|
| Inflation, PIB, prévision à 1 an, prix du calcul de la période suivante, coûts indexés | Public (actualités du marché) |
| Événements annoncés et leurs paramètres (seuil, date, périmètre, sanction) | Public |
| Tendances des besoins | Indirectement : tableaux d'évolution des études (E5, E6) |
| Prix de référence | Indirectement : analyse conjointe, prix moyens publics, coach |
| Paramètres internes (v, υ, α_ref…) | **Non** (console enseignant) |


## 10. Précisions de lecture (incrément E10)

Choix d'implémentation qui complètent la fiche (journal D28, à valider).

**Événements.** Un événement vient du scénario (`m10.evenements_programmes`, contrôlé au chargement) ou de la console (action `{type: evenement, code, …}` de la période). Il est normalisé (identifiant `EV{t}-S{i}` ou `EV{t}-C{i}`, libellé, période d'annonce, période d'effet, paramètres) et contrôlé : code connu, clés admises, bornes, préavis. Un préavis insuffisant est refusé avec un message (« préavis insuffisant »). Les événements annoncés sont rangés dans la liste **publique** `env.evenements` ; leurs effets en sont tous dérivés par des fonctions pures (croissance du PIB, multiplicateurs de coûts, saut du gratuit, hausse de prix maximale, accélérateur Codeq, générations de GPU, réglementations). Le rejeu d'une période est donc exact. Une annonce de la console à la période t est prise en compte dès le contrôle des décisions de t (contrôle des prix, coûts de la force commerciale).

| Code | Préavis minimal | Effet par défaut | Paramètres |
|---|---|---|---|
| EV-REG | 1 tour | annonce + 2 | marché, attribut réglementé, seuil, segments du périmètre, sanction exclusion ou amende (taux 5 à 30 %) |
| EV-GPU | 1 | annonce + 1 | saut du prix du calcul (bornes de `m10.saut_generation_gpu`) |
| EV-FREE | 1 | annonce + 1 | saut de l'attrait du gratuit (≤ 0,15), segments |
| EV-MACRO | 1 | annonce + 1 | croissances du PIB prévues (1 à 3 périodes, bornes de `m10.croissance_pib`) |
| EV-INCIDENT | 0 | annonce | marché, attributs (réglementés et prudence), saut d'idéal (≤ 0,3), hausse d'importance (≤ 10 %), segments |
| EV-COST | 0 si ≤ 5 %, sinon 1 | annonce + préavis | catégorie (médias, force commerciale), variation (±20 %) |
| EV-PRIX | 1 | annonce + 1 | hausse maximale, durée (≤ 3), marchés |
| EV-CODEQ | 0 | annonce | hausse de l'éveil spontané (≤ +100 %), pendant la seule période d'effet |

**Dérive des besoins.** z̄_{s,k,t} = clip(z̄_{s,k,t−1} + v_{s,k} + Ψ_{s,k,t} + saut d'incident, 1, 7). Tendances v du scénario (`m10.tendances_ideaux`, |v| ≤ `m10.derive_ideaux_max`). Ψ pondère chaque marque par sa part du segment × sa pression publicitaire (adstock total) en t − 1, et porte sur l'écart entre ses **perceptions** et l'idéal ; |Ψ| ≤ Ψ^max. Importances : tendance (`m10.tendances_importances`), hausse multiplicative d'un incident, puis renormalisation à leur somme précédente.

**Réglementation.** Une marque sous le seuil d'une réglementation en vigueur est **exclue** du périmètre par une couverture nulle dans ses segments (sanction « exclusion »), ou paie une **amende** égale au taux × son CA réalisé dans le périmètre, imputée en charges exceptionnelles (sanction « amende »). La liste publique des marques non conformes est tenue par M06 (§4.7).

**Mesures (scénario de test).** Une génération de GPU annoncée au tour 1 pour le tour 3 baisse le prix du calcul de 35 % au tour 3 exactement ; une prévision conjoncturelle de −3 points réduit davantage le potentiel des PME et des grands comptes que celui du grand public ; une réglementation « sécurité ≥ 6 » annule au tour d'effet les ventes des marques non conformes auprès des PME et des grands comptes, sans toucher les autres segments ni les marques conformes.

## Références

- Kalyanaram, G., & Winer, R. S. (1995). Empirical generalizations from reference price research. *Marketing Science*, 14(3).
- Mazumdar, T., Raj, S. P., & Sinha, I. (2005). Reference price research: review and propositions. *Journal of Marketing*, 69(4).
- Larréché, J.-C., & Gatignon, H. *Markstrat Participant Handbook* (édition Digital 2023), chap. II §8 et VI §2 (environnement économique, évolution des points idéaux), et la taxe carbone du marché émergent.
