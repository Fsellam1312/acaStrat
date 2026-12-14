import pytest

from acastrat.engine import grand_livre as gl
from acastrat.engine.erreurs import ErreurComptable


def _ecritures():
    return [
        gl.produit(1, "F1", 1_000_000, "M08", "ventes", "F1-D-01"),
        gl.Ecriture(1, "F1", gl.COUT_SERVICE, gl.GROUPE, 300_000, "F1-D-01", "M07", "service"),
        gl.charge(1, "F1", gl.PUBLICITE_MEDIA, 200_000, "M08", "pub", "F1-D-01"),
        gl.charge(1, "F1", gl.FORCE_COMMERCIALE, 50_000, "M08", "fc", "F1-D-02"),
        gl.charge(1, "F1", gl.ETUDES, 40_000, "M08", "E1"),
    ]


def test_compte_de_resultat():
    cr = gl.compte_de_resultat(_ecritures(), "F1", ["F1-D-01", "F1-D-02"])
    m1 = cr.par_marque["F1-D-01"]
    assert m1["chiffre_affaires"] == 1_000_000
    assert m1["contribution_avant_marketing"] == 700_000
    assert m1["contribution_apres_marketing"] == 500_000
    assert cr.par_marque["F1-D-02"]["contribution_apres_marketing"] == -50_000
    assert cr.division["contribution_apres_marketing"] == 450_000
    assert cr.division["contribution_nette"] == 410_000
    gl.verifier_equilibre(_ecritures())


def test_ecritures_invalides():
    assert gl.charge(1, "F1", gl.ETUDES, 0, "M08", "rien") is None
    with pytest.raises(ErreurComptable):
        gl.Ecriture(1, "F1", gl.ETUDES, gl.GROUPE, -5, None, "M08", "négatif")
    with pytest.raises(ErreurComptable):
        gl.Ecriture(1, "F1", gl.PUBLICITE_MEDIA, gl.GROUPE, 5, None, "M08", "sans marque")
    with pytest.raises(ErreurComptable):
        gl.Ecriture(1, "F1", "charge:inconnue", gl.GROUPE, 5, None, "M08", "compte inconnu")
