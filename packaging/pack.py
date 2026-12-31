import os
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

from PIL import Image

root = Path(__file__).resolve().parent.parent
dist = root / "dist"
build = root / "build"
target = sys.argv[1]

TITLE = "Little Generals Bot"
WINDOW = (540, 380)
APP_AT, FOLDER_AT = (140, 170), (400, 170)
PAPER = "#eceefc"


def disk_image() -> None:
    import dmgbuild

    app = dist / f"{TITLE}.app"
    dmgbuild.build_dmg(
        str(dist / f"little-generals-bot-{target}.dmg"),
        TITLE,
        settings={
            "files": [str(app)],
            "symlinks": {"Applications": "/Applications"},
            "icon": str(next((app / "Contents" / "Resources").glob("*.icns"))),
            "window_rect": ((200, 200), WINDOW),
            "icon_locations": {app.name: APP_AT, "Applications": FOLDER_AT},
            "icon_size": 112,
            "text_size": 13,
            "format": "UDZO",
        },
    )


def installer() -> None:
    version = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))["project"]["version"]
    icon = Image.open(root / "packaging" / "icon.png").convert("RGBA")
    icon.save(build / "icon.ico", sizes=[(size, size) for size in (16, 32, 48, 256)])
    for name, size, side in (("side", (328, 628), 240), ("corner", (116, 116), 108)):
        panel = Image.new("RGB", size, PAPER)
        small = icon.resize((side, side), Image.Resampling.LANCZOS)
        panel.paste(small, ((size[0] - side) // 2, (size[1] - side) // 2), small)
        panel.save(build / f"{name}.bmp")
    installed = Path(os.environ.get("PROGRAMFILES(X86)", "")) / "Inno Setup 6" / "ISCC.exe"
    compiler = shutil.which("iscc") or str(installed)
    script = str(root / "packaging" / "installer.iss")
    subprocess.run([compiler, "/Q", f"/DVersion={version}", f"/DTarget={target}", script], check=True)


build.mkdir(exist_ok=True)
if sys.platform == "darwin":
    disk_image()
else:
    installer()
