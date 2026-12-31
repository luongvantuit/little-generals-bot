import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

dist = Path(__file__).resolve().parent.parent / "dist"
if len(sys.argv) > 1:
    folder = Path(sys.argv[1])
elif sys.platform == "darwin":
    folder = dist / "Little Generals Bot.app" / "Contents" / "MacOS"
else:
    folder = dist / "little-generals-bot"
program = folder / f"little-generals-bot{'.exe' if sys.platform == 'win32' else ''}"

with tempfile.TemporaryDirectory() as home:
    environment = {**os.environ, "LITTLE_GENERALS_HOME": home}
    subprocess.run([str(program), "selftest"], env=environment, timeout=180)
    report = (Path(home) / "selftest.txt").read_text(encoding="utf-8")
print(report)
if report != "ok":
    sys.exit(1)

terminal = program.with_name(f"little-generals-bot-cli{program.suffix}")
ask = {
    "jsonrpc": "2.0",
    "id": 1,
    "method": "initialize",
    "params": {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "check", "version": "1"}},
}
with tempfile.TemporaryDirectory() as home:
    answer = subprocess.run(
        [str(terminal), "mcp"],
        input=json.dumps(ask) + "\n",
        env={**os.environ, "LITTLE_GENERALS_HOME": home},
        capture_output=True,
        text=True,
        timeout=60,
    )
print(answer.stdout[:300], answer.stderr[-500:])
if '"serverInfo"' not in answer.stdout:
    sys.exit(1)

with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as home:
    environment = {**os.environ, "LITTLE_GENERALS_HOME": home}
    got = subprocess.run(
        [str(terminal), "get-adb"], env=environment, capture_output=True, text=True, check=True, timeout=120
    )
    print(subprocess.run([got.stdout.strip(), "version"], capture_output=True, text=True, check=True).stdout)
