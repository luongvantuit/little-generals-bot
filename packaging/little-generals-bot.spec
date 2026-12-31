import sys
from pathlib import Path

from PyInstaller.utils.hooks import collect_data_files

root = Path(SPECPATH).parent
NAME = "little-generals-bot"

analysis = Analysis(
    [str(root / "packaging" / "main.py")],
    pathex=[str(root)],
    datas=collect_data_files("rapidocr"),
    hiddenimports=["rapidocr.inference_engine.onnxruntime"],
)
program = EXE(PYZ(analysis.pure), analysis.scripts, exclude_binaries=True, name=NAME, console=False)
folder = COLLECT(program, analysis.binaries, analysis.datas, name=NAME)
if sys.platform == "darwin":
    BUNDLE(folder, name="Little Generals Bot.app", bundle_identifier=f"local.{NAME}")
