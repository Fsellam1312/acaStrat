"""Point d'entrée de l'exécutable Windows (PyInstaller) : voir `acastrat.lanceur`."""

import sys

from acastrat.lanceur import main

if __name__ == "__main__":
    sys.exit(main())
