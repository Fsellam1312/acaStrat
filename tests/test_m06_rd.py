"""M06 : R&D et portefeuille (fiche M06 §8, critère d'acceptation de l'incrément E6 :
cas de référence du type Markstrat — budget suffisant, insuffisant, intensité visée sous le minimum)."""

import copy

import numpy as np
import pytest

from acastrat.engine import grand_livre as gl
from acastrat.engine import pipeline
from acastrat.engine.erreurs import ErreurDecision
from acastrat.engine.graines import Graines
from acastrat.engine.modules import m06_rd as m6

GP = "F1-D-01"
PRO = "F1-D-02"
SPEC = {"raisonnement": 5, "ton": 8, "prudence": 6, "memoire": 64, "securite": 5}  # mise à jour d'Alba


@pytest.fixture(scope="module")
def etat0(scenario, registre):
    return pipeline.etat_initial(scenario, registre, Graines(1))


def jeu(scenario, entreprise="F1"):
    return copy.deepcopy(dict(scenario.decisions_initiales[entreprise]))


def nouveau_projet(budget, ident="F1-PD-003", nom="Alba 2", x=SPEC, intensite="minimale", **autres):
    return {"projet": ident, "nouveau": True, "nom": nom, "marche": "dialoq", "x": dict(x),
            "intensite_visee": intensite, "budget": budget, **autres}


def budget_requis(registre, etat, x=SPEC, intensite=None, entreprise="F1", ipc=1.02):
    acheves = m6.specifications_achevees(etat.sous_etat("portefeuille"), entreprise, "dialoq")
    return m6.budget_requis(registre, "dialoq", x, intensite, acheves, ipc)


def simuler(scenario, registre, decisions, graine=1, etat=None):
    """Enchaîne les périodes ; `decisions` : liste (une entrée par période) de {entreprise: jeu}."""
    etats = [etat or pipeline.etat_initial(scenario, registre, Graines(graine))]
    for d in decisions:
        etats.append(pipeline.simuler_periode(etats[-1], d, scenario, registre, Graines(graine)))
    return etats


# ----------------------------------------------------------------------------------------
# §4.1–4.2 Intensité minimale et budget nécessaire
# ----------------------------------------------------------------------------------------
def test_intensite_visee_sous_le_minimum_relevee(registre):
    i_min = m6.intensite_minimale(registre, "dialoq", SPEC)
    assert m6.intensite_accordee(0.5 * i_min, i_min) == i_min
    assert m6.intensite_accordee(None, i_min) == i_min
    assert m6.intensite_accordee(1.4 * i_min, i_min) == pytest.approx(1.4 * i_min)


def test_intensite_minimale_croit_avec_les_attributs_consommateurs(registre):
    base = m6.intensite_minimale(registre, "dialoq", SPEC)
    assert m6.intensite_minimale(registre, "dialoq", dict(SPEC, raisonnement=9)) > base
    assert m6.intensite_minimale(registre, "dialoq", dict(SPEC, memoire=512)) > base
    # le ton et la sécurité coûtent en infrastructure, pas en calcul
    assert m6.intensite_minimale(registre, "dialoq", dict(SPEC, ton=2, securite=10)) == pytest.approx(base)


def test_monotonies_du_budget_requis(registre, etat0):
    br = budget_requis(registre, etat0)
    assert budget_requis(registre, etat0, x=dict(SPEC, raisonnement=8)) > br  # complexité
    loin = {"raisonnement": 9, "ton": 2, "prudence": 9, "memoire": 900, "securite": 9}
    assert budget_requis(registre, etat0, x=loin) > budget_requis(registre, etat0, x=dict(SPEC, prudence=5))  # nouveauté
    i_min = m6.intensite_minimale(registre, "dialoq", SPEC)
    assert budget_requis(registre, etat0, intensite=1.5 * i_min) < budget_requis(registre, etat0, intensite=1.1 * i_min) < br  # pression coût
    # expérience : un projet achevé de plus réduit le budget
    acheves = m6.specifications_achevees(etat0.sous_etat("portefeuille"), "F1", "dialoq")
    plus = [*acheves, {"raisonnement": 1, "ton": 1, "prudence": 1, "memoire": 8, "securite": 1}]
    assert m6.budget_requis(registre, "dialoq", SPEC, None, plus, 1.02) < br


def test_ordres_de_grandeur(registre, etat0):
    cibles = registre.valeur("m06.cibles") if "m06.cibles" in registre.cles() else None
    bas, haut = (cibles or {}).get("mise_a_jour_dialoq", {}).get("plage", [300_000, 2_000_000])
    for x in (dict(SPEC, prudence=6), SPEC, dict(SPEC, raisonnement=6, memoire=128, securite=7)):
        for intensite in (None, 1.3 * m6.intensite_minimale(registre, "dialoq", x)):
            assert bas * 100 <= budget_requis(registre, etat0, x=x, intensite=intensite) <= haut * 100
    codeq = {"autonomie": 5, "precision": 60, "integrations": 15, "vitesse": 5, "conformite": 5}
    for intensite in (None, 1.3 * m6.intensite_minimale(registre, "codeq", codeq)):
        br = m6.budget_requis(registre, "codeq", codeq, intensite, [], 1.02)
        assert 5_000_000 * 100 <= br <= 10_000_000 * 100


def test_projets_initiaux(etat0):
    pf = etat0.sous_etat("portefeuille")
    assert [m.projet for m in pf.actives("F1")] == ["F1-PD-001", "F1-PD-002"]
    for p in pf.projets:
        assert p.statut == m6.ACHEVE and p.intensite_min <= p.intensite_base


# ----------------------------------------------------------------------------------------
# §4.3 Achèvement
# ----------------------------------------------------------------------------------------
def test_probabilite_achevement():
    assert m6.probabilite_achevement(100, 100, 0.1) == 1.0
    assert m6.probabilite_achevement(89, 100, 0.1) == 0.0
    assert m6.probabilite_achevement(95, 100, 0.1) == pytest.approx(0.5)


def test_frequence_d_achevement_dans_la_fenetre():
    p = m6.probabilite_achevement(93, 100, 0.1)  # 0,3
    tirages = np.array([m6.tirage(Graines(s), 1, "F1", "F1-PD-003") for s in range(10_000)])
    assert np.mean(tirages < p) == pytest.approx(p, abs=0.01)
    # reproductible, et propre à chaque projet
    assert m6.tirage(Graines(7), 2, "F1", "F1-PD-003") == m6.tirage(Graines(7), 2, "F1", "F1-PD-003")
    assert m6.tirage(Graines(7), 2, "F1", "F1-PD-003") != m6.tirage(Graines(7), 2, "F1", "F1-PD-004")


def test_budget_suffisant_projet_acheve_puis_marque_modifiee(scenario, registre, etat0):
    """Cas de référence 1 : budget ≥ BR → achevé en fin de période, utilisable à la suivante."""
    br = budget_requis(registre, etat0)
    d1 = jeu(scenario)
    d1["rd"] = [nouveau_projet(br / 100 + 1)]
    # la marque ne peut pas être modifiée avec un projet pas encore achevé
    d1_tot = dict(d1, portefeuille=[{"marque": GP, "action": "modifier", "projet": "F1-PD-003"}])
    with pytest.raises(ErreurDecision, match="projet"):
        simuler(scenario, registre, [{"F1": d1_tot}], etat=etat0)
    e = simuler(scenario, registre, [{"F1": d1}], etat=etat0)
    p = e[1].sous_etat("portefeuille").projet("F1-PD-003")
    assert p.statut == m6.ACHEVE and p.periode_achevement == 1
    assert p.budget_requis == br and p.depense == br + 100
    assert p.intensite_base == pytest.approx(p.intensite_min)
    # dépense R&D au grand livre
    rd = sum(x.montant for x in e[1].ecritures if x.entreprise == "F1" and x.debit == gl.RD)
    assert rd == br + 100
    # période 2 : modification d'Alba avec le nouveau projet
    d2 = jeu(scenario)
    d2["portefeuille"] = [{"marque": GP, "action": "modifier", "projet": "F1-PD-003"}]
    d2["mix"][GP]["prix"] = 400.0  # pas de limite de variation l'année d'une modification
    e2 = simuler(scenario, registre, [{"F1": d2}], etat=e[1])[1]
    alba = e2.sous_etat("portefeuille").marque(GP)
    assert alba.projet == "F1-PD-003" and alba.periode_modification == 2
    assert dict(alba.attributs) == {k: float(v) for k, v in SPEC.items()}
    assert e2.decisions_appliquees["F1"].formulaires["mix"][GP]["prix"] == 400.0
    # expérience de coût partiellement transférée (χ^tr)
    chi = registre.valeur("m07.transfert_experience")
    assert e2.sous_etat("capacite").cumul[GP] == pytest.approx(chi * e[1].sous_etat("capacite").cumul[GP] + e2.sous_etat("capacite").sieges_servis[GP])
    # notoriété conservée (pas de remise à zéro), perception qui rattrape progressivement la nouvelle réalité
    a1 = e[1].sous_etat("communication").notoriete[GP]["grand_public"]
    assert e2.sous_etat("communication").notoriete[GP]["grand_public"] > 0.5 * a1
    q1 = e[1].sous_etat("perceptions").perceptions[GP]["raisonnement"]
    q2 = e2.sous_etat("perceptions").perceptions[GP]["raisonnement"]
    o2 = e2.sous_etat("perceptions").ancres[GP]["raisonnement"]
    assert q1 < q2 < o2


def test_budget_insuffisant_projet_poursuivi(scenario, registre, etat0):
    """Cas de référence 2 : budget < 0,9 BR → non achevé ; le budget restant requis est connu ; la suite l'achève."""
    br = budget_requis(registre, etat0)
    d1 = jeu(scenario)
    d1["rd"] = [nouveau_projet((br * 2 // 5) / 100)]
    e1 = simuler(scenario, registre, [{"F1": d1}], etat=etat0)[1]
    p = e1.sous_etat("portefeuille").projet("F1-PD-003")
    assert p.statut == m6.EN_COURS and p.depense == br * 2 // 5
    assert e1.sous_etat("portefeuille").achevements["F1-PD-003"]["probabilite"] == 0.0
    # BR indexé sur l'inflation pour la période suivante
    env = e1.sous_etat("env")
    assert p.budget_requis == round(br * env.ipc_suivant / env.ipc)
    # période 2 par défaut : le projet en cours est poursuivi avec le même budget
    e2 = simuler(scenario, registre, [{}], etat=e1)[1]
    p2 = e2.sous_etat("portefeuille").projet("F1-PD-003")
    assert e2.decisions_appliquees["F1"].formulaires["rd"] == ({"abandon": False, "budget": (br * 2 // 5) / 100, "faisabilite": False, "nouveau": False, "projet": "F1-PD-003"},)
    assert p2.depense == 2 * (br * 2 // 5) and p2.statut == m6.EN_COURS  # 80 % de BR : sous la fenêtre d'incertitude
    d3 = jeu(scenario)
    d3["rd"] = [{"projet": "F1-PD-003", "budget": (p2.budget_requis - p2.depense) / 100 + 1}]
    e3 = simuler(scenario, registre, [{"F1": d3}], etat=e2)[1]
    assert e3.sous_etat("portefeuille").projet("F1-PD-003").statut == m6.ACHEVE
    # un projet achevé ne reçoit plus de budget : sa poursuite est refusée, la reconduction l'abandonne
    with pytest.raises(ErreurDecision, match="achevé"):
        simuler(scenario, registre, [{"F1": d3}], etat=e3)
    e4 = simuler(scenario, registre, [{}], etat=e3)[1]
    assert e4.decisions_appliquees["F1"].formulaires["rd"] == ()


def test_intensite_visee_sous_le_minimum(scenario, registre, etat0):
    """Cas de référence 3 : I^req < I_min → le projet est achevé à I_min (relevé automatiquement)."""
    i_min = m6.intensite_minimale(registre, "dialoq", SPEC)
    br = budget_requis(registre, etat0, intensite=0.5 * i_min)
    assert br == budget_requis(registre, etat0)  # même budget qu'en visant le minimum
    d1 = jeu(scenario)
    d1["rd"] = [nouveau_projet(br / 100, intensite=0.5 * i_min)]
    p = simuler(scenario, registre, [{"F1": d1}], etat=etat0)[1].sous_etat("portefeuille").projet("F1-PD-003")
    assert p.statut == m6.ACHEVE and p.intensite_base == pytest.approx(i_min)


def test_achevement_incertain_reproductible(scenario, registre, etat0):
    br = budget_requis(registre, etat0)
    d1 = jeu(scenario)
    d1["rd"] = [nouveau_projet(0.95 * br / 100)]
    resultats = []
    for graine in range(1, 41):
        e = simuler(scenario, registre, [{"F1": d1}], graine=graine, etat=etat0)[1]
        a = e.sous_etat("portefeuille").achevements["F1-PD-003"]
        assert a["probabilite"] == pytest.approx(0.5, abs=1e-6)
        assert a["acheve"] == (a["tirage"] < a["probabilite"])
        resultats.append(a["acheve"])
    assert 0 < sum(resultats) < len(resultats)
    e_bis = simuler(scenario, registre, [{"F1": d1}], graine=3, etat=etat0)[1]
    e_ter = simuler(scenario, registre, [{"F1": d1}], graine=3, etat=etat0)[1]
    assert e_bis.empreinte() == e_ter.empreinte()


# ----------------------------------------------------------------------------------------
# §4.4–4.5 Faisabilité et estimation immédiate
# ----------------------------------------------------------------------------------------
def test_etude_de_faisabilite_exacte(scenario, registre, etat0):
    d1 = jeu(scenario)
    d1["rd"] = [nouveau_projet(0, faisabilite=True)]
    e1 = simuler(scenario, registre, [{"F1": d1}], etat=etat0)[1]
    pf = e1.sous_etat("portefeuille")
    f = pf.faisabilites["F1-PD-003"]
    p = pf.projet("F1-PD-003")
    assert f["intensite_min"] == p.intensite_min
    assert f["budget_requis"] == budget_requis(registre, etat0) == f["budget_restant"]
    cout = sum(x.montant for x in e1.ecritures if x.entreprise == "F1" and x.debit == gl.RD)
    assert cout == round(100_000 * 100 * 1.02)
    with pytest.raises(ErreurDecision, match="faisabilité"):
        d = jeu(scenario)
        d["rd"] = [nouveau_projet(1000, faisabilite=True)]
        simuler(scenario, registre, [{"F1": d}], etat=etat0)


def test_estimation_immediate(scenario, registre, etat0):
    br = budget_requis(registre, etat0)
    beta = registre.valeur("m06.biais_estimation")["dialoq"]
    valeurs = set()
    for graine in range(20):
        est = m6.estimation(registre, Graines(graine), 1, "F1", "dialoq", SPEC, None, br)
        assert br < est <= round(br * (1 + beta)) + 1
        assert est == m6.estimation(registre, Graines(graine), 1, "F1", "dialoq", SPEC, None, br)  # pas de « pêche »
        valeurs.add(est)
    assert len(valeurs) > 1
    # dans le moteur : estimation enregistrée, gratuite, et allouer l'estimation garantit l'achèvement
    d1 = jeu(scenario)
    d1["rd"] = [nouveau_projet(0)]
    d1["estimations_immediates"] = ["F1-PD-003"]
    e1 = simuler(scenario, registre, [{"F1": d1}], etat=etat0)[1]
    est = e1.sous_etat("portefeuille").estimations["F1"]["F1-PD-003"]
    assert est == m6.estimation(registre, Graines(1), 1, "F1", "dialoq", {k: float(v) for k, v in SPEC.items()}, None, br)
    d2 = jeu(scenario)
    d2["rd"] = [{"projet": "F1-PD-003", "budget": est / 100}]
    e2 = simuler(scenario, registre, [{"F1": d2}], etat=e1)[1]
    assert e2.sous_etat("portefeuille").projet("F1-PD-003").statut == m6.ACHEVE
    d1["estimations_immediates"] = ["F1-PD-003"] * 2
    with pytest.raises(ErreurDecision):
        simuler(scenario, registre, [{"F1": d1}], etat=etat0)


# ----------------------------------------------------------------------------------------
# §4.6 Portefeuille
# ----------------------------------------------------------------------------------------
@pytest.fixture(scope="module")
def avec_projet(scenario, registre, etat0):
    """Période 1 : F1 achève « Alba 2 » (F1-PD-003)."""
    d1 = jeu(scenario)
    d1["rd"] = [nouveau_projet(budget_requis(registre, etat0) / 100 + 1)]
    return simuler(scenario, registre, [{"F1": d1}], etat=etat0)[1]


def lancement(scenario, nom="Alba Go", projet="F1-PD-003"):
    d = jeu(scenario)
    d["portefeuille"] = [{"action": "lancer", "marche": "dialoq", "nom": nom, "projet": projet}]
    d["mix"]["F1-D-03"] = copy.deepcopy(d["mix"][GP])
    d["force_commerciale"]["F1-D-03"] = dict(d["force_commerciale"][GP])
    return d


def test_lancement_part_de_zero(scenario, registre, avec_projet):
    e2 = simuler(scenario, registre, [{"F1": lancement(scenario)}], etat=avec_projet)[1]
    go = e2.sous_etat("portefeuille").marque("F1-D-03")
    assert go.statut == "active" and go.periode_lancement == 2 and go.nom == "Alba Go" and go.projet == "F1-PD-003"
    com, per, dist = e2.sous_etat("communication"), e2.sous_etat("perceptions"), e2.sous_etat("distribution")
    # notoriété construite pendant la seule période de lancement, très inférieure à celle d'Alba
    assert np.mean(list(com.notoriete["F1-D-03"].values())) < 0.5 * np.mean(list(com.notoriete[GP].values()))
    # perception = réalité (aucun décalage hérité)
    assert dict(per.base["F1-D-03"]) == pytest.approx(dict(per.ancres["F1-D-03"]))
    # couverture partant de zéro (visibilité minimale en magasins)
    assert dist.couverture["F1-D-03"]["grands_comptes"] < dist.couverture[GP]["grands_comptes"] + 1e-9
    assert sum(sum(c.values()) for c in e2.sous_etat("marche").ventes["F1-D-03"].values()) > 0
    # coûts de service et capacité : la marque a démarré sans expérience
    assert e2.sous_etat("capacite").cumul["F1-D-03"] == pytest.approx(e2.sous_etat("capacite").sieges_servis["F1-D-03"])


def test_lancement_controle(scenario, registre, avec_projet, etat0):
    with pytest.raises(ErreurDecision, match="déjà utilisé"):
        simuler(scenario, registre, [{"F1": lancement(scenario, nom="brio")}], etat=avec_projet)
    with pytest.raises(ErreurDecision, match="n'est pas achevé|inconnu"):
        simuler(scenario, registre, [{"F1": lancement(scenario, projet="F1-PD-009")}], etat=avec_projet)
    with pytest.raises(ErreurDecision, match="projet"):
        simuler(scenario, registre, [{"F2": lancement(scenario)}], etat=avec_projet)  # projet d'une autre entreprise
    d = lancement(scenario)
    d["portefeuille"][0]["marque"] = "F1-D-07"
    with pytest.raises(ErreurDecision, match="F1-D-03"):
        simuler(scenario, registre, [{"F1": d}], etat=avec_projet)
    # au plus 5 marques par marché
    d = jeu(scenario)
    d["portefeuille"] = [{"action": "lancer", "marche": "dialoq", "nom": f"Alba {i}", "projet": "F1-PD-003"} for i in range(4)]
    for i in range(4):
        d["mix"][f"F1-D-{i + 3:02d}"] = copy.deepcopy(d["mix"][GP])
    with pytest.raises(ErreurDecision, match="au plus 5"):
        simuler(scenario, registre, [{"F1": d}], etat=avec_projet)
    # anti-dumping dès le lancement, sur le coût théorique du projet
    d = lancement(scenario)
    d["mix"]["F1-D-03"]["prix"] = 5.0
    with pytest.raises(ErreurDecision, match="coût de revient"):
        simuler(scenario, registre, [{"F1": d}], etat=avec_projet)
    # le mix d'une marque lancée est obligatoire
    d = lancement(scenario)
    del d["mix"]["F1-D-03"]
    with pytest.raises(ErreurDecision, match="F1-D-03"):
        simuler(scenario, registre, [{"F1": d}], etat=avec_projet)


def test_retrait(scenario, registre, avec_projet):
    d = jeu(scenario)
    d["portefeuille"] = [{"marque": PRO, "action": "retirer"}]
    del d["mix"][PRO]
    del d["force_commerciale"][PRO]
    e2 = simuler(scenario, registre, [{"F1": d}], etat=avec_projet)[1]
    pro = e2.sous_etat("portefeuille").marque(PRO)
    assert pro.statut == "retiree" and pro.periode_retrait == 2
    assert PRO not in e2.sous_etat("marche").ventes
    for fid in e2.sous_etat("marche").fidelite.values():
        assert PRO not in fid.marques
    # coût de retrait : 10 % du CA de la dernière période, en charge exceptionnelle
    ca = avec_projet.sous_etat("finance").comptes["F1"].par_marque[PRO]["chiffre_affaires"]
    attendu = round(ca * registre.valeur("m06.cout_retrait"))
    exc = [x for x in e2.ecritures if x.entreprise == "F1" and x.debit == gl.EXCEPTIONNELS]
    assert [x.montant for x in exc] == [attendu] and attendu > 0
    assert e2.sous_etat("finance").comptes["F1"].division["contribution_nette"] == e2.sous_etat("finance").contribution_nette["F1"]
    # le nom d'une marque retirée ne se réutilise pas ; une marque retirée ne revient pas
    with pytest.raises(ErreurDecision, match="déjà utilisé"):
        simuler(scenario, registre, [{"F1": lancement(scenario, nom="Alba Pro")}], etat=e2)
    d3 = jeu(scenario)
    with pytest.raises(ErreurDecision, match=PRO):
        simuler(scenario, registre, [{"F1": d3}], etat=e2)
    # par défaut, la décision de la période précédente (sans la marque retirée) est reconduite
    e3 = simuler(scenario, registre, [{}], etat=e2)[1]
    assert set(e3.decisions_appliquees["F1"].formulaires["mix"]) == {GP}


def test_controle_des_projets(scenario, registre, avec_projet):
    cas = [
        ([nouveau_projet(1000, ident="F1-PD-003", nom="Autre")], "déjà utilisé"),  # identifiant déjà pris
        ([nouveau_projet(1000, ident="F1-PC-001", nom="Autre")], "forme"),  # lettre du marché
        ([nouveau_projet(1000, ident="F1-PD-004", nom="alba 2")], "déjà utilisé"),  # nom de projet
        ([nouveau_projet(1000, ident="F1-PD-004", nom="X", x=dict(SPEC, memoire=5000))], "x.memoire"),
        ([{"projet": "F2-PD-001", "budget": 10}], "inconnu"),
        ([{"projet": "F1-PD-003", "budget": 10, "x": SPEC}], "figées"),
        ([nouveau_projet(1000, ident=f"F1-PD-{i:03d}", nom=f"P{i}") for i in range(4, 10)], "au plus 5"),
    ]
    for rd, motif in cas:
        d = jeu(scenario)
        d["rd"] = rd
        with pytest.raises(ErreurDecision, match=motif):
            simuler(scenario, registre, [{"F1": d}], etat=avec_projet)


def test_abandon(scenario, registre, etat0):
    d1 = jeu(scenario)
    d1["rd"] = [nouveau_projet(100_000)]
    e1 = simuler(scenario, registre, [{"F1": d1}], etat=etat0)[1]
    d2 = jeu(scenario)
    d2["rd"] = [{"projet": "F1-PD-003", "abandon": True}]
    e2 = simuler(scenario, registre, [{"F1": d2}], etat=e1)[1]
    assert e2.sous_etat("portefeuille").projet("F1-PD-003").statut == m6.ABANDONNE
    assert e2.sous_etat("portefeuille").projet("F1-PD-003").depense == 100_000 * 100  # budget engagé perdu
