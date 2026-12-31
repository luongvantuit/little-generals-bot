import os
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

root = Path(__file__).resolve().parent.parent
dist = root / "dist"
build = root / "build"
target = sys.argv[1]

TITLE = "Little Generals Bot"
FONT = "/System/Library/Fonts/Supplemental/Arial.ttf"
DROP = (
    ("Kéo app vào thư mục Applications để cài đặt", 17, "#1c1917"),
    ("Drag the app onto Applications", 13, "#78716c"),
)
WINDOW = (600, 380)
APP_AT, FOLDER_AT = (160, 170), (440, 170)
PAPER = "#faf7f2"


def backdrop(scale: int) -> Image.Image:
    image = Image.new("RGB", (WINDOW[0] * scale, WINDOW[1] * scale), PAPER)
    draw = ImageDraw.Draw(image)
    y = APP_AT[1] * scale
    draw.line([(262 * scale, y), (330 * scale, y)], "#d97706", 5 * scale)
    draw.polygon([(326 * scale, y - 13 * scale), (346 * scale, y), (326 * scale, y + 13 * scale)], "#d97706")
    for (text, size, colour), top in zip(DROP, (290, 318), strict=True):
        font = ImageFont.truetype(FONT, size * scale)
        draw.text((WINDOW[0] * scale / 2, top * scale), text, colour, font, anchor="mm")
    return image


def disk_image() -> None:
    import dmgbuild

    app = dist / f"{TITLE}.app"
    background = build / "backdrop.png"
    backdrop(1).save(background)
    backdrop(2).save(build / "backdrop@2x.png")
    dmgbuild.build_dmg(
        str(dist / f"little-generals-bot-{target}.dmg"),
        TITLE,
        settings={
            "files": [str(app)],
            "symlinks": {"Applications": "/Applications"},
            "icon": str(next((app / "Contents" / "Resources").glob("*.icns"))),
            "background": str(background),
            "window_rect": ((200, 200), (WINDOW[0], WINDOW[1] + 28)),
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
