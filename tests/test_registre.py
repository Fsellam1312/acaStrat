import pytest

from acastrat.engine.erreurs import ErreurRegistre, ValeurManquante

CLASSES = {"D", "C", "S", "E", "T", "L"}


def test_tous_les_parametres_sont_bien_formes(registre_base):
    assert len(registre_base.cles()) > 150
    for cle, p in registre_base.parametres().items():
        assert p.classe in CLASSES, cle
        if p.valeur is not None and p.bornes and isinstance(p.valeur, (int, float)) and not isinstance(p.valeur, bool):
            assert p.bornes[0] <= p.valeur <= p.bornes[1], cle


def test_les_alias_se_resolvent(registre_base):
    assert registre_base._alias, "le registre déclare des alias (champ voir)"
    for alias in registre_base._alias:
        cible = registre_base._resoudre(alias)
        assert cible in registre_base.cles() or registre_base.est_groupe(cible), alias
    assert registre_base.groupe("m01.remise_canal")["integrateurs"]["remise"] == 0.08


def test_elements_de_groupe(registre_base):
    assert registre_base.valeur("m04.canaux.integrateurs")["remise"] == 0.08


def test_valeur_manquante(registre_base):
    with pytest.raises(ValeurManquante):
        registre_base.valeur("m04.cout_etp")
    assert registre_base.valeur("m04.cout_etp", None) is None


def test_surcharges(registre_base):
    r = registre_base.avec_surcharges({"m04.cout_etp": {"grands_comptes": 1, "integrateurs": 1}})
    assert r.valeur("m04.cout_etp") == {"grands_comptes": 1, "integrateurs": 1}
    assert r.empreinte != registre_base.empreinte
    with pytest.raises(ValeurManquante):
        registre_base.valeur("m04.cout_etp")  # le registre de base est inchangé


def test_surcharges_refusees(registre_base):
    with pytest.raises(ErreurRegistre, match="inconnu"):
        registre_base.avec_surcharges({"m99.rien": 1})
    with pytest.raises(ErreurRegistre, match="classe C"):
        registre_base.avec_surcharges({"partie.nb_entreprises": 5})
    with pytest.raises(ErreurRegistre, match="justification"):
        registre_base.avec_surcharges({_une_cle_L(registre_base): None})
    with pytest.raises(ErreurRegistre):
        registre_base.avec_surcharges({"m08.part_budget": 0.9})  # hors bornes [0.1, 0.3]


def _une_cle_L(registre):
    return next(c for c, p in registre.parametres().items() if p.classe == "L")


def test_empreinte_stable(registre_base):
    from acastrat.engine.registre import Registre

    assert Registre.charger().empreinte == registre_base.empreinte
