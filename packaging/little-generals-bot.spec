import sys
import tomllib
from pathlib import Path

from PyInstaller.utils.hooks import collect_data_files

root = Path(SPECPATH).parent
NAME = "little-generals-bot"
version = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))["project"]["version"]
icon = str(root / "packaging" / "icon.png")
page = root / "ui" / "dist"
if not (page / "index.html").exists():
    raise SystemExit("build the window first: pnpm --dir ui install && pnpm --dir ui build")

datas = collect_data_files("rapidocr")
if sys.platform == "darwin":
    datas += [(str(root / "packaging" / f"{name}.lproj"), f"{name}.lproj") for name in ("en", "vi")]
datas += [(str(root / "little_generals" / "starter.npz"), "little_generals")]
datas += [(str(root / "ui" / "messages"), "messages")]
datas += [(str(path), str(Path("ui") / path.parent.relative_to(page))) for path in page.rglob("*") if path.is_file()]

analysis = Analysis(
    [str(root / "packaging" / "main.py")],
    pathex=[str(root)],
    datas=datas,
    hiddenimports=["rapidocr.inference_engine.onnxruntime"],
    excludes=["tkinter"],
)
archive = PYZ(analysis.pure)
window = EXE(archive, analysis.scripts, exclude_binaries=True, name=NAME, icon=icon, console=False)
terminal = EXE(archive, analysis.scripts, exclude_binaries=True, name=f"{NAME}-cli", icon=icon, console=True)
folder = COLLECT(window, terminal, analysis.binaries, analysis.datas, name=NAME)
if sys.platform == "darwin":
    BUNDLE(
        folder,
        name="Little Generals Bot.app",
        icon=icon,
        bundle_identifier=f"local.{NAME}",
        version=version,
        info_plist={"LSBackgroundOnly": False, "LSHasLocalizedDisplayName": True, "CFBundleDevelopmentRegion": "en"},
    )
