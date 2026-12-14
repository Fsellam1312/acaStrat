"""Grand livre interne en partie double (M08 §4.1).

Montants en centimes entiers. Le compte de résultat est **dérivé** du grand livre
et n'est jamais calculé séparément.
"""

from __future__ import annotations

import dataclasses
from collections import defaultdict
from collections.abc import Iterable, Mapping

from .erreurs import ErreurComptable
from .etat.sous_etats import CompteResultat, figer
from .etat.visibilite import PRIVE, champ

GROUPE = "groupe:compte_courant"
PARC = "actif:parc_gpu"
PRETS = "dette:prets_groupe"

# Produits
CA = "produit:chiffre_affaires"

# Charges rattachées à une marque
COUT_SERVICE = "charge:cout_service"
PUBLICITE_MEDIA = "charge:publicite_media"
RECHERCHE_PUB = "charge:recherche_publicitaire"
FORCE_COMMERCIALE = "charge:force_commerciale"
BUDGET_APP = "charge:budget_app"
BUDGET_DIRECT = "charge:budget_direct"
INITIATIVES = "charge:initiatives"

# Charges de la division
RECRUTEMENT = "charge:recrutement_licenciement"
ETUDES = "charge:etudes"
RD = "charge:rd"
CAPACITE_INUTILISEE = "charge:capacite_inutilisee"
INTERETS = "charge:interets"
EXCEPTIONNELS = "charge:exceptionnels"

CHARGES_MARKETING = (PUBLICITE_MEDIA, RECHERCHE_PUB, FORCE_COMMERCIALE, BUDGET_APP, BUDGET_DIRECT, INITIATIVES)
CHARGES_DIVISION = (RECRUTEMENT, ETUDES, RD, CAPACITE_INUTILISEE, INTERETS, EXCEPTIONNELS)
COMPTES = frozenset({GROUPE, PARC, PRETS, CA, COUT_SERVICE, *CHARGES_MARKETING, *CHARGES_DIVISION})
COMPTES_DE_MARQUE = frozenset({CA, COUT_SERVICE, *CHARGES_MARKETING})


@dataclasses.dataclass(frozen=True)
class Ecriture:
    periode: int = champ(PRIVE)
    entreprise: str = champ(PRIVE)
    debit: str = champ(PRIVE)
    credit: str = champ(PRIVE)
    montant: int = champ(PRIVE)  # centimes, > 0
    marque: str | None = champ(PRIVE)
    module: str = champ(PRIVE)
    libelle: str = champ(PRIVE)

    def __post_init__(self) -> None:
        if not isinstance(self.montant, int) or isinstance(self.montant, bool) or self.montant <= 0:
            raise ErreurComptable(f"montant d'écriture invalide : {self.montant!r}")
        if self.debit not in COMPTES or self.credit not in COMPTES or self.debit == self.credit:
            raise ErreurComptable(f"comptes invalides : {self.debit} / {self.credit}")
        rattache = {self.debit, self.credit} & COMPTES_DE_MARQUE
        if rattache and self.marque is None:
            raise ErreurComptable(f"une écriture sur {sorted(rattache)} doit désigner une marque")


def charge(periode: int, entreprise: str, compte: str, montant: int, module: str, libelle: str,
           marque: str | None = None) -> Ecriture | None:
    """Écriture de charge payée par le groupe. Renvoie None pour un montant nul."""
    if montant == 0:
        return None
    return Ecriture(periode, entreprise, compte, GROUPE, montant, marque, module, libelle)


def amortissement(periode: int, entreprise: str, compte: str, montant: int, module: str, libelle: str,
                  marque: str | None = None) -> Ecriture | None:
    """Charge d'amortissement du parc : la contrepartie réduit la valeur du parc (actif)."""
    if montant == 0:
        return None
    return Ecriture(periode, entreprise, compte, PARC, montant, marque, module, libelle)


def investissement(periode: int, entreprise: str, montant: int, module: str, libelle: str) -> Ecriture | None:
    """Achat de parc financé par le groupe, hors budget marketing (n'affecte pas la contribution)."""
    if montant == 0:
        return None
    return Ecriture(periode, entreprise, PARC, GROUPE, montant, None, module, libelle)


def produit(periode: int, entreprise: str, montant: int, module: str, libelle: str, marque: str) -> Ecriture | None:
    if montant == 0:
        return None
    return Ecriture(periode, entreprise, GROUPE, CA, montant, marque, module, libelle)


def soldes(ecritures: Iterable[Ecriture]) -> dict[tuple[str, str, str | None], int]:
    """Solde débiteur (débits − crédits) par (entreprise, compte, marque)."""
    s: dict[tuple[str, str, str | None], int] = defaultdict(int)
    for e in ecritures:
        s[(e.entreprise, e.debit, e.marque)] += e.montant
        s[(e.entreprise, e.credit, e.marque)] -= e.montant
    return dict(s)


def verifier_equilibre(ecritures: Iterable[Ecriture]) -> None:
    """Somme des soldes nulle pour chaque entreprise (invariant de la partie double)."""
    totaux: dict[str, int] = defaultdict(int)
    for (entreprise, _compte, _marque), solde in soldes(ecritures).items():
        totaux[entreprise] += solde
    for entreprise, total in totaux.items():
        if total != 0:
            raise ErreurComptable(f"grand livre déséquilibré pour {entreprise} : {total}")


def octroi_pret(periode: int, entreprise: str, montant: int, libelle: str) -> Ecriture | None:
    """Prêt du groupe : la dette envers le groupe augmente (crédit du compte de prêts)."""
    if montant == 0:
        return None
    return Ecriture(periode, entreprise, GROUPE, PRETS, montant, None, "M08", libelle)


def remboursement_pret(periode: int, entreprise: str, montant: int, libelle: str) -> Ecriture | None:
    if montant == 0:
        return None
    return Ecriture(periode, entreprise, PRETS, GROUPE, montant, None, "M08", libelle)


def compte_de_resultat(
    ecritures: Iterable[Ecriture], entreprise: str, marques: Iterable[str], marches: Mapping[str, str] | None = None,
) -> CompteResultat:
    """Compte de résultat d'une entreprise pour une période (M08 §4.2), par marque, par marché
    (`marches` : marque -> marché) et pour la division."""
    ecritures = [e for e in ecritures if e.entreprise == entreprise]
    s = soldes(ecritures)

    def solde(compte: str, marque: str | None) -> int:
        return s.get((entreprise, compte, marque), 0)

    def total(compte: str) -> int:
        return sum(v for (f, c, _m), v in s.items() if f == entreprise and c == compte)

    par_marque = {}
    for m in sorted(marques):
        ca = -solde(CA, m)
        cs = solde(COUT_SERVICE, m)
        mk = sum(solde(c, m) for c in CHARGES_MARKETING)
        par_marque[m] = {
            "chiffre_affaires": ca,
            "cout_service": cs,
            "contribution_avant_marketing": ca - cs,
            "marketing": mk,
            "contribution_apres_marketing": ca - cs - mk,
            **{c.split(":", 1)[1]: solde(c, m) for c in CHARGES_MARKETING},
        }
    capm_total = (-total(CA)) - total(COUT_SERVICE) - sum(total(c) for c in CHARGES_MARKETING)
    division = {
        "chiffre_affaires": -total(CA),
        "contribution_apres_marketing": capm_total,
        **{c.split(":", 1)[1]: total(c) for c in CHARGES_DIVISION},
    }
    division["contribution_nette"] = capm_total - sum(total(c) for c in CHARGES_DIVISION)
    par_marche: dict[str, dict[str, int]] = {}
    for m, lignes in par_marque.items():
        cumul = par_marche.setdefault((marches or {}).get(m, "?"), {})
        for cle, v in lignes.items():
            cumul[cle] = cumul.get(cle, 0) + v
    return CompteResultat(par_marque=figer(par_marque), division=figer(division), par_marche=figer(par_marche))
