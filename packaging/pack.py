import subprocess
import sys
import zipfile
from pathlib import Path

dist = Path(__file__).resolve().parent.parent / "dist"
target = dist / f"little-generals-bot-{sys.argv[1]}.zip"
target.unlink(missing_ok=True)
if sys.platform == "darwin":
    app = dist / "Little Generals Bot.app"
    subprocess.run(["ditto", "-c", "-k", "--keepParent", str(app), str(target)], check=True)
else:
    folder = dist / "little-generals-bot"
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(folder.rglob("*")):
            archive.write(path, path.relative_to(dist))
print(target)
