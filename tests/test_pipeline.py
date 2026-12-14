"""Pipeline : déclarations, règles d'exécution, déterminisme, période 1 de bout en bout."""

import dataclasses

import pytest

from acastrat.engine import grand_livre as gl
from acastrat.engine import pipeline
from acastrat.engine.erreurs import ErreurPipeline
from acastrat.engine.etat import PROPRIETAIRES
from acastrat.engine.graines import Graines
from acastrat.engine.modules import DECLARATIONS, Sortie, verifier_declarations
from acastrat.engine.monnaie import en_centimes


def test_ordre_canonique():
    assert [d.code for d in DECLARATIONS] == [
        "M08a", "M10", "M05", "M06a", "M02", "M03", "M04", "M07a", "M01", "M07b", "M06b", "M08b", "M09", "M11", "M12"
    ]
    verifier_declarations()


def test_chaque_sous_etat_a_un_ecrivain_proprietaire():
    ecrits = {nom for d in DECLARATIONS for nom in d.ecrit}
    assert ecrits == set(PROPRIETAIRES)


def _remplacer(code, **changements):
    return tuple(dataclasses.replace(d, **changements) if d.code == code else d for d in DECLARATIONS)


def test_lecture_d_une_etape_ulterieure_refusee():
    with pytest.raises(ErreurPipeline, match="ultérieure"):
        verifier_declarations(_remplacer("M05", lit=("env", "marche")))


def test_ecrivain_non_proprietaire_refuse():
    with pytest.raises(ErreurPipeline, match="propriétaire"):
        verifier_declarations(_remplacer("M02", ecrit=("perceptions", "env")))


def test_reecriture_sans_lecture_refusee():
    with pytest.raises(ErreurPipeline, match="sans le lire"):
        verifier_declarations(_remplacer("M07b", lit=("marche",)))


def test_lecture_non_declaree_refusee_a_l_execution(scenario, registre):
    def tricheur(ctx):
        ctx.courant("env")
        return Sortie()

    decl = _remplacer("M05", lit=(), executer=tricheur)
    etat0 = pipeline.etat_initial(scenario, registre, Graines(1))
    with pytest.raises(ErreurPipeline, match="sans l'avoir déclaré"):
        pipeline.simuler_periode(etat0, {}, scenario, registre, Graines(1), declarations=decl)


def test_ecriture_non_declaree_refusee_a_l_execution(scenario, registre):
    decl = _remplacer("M05", executer=lambda ctx: Sortie(sous_etats={"marche": None}))
    etat0 = pipeline.etat_initial(scenario, registre, Graines(1))
    with pytest.raises(ErreurPipeline, match="non déclarés"):
        pipeline.simuler_periode(etat0, {}, scenario, registre, Graines(1), declarations=decl)


def test_entreprise_inconnue_refusee(scenario, registre):
    etat0 = pipeline.etat_initial(scenario, registre, Graines(1))
    with pytest.raises(ErreurPipeline):
        pipeline.simuler_periode(etat0, {"F9": {}}, scenario, registre, Graines(1))


def test_determinisme(scenario, registre):
    a = pipeline.simuler_partie(scenario, registre, 123, 4)
    b = pipeline.simuler_partie(scenario, registre, 123, 4)
    assert [e.empreinte() for e in a] == [e.empreinte() for e in b]


def test_periode_1_calculee_a_la_main(scenario, registre):
    etats = pipeline.simuler_partie(scenario, registre, 0, 1)
    e1 = etats[1]
    ipc = 1.02
    assert e1.sous_etat("env").ipc == pytest.approx(ipc)
    # pub 3 M€ + 2 M€ ; ETP : 5 intégrateurs (90 k€) + 12 grands comptes (120 k€) + 8 intégrateurs, indexés ;
    # digital : 0,4 + 0,3 + 0,1 + 0,2 M€ ; aucun recrutement.
    attendu = en_centimes(5_000_000) + round((13 * 90_000 + 12 * 120_000) * ipc * 100) + en_centimes(1_000_000)
    v = e1.validations["F1"]
    assert v.engagements_avant == v.engagements_apres == attendu
    charges = sum(e.montant for e in e1.ecritures if e.entreprise == "F1" and e.module == "M08" and e.debit != gl.GROUPE)
    assert charges == attendu
    # coûts de service et parc inutilisé (M07), hors investissement (actif)
    cap = e1.sous_etat("capacite")
    service = sum(v for b in ("F1-D-01", "F1-D-02") for v in cap.couts[b].values()) + sum(cap.inutilise["F1"].values())
    assert service == sum(
        e.montant for e in e1.ecritures if e.entreprise == "F1" and e.module == "M07" and e.debit != gl.PARC
    ) > 0
    # chiffre d'affaires = Σ ventes × prix net, au centime près par marque et par canal
    marche = e1.sous_etat("marche")
    pn = e1.sous_etat("distribution").prix_nets
    ca = sum(
        en_centimes(sum(marche.ventes[b][s][c] for s in marche.ventes[b]) * pn[b][c])
        for b in ("F1-D-01", "F1-D-02") for c in pn[b]
    )
    fin = e1.sous_etat("finance")
    assert fin.chiffre_affaires["F1"] == ca > 0
    assert fin.contribution_nette["F1"] == ca - attendu - service
    plancher, plafond = round(5_000_000 * ipc * ipc * 100), round(30_000_000 * ipc * ipc * 100)
    assert fin.budget_suivant["F1"] == min(max(round(0.2 * (ca - attendu - service)), plancher), plafond)


def test_coupes_et_reconduction(scenario, registre):
    import copy

    d = copy.deepcopy(scenario.decisions_initiales["F1"])
    d["mix"]["F1-D-01"]["pub"]["budget"] = 20_000_000  # budget de la période 1 : 15 M€
    etats = pipeline.simuler_partie(scenario, registre, 0, 2, {1: {"F1": d}})
    v1 = etats[1].validations["F1"]
    assert not v1.decisions_par_defaut
    assert v1.engagements_apres == v1.budget
    assert {c["categorie"] for c in v1.coupes} == {"media"}
    # la période 2 reconduit les décisions coupées de la période 1
    pub1 = etats[1].decisions_appliquees["F1"].formulaires["mix"]["F1-D-01"]["pub"]["budget"]
    pub2 = etats[2].decisions_appliquees["F1"].formulaires["mix"]["F1-D-01"]["pub"]["budget"]
    assert pub1 == pub2 < 20_000_000
    assert etats[2].validations["F1"].decisions_par_defaut


def test_ecretage_des_prix(scenario, registre):
    import copy

    d = copy.deepcopy(scenario.decisions_initiales["F1"])
    d["mix"]["F1-D-01"]["prix"] = 1000.0
    d["mix"]["F1-D-02"]["prix"] = 1.0
    etats = pipeline.simuler_partie(scenario, registre, 0, 1, {1: {"F1": d}})
    mix = etats[1].decisions_appliquees["F1"].formulaires["mix"]
    assert mix["F1-D-01"]["prix"] == pytest.approx(190 * 1.3)
    assert mix["F1-D-02"]["prix"] == pytest.approx(420 * 0.7)
    assert len(etats[1].validations["F1"].ecretages) == 2


def test_etat_immuable(scenario, registre):
    e = pipeline.simuler_partie(scenario, registre, 0, 1)[1]
    with pytest.raises(TypeError):
        e.sous_etat("finance").budget_suivant["F1"] = 0
    with pytest.raises(dataclasses.FrozenInstanceError):
        e.periode = 5
