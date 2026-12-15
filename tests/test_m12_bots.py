"""M12 — bots concurrents : non-triche, validité, budget, déterminisme, réaction, performance (fiche M12 §8)."""

import ast
import copy
import dataclasses
import time
from pathlib import Path
from types import MappingProxyType

import pytest
from hypothesis import given, settings
from hypothesis import strategies as hs

import acastrat.engine.bots
from acastrat.engine.bots import ARCHETYPES, ConfigBot, decider, deduire_archetype
from acastrat.engine.etat import figer
from acastrat.engine.etat.visibilite import CONSOLE
from acastrat.engine.graines import Graines
from acastrat.engine.modules import m09_etudes as m09
from acastrat.engine.modules import m11_rapports as m11
from acastrat.engine.pipeline import simuler_partie
from acastrat.engine.tournoi import SuiviVues, jouer_partie
from acastrat.engine.vues import regles_publiques, vue_privee, vue_publique

NORMAUX = {"F1": ConfigBot("defenseur", "normal", 1), "F2": ConfigBot("suiveur", "normal", 2),
           "F3": ConfigBot("volume", "normal", 3), "F4": ConfigBot("specialiste", "normal", 4)}


@pytest.fixture(scope="module")
def regles(registre):
    return regles_publiques(registre)


@pytest.fixture(scope="module")
def partie_normale(scenario, registre):
    return jouer_partie(scenario, registre, 11, 8, NORMAUX)


# ----------------------------------------------------------------------------------------
# Non-triche
# ----------------------------------------------------------------------------------------
def test_bots_n_importent_que_les_vues():
    """Architecture (`09` §3) : un bot n'importe que `engine.vues` et ses propres modules, jamais l'état brut."""
    racine = Path(acastrat.engine.bots.__file__).parent
    for fichier in sorted(racine.glob("*.py")):
        for noeud in ast.walk(ast.parse(fichier.read_text(encoding="utf-8"))):
            if isinstance(noeud, ast.ImportFrom):
                if noeud.level == 0:
                    assert noeud.module in ("__future__",) or noeud.module.split(".")[0] in ("numpy", "collections", "typing",
                                                                                               "dataclasses", "math", "itertools",
                                                                                               "zlib", "copy"), fichier.name
                elif noeud.level == 2:
                    assert noeud.module == "vues", f"{fichier.name} importe ..{noeud.module}"
            elif isinstance(noeud, ast.Import):
                for alias in noeud.names:
                    assert alias.name.split(".")[0] in ("numpy", "math", "zlib", "copy", "dataclasses", "itertools"), fichier.name


def test_regles_publiques_sans_parametres_de_comportement(regles):
    """Le manuel ne publie ni idéaux, ni importances, ni élasticités : le bot ne peut pas les lire."""
    for cle in ("m10.ideaux_initiaux", "m10.importances_initiales", "m10.prix_ideal_initial", "m01.omega_prix", "m05.tendance"):
        with pytest.raises(KeyError):
            regles.valeur(cle)
    assert regles.valeur("m04.cout_etp") and regles.groupe("m12.archetypes")


def _perturber(etat, facteur):
    """Multiplie les champs console numériques et les données privées de F2 de l'état d'une période."""

    def mult(v):
        if isinstance(v, float):
            return v * facteur
        if isinstance(v, (MappingProxyType, dict)):
            return {k: mult(x) for k, x in v.items()}
        return v

    sous_etats = {}
    for nom, se in etat.sous_etats.items():
        changements = {f.name: figer(mult(getattr(se, f.name))) for f in dataclasses.fields(se)
                       if f.metadata["visibilite"] == CONSOLE and not hasattr(getattr(se, f.name), "shape")}
        if nom == "capacite":
            changements["plafond"] = figer({b: (v * facteur if b.startswith("F2") else v) for b, v in se.plafond.items()})
        if nom == "distribution":
            changements["effectifs"] = figer({b: ({c: n + 1 for c, n in v.items()} if b.startswith("F2") else v)
                                              for b, v in se.effectifs.items()})
        sous_etats[nom] = dataclasses.replace(se, **changements)
    return dataclasses.replace(etat, sous_etats=figer(sous_etats))


@settings(max_examples=6, deadline=None)
@given(facteur=hs.floats(min_value=0.5, max_value=2.0).filter(lambda x: abs(x - 1.0) > 1e-3), periode=hs.integers(1, 4))
def test_non_triche(partie_normale, scenario, registre, regles, facteur, periode):
    """§8 : pour un même 𝓘_{F1,t}, modifier une variable hors de 𝓘 (valeurs internes du moteur, données privées
    d'un concurrent) ne change pas les décisions du bot. Les études livrées restent celles de la partie : ce sont
    des estimations sur la réalité, qui font partie de 𝓘."""
    reference = SuiviVues(scenario, registre, Graines(11), {})
    for e in partie_normale.etats[: periode + 1]:
        reference.ajouter(e)
    vue_ref = reference.vue("F1")
    etats = [_perturber(e, facteur) for e in partie_normale.etats[: periode + 1]]
    h = m09.Historique(scenario, registre, Graines(11), etats)
    vue = dataclasses.replace(
        vue_ref, publique=tuple(vue_publique(e) for e in etats), privee=tuple(vue_privee(e, "F1") for e in etats),
        actualites=tuple(m11.actualites(h, t) for t in range(periode + 1)),
        rapports=tuple(m11.rapport_entreprise(h, "F1", t) for t in range(periode + 1)))
    assert vue.publique == vue_ref.publique and vue.privee == vue_ref.privee
    assert vue.actualites == vue_ref.actualites and vue.rapports == vue_ref.rapports
    a = decider(vue_ref, regles, NORMAUX["F1"])
    b = decider(vue, regles, NORMAUX["F1"])
    assert a.decisions == b.decisions and a.raisonnement == b.raisonnement


def test_le_bot_ignore_qui_est_humain(scenario, registre, partie_normale):
    """Remplacer un bot par une équipe humaine qui soumet les mêmes décisions ne change rien pour les autres bots :
    𝓘 ne dit pas qui est humain."""
    places = dict(NORMAUX, F2=None)
    decisions = {t: {"F2": d["F2"]} for t, d in partie_normale.soumises.items() if t <= 3 and "F2" in d}
    autre = jouer_partie(scenario, registre, 11, 3, places, decisions)
    for t in (1, 2, 3):
        for f in ("F1", "F3", "F4"):
            assert autre.decisions_bots[t][f].decisions == partie_normale.decisions_bots[t][f].decisions


# ----------------------------------------------------------------------------------------
# Validité, budget, déterminisme
# ----------------------------------------------------------------------------------------
def test_validite_et_budget_normal(partie_normale):
    """§8 : 100 % des jeux de décisions passent les validateurs ; un bot Normal ne déclenche jamais de coupe."""
    assert partie_normale.rejets == []
    assert sum(len(d) for d in partie_normale.decisions_bots.values()) == 32
    for e in partie_normale.etats[1:]:
        for f in NORMAUX:
            assert not e.validations[f].decisions_par_defaut
            assert e.validations[f].coupes == ()


def test_validite_et_budget_tous_archetypes_et_niveaux(scenario, registre):
    """Tous les archétypes, avec des concurrents aléatoires (états variés) : aucun rejet ; aucune coupe en
    Normal et en Expert ; le Facile peut dépasser son budget (coupes automatiques, par construction)."""
    compositions = [
        {"F1": ConfigBot("prospecteur", "expert", 5), "F2": "aleatoire:1", "F3": ConfigBot("reactif", "facile", 6),
         "F4": ConfigBot("specialiste", "expert", 7)},
        {"F1": "aleatoire:2", "F2": ConfigBot("volume", "facile", 8), "F3": ConfigBot("suiveur", "expert", 9),
         "F4": ConfigBot("defenseur", "facile", 10)},
    ]
    for k, places in enumerate(compositions):
        r = jouer_partie(scenario, registre, 20 + k, 6, places)
        assert r.rejets == []
        for e in r.etats[1:]:
            for f, p in places.items():
                if isinstance(p, ConfigBot) and p.niveau != "facile":
                    assert e.validations[f].coupes == (), (k, e.periode, f)


def test_determinisme(scenario, registre, partie_normale):
    """§8 : même graine et même 𝓘 → mêmes décisions au bit près, même partie."""
    r = jouer_partie(scenario, registre, 11, 3, NORMAUX)
    for t in (1, 2, 3):
        assert r.etats[t].empreinte() == partie_normale.etats[t].empreinte()
        for f in NORMAUX:
            assert r.decisions_bots[t][f].decisions == partie_normale.decisions_bots[t][f].decisions


def test_partie_rejouable_sans_les_bots(scenario, registre, partie_normale):
    """Les décisions soumises suffisent à rejouer la partie avec le seul pipeline."""
    etats = simuler_partie(scenario, registre, 11, 8, partie_normale.soumises)
    assert [e.empreinte() for e in etats] == [e.empreinte() for e in partie_normale.etats]


def test_variabilite_propre_au_bot(scenario, registre):
    """§2 : un bot n'est pas prévisible au centime ; sa variabilité dépend de sa graine, pas de celle du moteur."""
    a = jouer_partie(scenario, registre, 11, 1, {"F1": ConfigBot("defenseur", "normal", 1)})
    b = jouer_partie(scenario, registre, 11, 1, {"F1": ConfigBot("defenseur", "normal", 2)})
    pa, pb = (x.decisions_bots[1]["F1"].decisions["mix"]["F1-D-01"]["prix"] for x in (a, b))
    assert pa != pb and abs(pa / pb - 1) < 0.2


def test_bots_de_test(scenario, registre):
    """Reconduction : identique au jeu par défaut du moteur ; aléatoire borné : toujours valide."""
    r = jouer_partie(scenario, registre, 5, 3, dict.fromkeys(scenario.ids_entreprises(), "reconduction"))
    assert [e.empreinte() for e in r.etats] == [e.empreinte() for e in simuler_partie(scenario, registre, 5, 3)]
    r = jouer_partie(scenario, registre, 5, 4, {f: f"aleatoire:{i}" for i, f in enumerate(scenario.ids_entreprises())})
    assert r.rejets == []


def test_configuration(regles):
    with pytest.raises(ValueError):
        ConfigBot("reactif", "normal").verifier(regles)
    with pytest.raises(ValueError):
        ConfigBot("pirate").verifier(regles)
    with pytest.raises(ValueError):
        ConfigBot("volume", "champion").verifier(regles)
    assert len([a for a in ARCHETYPES if a != "reactif"]) >= 4
    ConfigBot("volume", "expert").verifier(regles)


# ----------------------------------------------------------------------------------------
# Comportement
# ----------------------------------------------------------------------------------------
def test_reaction_du_defenseur(scenario, registre):
    """§8 : une baisse de prix concurrente de 20 % sur son segment cible déclenche une réponse du Défenseur
    Normal à la période suivante (menace diagnostiquée, prix en baisse, raisonnement journalisé)."""
    places = {"F1": ConfigBot("defenseur", "normal", 1)}
    temoin = jouer_partie(scenario, registre, 3, 3, places)
    baisse = {}
    for f in ("F2", "F3", "F4"):
        d = copy.deepcopy(scenario.decisions_initiales[f])
        for m in d["mix"].values():
            m["prix"] = round(m["prix"] * 0.8, 2)
        baisse[f] = d
    attaque = jouer_partie(scenario, registre, 3, 3, places, {2: baisse})
    d_temoin, d_attaque = temoin.decisions_bots[3]["F1"], attaque.decisions_bots[3]["F1"]
    menaces = [m for ms in d_attaque.diagnostic["menaces"].values() for m in ms if m["type"] == "prix"]
    assert menaces and all(m["variation"] <= -0.19 for m in menaces)
    assert not [m for ms in d_temoin.diagnostic["menaces"].values() for m in ms if m["type"] == "prix"]
    for b, m in d_attaque.diagnostic["menaces"].items():
        if any(x["type"] == "prix" for x in m):
            assert d_attaque.decisions["mix"][b]["prix"] < 0.97 * d_temoin.decisions["mix"][b]["prix"]
    assert any("alignement partiel" in ligne for ligne in d_attaque.raisonnement)


def test_portefeuille_et_rd(partie_normale):
    """Règle de portefeuille (§4.3) : les marques d'un bot visent des segments différents ; les projets R&D
    aboutissent à des modifications de marque (au moins un dans la partie)."""
    for decisions in partie_normale.decisions_bots.values():
        for d in decisions.values():
            segments = [c["segment"] for c in d.diagnostic["cibles"].values()]
            assert len(segments) == len(set(segments))
    modifications = [op for ds in partie_normale.decisions_bots.values() for d in ds.values()
                     for op in d.decisions["portefeuille"] if op["action"] == "modifier"]
    assert modifications


def test_journal_des_bots(partie_normale):
    """Le bot remplit un journal de prévisions avec intervalles, évalué comme celui des équipes."""
    j = partie_normale.journal[3]["F1"]["previsions"]
    assert {p["indicateur"] for p in j} == {"ventes", "contribution_nette"}
    assert all(p["intervalle"][0] <= p["valeur"] <= p["intervalle"][1] for p in j)


def test_reprise_par_un_bot(scenario, registre, regles):
    """§4.7 : l'archétype déduit d'une équipe qui pratique des prix 25 % au-dessus du marché est un archétype premium."""
    d = copy.deepcopy(scenario.decisions_initiales["F1"])
    for m in d["mix"].values():
        m["prix"] = round(m["prix"] * 1.28, 2)
    r = jouer_partie(scenario, registre, 3, 2, {"F2": "reconduction"}, {1: {"F1": d}, 2: {"F1": d}})
    suivi = SuiviVues(scenario, registre, Graines(3), {})
    for e in r.etats:
        suivi.ajouter(e)
    assert deduire_archetype(suivi.vue("F1"), regles) in ("prospecteur", "specialiste")
    assert deduire_archetype(suivi.vue("F2"), regles) in ARCHETYPES


# ----------------------------------------------------------------------------------------
# Performance et cache des études
# ----------------------------------------------------------------------------------------
def test_temps_de_decision(partie_normale, scenario, registre, regles):
    """§6 : Facile et Normal en moins de 50 ms par décision, Expert en moins de 2 s."""
    suivi = SuiviVues(scenario, registre, Graines(11), {})
    for e in partie_normale.etats[:6]:
        suivi.ajouter(e)
    vue = suivi.vue("F1")
    for niveau, limite in (("normal", 0.05), ("expert", 2.0)):
        debut = time.perf_counter()
        for _ in range(5):
            decider(vue, regles, ConfigBot("defenseur", niveau, 1))
        assert (time.perf_counter() - debut) / 5 < limite


def test_cache_des_etudes_sans_effet(partie_normale, scenario, registre):
    """Le cache d'études d'une partie ne change aucun résultat ; le filtrage du ROMI par acheteur est conservé."""
    sans = m09.Historique(scenario, registre, Graines(11), partie_normale.etats)
    avec = m09.Historique(scenario, registre, Graines(11), partie_normale.etats, cache={})
    for type_etude in ("E1", "E5", "E10", "E12"):
        for acheteur in ("F1", "F2"):
            a = m09.etude(sans, type_etude, "dialoq", 4, acheteur=acheteur)
            assert m09.etude(avec, type_etude, "dialoq", 4, acheteur=acheteur) == a
            assert m09.etude(avec, type_etude, "dialoq", 4, acheteur=acheteur) == a
    romi = m09.etude(avec, "E10", "dialoq", 4, acheteur="F1")["tableaux"]["romi"]
    assert romi and all(l["marque"].startswith("F1") for l in romi)


# ----------------------------------------------------------------------------------------
# Tournoi (outils)
# ----------------------------------------------------------------------------------------
def test_compositions_de_tournoi():
    from acastrat.outils.tournoi import composition, lire_places

    places = lire_places("F1=defenseur:expert, F2=aleatoire, F3=humain, F4=volume")
    assert places == {"F1": ConfigBot("defenseur", "expert"), "F2": "aleatoire", "F3": None, "F4": ConfigBot("volume", "normal")}
    ids = ("F1", "F2", "F3", "F4")
    rotations = [composition("rotation", ids, k, 7, {}, "normal", "") for k in range(40)]
    assert all(len({p.archetype for p in c.values()}) == 4 for c in rotations)
    for f in ids:  # chaque archétype stratégique occupe chaque place
        assert {c[f].archetype for c in rotations} == {"defenseur", "prospecteur", "suiveur", "volume", "specialiste"}
    niveaux = [composition("niveaux", ids, k, 7, {}, "", "suiveur") for k in range(4)]
    assert all(sorted(p.niveau for p in c.values()) == ["expert", "facile", "normal", "normal"] for c in niveaux)
    assert {c["F1"].niveau for c in niveaux} == {"expert", "normal", "facile"}
