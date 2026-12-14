"""M08 : finance, budget, prêts et indice (fiche M08 §8, critère d'acceptation de l'incrément E7 :
contribution nette cohérente au centime, budget suivant correct, indice calculé)."""

import copy

import pytest
from openpyxl import load_workbook

from acastrat.engine import grand_livre as gl
from acastrat.engine import pipeline
from acastrat.engine.modules import m07_capacite as m7
from acastrat.engine.modules import m08_finance as m8
from acastrat.outils.cli import main

from .conftest import SCENARIO_TEST

PRET = {"type": "pret", "entreprise": "F2", "montant": 6_000_000, "taux": 0.08, "duree": 3}


@pytest.fixture(scope="module")
def partie(scenario, registre):
    return pipeline.simuler_partie(scenario, registre, 1, 5, actions_console={2: [PRET]})


def _decisions(scenario, modifier, periodes):
    sortie = {}
    for t in periodes:
        d = {f: copy.deepcopy(dict(scenario.decisions_initiales[f])) for f in scenario.ids_entreprises()}
        modifier(d, t)
        sortie[t] = d
    return sortie


# ----------------------------------------------------------------------------------------
# Comptes
# ----------------------------------------------------------------------------------------
def test_contribution_nette_au_centime(partie):
    """Σ produits − Σ charges du grand livre = CN, par entreprise et par période ; Σ CA_b = produits."""
    for e in partie[1:]:
        gl.verifier_equilibre(e.ecritures)
        fin = e.sous_etat("finance")
        for f, cn in fin.contribution_nette.items():
            propres = [x for x in e.ecritures if x.entreprise == f]
            produits = sum(x.montant for x in propres if x.credit == gl.CA)
            charges = sum(x.montant for x in propres if x.debit.startswith("charge:"))
            assert produits - charges == cn
            cr = fin.comptes[f]
            assert sum(l["chiffre_affaires"] for l in cr.par_marque.values()) == produits == fin.chiffre_affaires[f]
            assert sum(l["chiffre_affaires"] for l in cr.par_marche.values()) == produits
            assert sum(l["contribution_apres_marketing"] for l in cr.par_marche.values()) == cr.division["contribution_apres_marketing"]


def test_pas_de_double_comptage(partie):
    """Chaque euro engagé (après coupes) apparaît dans exactement une écriture de charge."""
    for e in partie[1:]:
        for f, d in e.decisions_appliquees.items():
            engage = sum(l.montant for l in d.engagements)
            passe = sum(x.montant for x in e.ecritures if x.entreprise == f and x.module == "M08" and x.debit.startswith("charge:")
                        and x.debit != gl.INTERETS)
            assert engage == passe


def test_parc_valeur_nette(registre, partie):
    """Valeur initiale + investissements − amortissements = Σ des VNC des lots (fin de période)."""
    lots0 = partie[0].sous_etat("capacite").parc
    for e in partie[1:]:
        for f in lots0:
            solde = sum(l["valeur"] for l in lots0[f])
            for x in (x for etat in partie[1 : e.periode + 1] for x in etat.ecritures if x.entreprise == f):
                solde += x.montant if x.debit == gl.PARC else -x.montant if x.credit == gl.PARC else 0
            vnc = sum(
                m7.valeur_nette_debut(registre, l, e.periode + 1) if e.periode + 1 <= l["periode_achat"] + 3 else 0
                for l in e.sous_etat("capacite").parc[f]
            )
            assert solde == vnc >= 0


def test_budget_suivant_borne(registre, partie):
    for e in partie[1:]:
        fin, env = e.sous_etat("finance"), e.sous_etat("env")
        for f, b in fin.budget_suivant.items():
            bas = round(registre.valeur("m08.budget_min") * 100 * env.ipc_suivant)
            haut = round(registre.valeur("m08.budget_max") * 100 * env.ipc_suivant)
            assert b == min(max(round(0.2 * fin.contribution_nette[f]), bas), haut)


def test_reussite_client_en_cout_de_service(scenario, registre):
    def initiative(d, t):
        d["F1"]["initiatives"] = [{"type": "reussite_client", "marque": "F1-D-01"}]

    e1 = pipeline.simuler_partie(scenario, registre, 1, 1, _decisions(scenario, initiative, [1]))[1]
    lignes = [x for x in e1.ecritures if x.entreprise == "F1" and x.libelle.startswith("initiative")]
    assert [(x.debit, x.marque) for x in lignes] == [(gl.COUT_SERVICE, "F1-D-01")]
    assert lignes[0].montant == round(2 * 1.02 * 100) * 600_000  # 2 € par siège du plan, indexé


# ----------------------------------------------------------------------------------------
# Prêts (§4.5)
# ----------------------------------------------------------------------------------------
@pytest.mark.parametrize("taux", [0.0, 0.05, 0.12])
def test_echeancier(taux):
    k = 10_000_000_00
    lignes = m8.echeancier(k, taux, 4, 3)
    assert [l["periode"] for l in lignes] == [3, 4, 5, 6, 7]
    assert sum(l["principal"] for l in lignes) == k
    assert lignes[0] == {"periode": 3, "interets": round(k * taux), "principal": 0}
    annuites = [l["interets"] + l["principal"] for l in lignes[1:]]
    assert max(annuites) - min(annuites) <= 2  # annuité constante, au centime près
    restant = k
    for l in lignes[1:]:
        assert l["interets"] == round(restant * taux)
        restant -= l["principal"]
        assert restant >= 0


def test_pret_budget_interets_et_remboursement(registre, partie):
    k = 6_000_000 * 100
    lignes = m8.echeancier(k, 0.08, 3, 2)
    publie = {e.periode: e.sous_etat("finance").budget_suivant["F2"] for e in partie}
    for e in partie[1:]:
        t, fin = e.periode, e.sous_etat("finance")
        due = next((l for l in lignes if l["periode"] == t), {"interets": 0, "principal": 0})
        attendu = publie[t - 1] + (k if t == 2 else 0) - due["principal"]
        assert e.validations["F2"].budget == fin.budget_courant["F2"] == attendu
        assert fin.comptes["F2"].division["interets"] == due["interets"]
        prets = [x for x in e.ecritures if x.entreprise == "F2" and gl.PRETS in (x.debit, x.credit)]
        assert sum(x.montant if x.credit == gl.PRETS else -x.montant for x in prets) == (k if t == 2 else 0) - due["principal"]
        assert all(fin.indice)  # l'indice est publié à chaque période
    p = partie[-1].sous_etat("finance").prets[0]
    assert m8.capital_restant(p, 5) == 0 and m8.capital_restant(p, 3) > 0


def test_pret_invalide(scenario, registre):
    from acastrat.engine.erreurs import ErreurDecision

    for mauvais in ({"entreprise": "F9"}, {"montant": -1}, {"taux": 1.5}, {"duree": 0}):
        with pytest.raises(ErreurDecision):
            pipeline.simuler_partie(scenario, registre, 1, 1, actions_console={1: [dict(PRET, **mauvais)]})


# ----------------------------------------------------------------------------------------
# Indice (§4.6)
# ----------------------------------------------------------------------------------------
UN = dict.fromkeys(m8.COMPOSANTES, 1.0)


def test_indice_de_l_entreprise_de_reference(registre):
    assert m8.indice(registre, UN)[0] == pytest.approx(1000.0)


@pytest.mark.parametrize("composante", m8.COMPOSANTES)
def test_indice_monotone_et_borne(registre, composante):
    valeurs = [m8.indice(registre, dict(UN, **{composante: r}))[0] for r in (-2.0, -0.5, 0.0, 1.0, 2.0, 3.0, 9.0)]
    assert valeurs == sorted(valeurs)
    assert valeurs[0] == valeurs[1] and valeurs[-1] == valeurs[-2]  # bornes R_min et R_max


def test_composantes(registre, scenario, partie):
    e = partie[3]
    fin = e.sous_etat("finance")
    cn_ref = round(15_000_000 / 0.2 * 100 * e.sous_etat("env").ipc)
    total = sum(fin.ventes_valeur.values())
    for f in fin.indice:
        r = fin.composantes_indice[f]
        assert r["contribution"] == pytest.approx(min(max(fin.cn_cumulee[f] / 3 / cn_ref, -0.5), 3), rel=1e-6)
        assert r["part_valeur"] == pytest.approx(4 * fin.ventes_valeur[f] / total)
        assert r["croissance"] == pytest.approx(fin.chiffre_affaires[f] / (fin.ca_reference[f] * 1.05**3))
        assert r["renouvellement"] == 0.0
        assert fin.cn_cumulee[f] == sum(x.sous_etat("finance").contribution_nette[f] for x in partie[1:4])
    # en moyenne, les entreprises du scénario de test sont proches de l'entreprise de référence
    assert 800 < sum(fin.indice.values()) / len(fin.indice) < 1300


def test_renouvellement(scenario, registre):
    from .test_m06_rd import budget_requis, nouveau_projet

    etat0 = pipeline.etat_initial(scenario, registre, pipeline.Graines(1))

    def modifier(d, t):
        if t == 1:
            d["F1"]["rd"] = [nouveau_projet(budget_requis(registre, etat0) / 100 + 1)]
        if t == 2:
            d["F1"]["portefeuille"] = [{"marque": "F1-D-01", "action": "modifier", "projet": "F1-PD-003"}]

    etats = pipeline.simuler_partie(scenario, registre, 1, 5, _decisions(scenario, modifier, [1, 2]))
    r4 = [e.sous_etat("finance").composantes_indice["F1"]["renouvellement"] for e in etats[1:]]
    ca = etats[2].sous_etat("finance").comptes["F1"]
    attendu = ca.par_marque["F1-D-01"]["chiffre_affaires"] / ca.division["chiffre_affaires"] / 0.5
    assert attendu > 0
    assert r4[0] == 0.0 and r4[1] == pytest.approx(attendu)
    assert r4[2] > 0 and r4[3] > 0 and r4[4] == 0.0  # renouvelée pendant 3 périodes (2, 3, 4)


def test_regle_de_fin_de_partie(scenario, registre):
    """Couper la R&D (effet différé) au dernier tour gonfle l'indice brut, mais pas l'indice final."""
    from .test_m06_rd import budget_requis, nouveau_projet

    rupture = {"raisonnement": 10, "ton": 1, "prudence": 10, "memoire": 1000, "securite": 10}
    etat0 = pipeline.etat_initial(scenario, registre, pipeline.Graines(1))
    assert 5 * 200_000 * 100 < 0.9 * budget_requis(registre, etat0, x=rupture)  # le projet reste inachevé

    def recherche(coupe_finale):
        def modifier(d, t):
            if t == 1:
                d["F1"]["rd"] = [nouveau_projet(200_000, nom="Rupture", x=rupture)]
            elif t < 5 or not coupe_finale:
                d["F1"]["rd"] = [{"projet": "F1-PD-003", "budget": 200_000}]
        return pipeline.simuler_partie(scenario, registre, 1, 5, _decisions(scenario, modifier, range(1, 6)))

    ref, coupee = recherche(False), recherche(True)
    assert coupee[-1].sous_etat("finance").indice["F1"] > ref[-1].sous_etat("finance").indice["F1"]
    final_ref = m8.indice_final(registre, scenario, ref)["F1"]
    final_coupe = m8.indice_final(registre, scenario, coupee)["F1"]
    # la R&D coupée est réintégrée au centime près (la moyenne simple de la fiche ignore l'inflation,
    # d'où un petit ajustement même sans coupe, identique dans les deux parties)
    assert final_coupe["ajustement_contribution"] - final_ref["ajustement_contribution"] == -200_000 * 100
    assert final_coupe["indice"] == pytest.approx(final_ref["indice"])
    # les autres entreprises ne sont pas concernées
    assert m8.indice_final(registre, scenario, coupee)["F2"] == m8.indice_final(registre, scenario, ref)["F2"]


# ----------------------------------------------------------------------------------------
# Sorties : rapport, classeur, console
# ----------------------------------------------------------------------------------------
def test_export_excel_et_console(tmp_path, capsys):
    dec = tmp_path / "decisions" / "periode-2"
    dec.mkdir(parents=True)
    (dec / "console.yaml").write_text("- {type: pret, entreprise: F2, montant: 6000000, taux: 0.08, duree: 3}\n", encoding="utf-8")
    sortie = tmp_path / "s"
    assert main(["simuler", "--scenario", str(SCENARIO_TEST), "--periodes", "3", "--graine", "1",
                 "--decisions", str(tmp_path / "decisions"), "--sortie", str(sortie)]) == 0
    classeur = load_workbook(sortie / "rapports.xlsx", read_only=True)
    assert classeur.sheetnames == ["Indice", "Compte de résultat", "Marques", "Prêts", "Coupes et écrêtages", "Grand livre"]
    lignes = list(classeur["Indice"].iter_rows(min_row=2, values_only=True))
    assert len([l for l in lignes if isinstance(l[0], int)]) == 3 * 4 and any(str(l[0]).startswith("final") for l in lignes)
    prets = list(classeur["Prêts"].iter_rows(min_row=2, values_only=True))
    assert len(prets) == 4 and sum(l[7] for l in prets) == pytest.approx(6_000_000)
    rapport = (sortie / "rapport.md").read_text(encoding="utf-8")
    assert "## Indice final" in rapport and "Intérêts" in rapport and "R4 Renouvellement" in rapport
    capsys.readouterr()
    assert main(["rejouer", "--manifeste", str(sortie)]) == 0
    assert "identique" in capsys.readouterr().out
