"""Équité des places et dispersion des résultats, à partir de la sortie JSON de `acastrat tournoi`.

En composition « rotation », chaque archétype passe par chaque place : un écart durable du taux de victoire
entre places mesure l'avantage de la position de départ, indépendamment des stratégies.

    uv run acastrat tournoi --scenario S --parties 200 --composition rotation --sortie sortie/
    uv run python tools/calibration/equite_places.py sortie/tournoi.json
"""

import json
import statistics
import sys
from collections import defaultdict
from pathlib import Path


def main() -> None:
    t = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    rangs: dict[str, list[int]] = defaultdict(list)
    rapports = []
    for partie in t["resultats"]:
        entreprises = partie["entreprises"]
        for f, x in entreprises.items():
            rangs[f].append(x["rang"])
        indices = sorted((x["indice"] for x in entreprises.values()), reverse=True)
        rapports.append(indices[0] / max(indices[-1], 1.0))
    print("Place  Victoires  Rang moyen")
    for f in sorted(rangs):
        r = rangs[f]
        print(f"{f:5}  {sum(1 for x in r if x == 1) / len(r):9.0%}  {statistics.mean(r):10.2f}")
    print(f"Rapport indice du premier / indice du dernier (médiane) : {statistics.median(rapports):.2f}")


if __name__ == "__main__":
    main()
