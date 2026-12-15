# Empaquetage PyInstaller en mode dossier (ADR-007) : dist/acaStrat/acaStrat.exe et ses bibliothèques.
# Construction : uv run --group paquet pyinstaller --noconfirm tools/windows/acaStrat.spec
# (depuis la racine du dépôt ; l'interface doit être compilée dans src/acastrat/app/static/).
from pathlib import Path

from PyInstaller.utils.hooks import collect_data_files, collect_submodules

racine = Path(SPECPATH).resolve().parents[1]  # noqa: F821 - variable fournie par PyInstaller

donnees = [
    (str(racine / "docs" / "07-registre-parametres.yaml"), "docs"),
    (str(racine / "scenarios"), "scenarios"),
    (str(racine / "src" / "acastrat" / "app" / "static"), "acastrat/app/static"),
    # fichiers de données de SciPy (suites de Sobol de la population synthétique, etc.) : sans eux, résultats NaN
    *collect_data_files("scipy"),
]
cachees = collect_submodules("uvicorn") + collect_submodules("acastrat")

a = Analysis(  # noqa: F821
    [str(racine / "tools" / "windows" / "acastrat_exe.py")],
    pathex=[str(racine / "src")],
    datas=donnees,
    hiddenimports=cachees,
    excludes=["tkinter", "matplotlib", "IPython", "pytest", "hypothesis"],
    noarchive=False,
)
pyz = PYZ(a.pure)  # noqa: F821
exe = EXE(  # noqa: F821
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="acaStrat",
    console=True,  # fenêtre de texte : adresses affichées, fermer la fenêtre arrête le serveur
    upx=False,
)
COLLECT(exe, a.binaries, a.datas, strip=False, upx=False, name="acaStrat")  # noqa: F821
