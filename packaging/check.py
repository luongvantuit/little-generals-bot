import os
import subprocess
import sys
import tempfile
from pathlib import Path

dist = Path(__file__).resolve().parent.parent / "dist"
if sys.platform == "darwin":
    program = dist / "Little Generals Bot.app" / "Contents" / "MacOS" / "little-generals-bot"
else:
    program = dist / "little-generals-bot" / "little-generals-bot.exe"

with tempfile.TemporaryDirectory() as home:
    environment = {**os.environ, "LITTLE_GENERALS_HOME": home}
    subprocess.run([str(program), "selftest"], env=environment, check=True, timeout=180)
    report = (Path(home) / "selftest.txt").read_text(encoding="utf-8")
print(report)
sys.exit(0 if report.startswith("ok") else 1)
