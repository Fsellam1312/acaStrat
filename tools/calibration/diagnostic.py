"""Diagnostic économique d'un scénario (protocole de calibration §3.2).

Joue une partie où chaque entreprise reconduit ses décisions (ou tient la place donnée) et affiche, par période
et par entreprise : chiffre d'affaires, marge après coût de service, part du marketing, contribution nette,
budget de la période suivante et indice.

    uv run python tools/calibration/diagnostic.py scenarios/classe-depart-identique.yaml --periodes 8
    uv run python tools/calibration/diagnostic.py SCENARIO --places F1=suiveur:normal,F2=prospecteur:normal
"""

import argparse
from pathlib import Path

from acastrat.engine.tournoi import jouer_partie
from acastrat.outils.tournoi import charger, lire_places

RACINE = Path(__file__).resolve().parents[2]
M = 1e8  # centimes -> M€


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("scenario")
    p.add_argument("--registre", default=str(RACINE / "docs" / "07-registre-parametres.yaml"))
    p.add_argument("--periodes", type=int, default=8)
    p.add_argument("--graine", type=int, default=1)
    p.add_argument("--places", default=None, help="par exemple F1=suiveur:normal ; les autres reconduisent")
    a = p.parse_args()
    scenario, registre = charger(Path(a.registre).read_text(encoding="utf-8"), Path(a.scenario).read_text(encoding="utf-8"))
    places = {f: "reconduction" for f in scenario.ids_entreprises()}
    places.update(lire_places(a.places))
    r = jouer_partie(scenario, registre, a.graine, a.periodes, places)
    for t in range(1, a.periodes + 1):
        fi = r.etats[t].sous_etat("finance")
        ventes = r.etats[t].sous_etat("marche").ventes
        sieges = sum(sum(c.values()) for segs in ventes.values() for c in segs.values())
        print(f"Période {t} — sièges vendus : {sieges / 1e6:.2f} M")
        print("  Entr.   CA (M€)  Marge ap. coût service  Marketing/CA  CN (M€)  Budget t+1 (M€)  Indice")
        for f in scenario.ids_entreprises():
            c = fi.comptes[f]
            ca = c.division["chiffre_affaires"]
            cavm = sum(x["contribution_avant_marketing"] for x in c.par_marque.values())
            mk = sum(x["marketing"] for x in c.par_marque.values())
            print(f"  {f:6} {ca / M:8.1f}  {cavm / max(ca, 1):22.0%}  {mk / max(ca, 1):12.0%}"
                  f"  {c.division['contribution_nette'] / M:7.1f}  {fi.budget_suivant[f] / M:15.1f}  {fi.indice[f]:6.0f}")
    print("Indice final :", {f: round(x["indice"]) for f, x in r.final.items()})


if __name__ == "__main__":
    main()
