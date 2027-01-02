import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

MACOS = sys.platform == "darwin"
NAME = "little-generals-bot"
TITLE = "Little Generals Bot"
APPLICATIONS = Path(tempfile.gettempdir()).resolve() / "applications"
WAIT = 120

root = Path(__file__).resolve().parent.parent
package = root / "dist" / f"{NAME}-{sys.argv[1]}{'.dmg' if MACOS else '-setup.exe'}"
if MACOS:
    program = APPLICATIONS / f"{TITLE}.app"
    terminal = program / "Contents" / "MacOS" / f"{NAME}-cli"
else:
    program = Path(os.environ["LOCALAPPDATA"]) / "Programs" / TITLE
    terminal = program / f"{NAME}-cli.exe"
    shortcut = Path(os.environ["APPDATA"]) / "Microsoft" / "Windows" / "Start Menu" / "Programs" / f"{TITLE}.lnk"


def install() -> None:
    if not MACOS:
        subprocess.run(
            [str(package), "/VERYSILENT", "/LANG=en", "/SUPPRESSMSGBOXES", "/NORESTART"], check=True, timeout=300
        )
        assert shortcut.exists(), "no Start menu entry"
        return
    APPLICATIONS.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as volume:
        subprocess.run(["hdiutil", "attach", "-nobrowse", "-mountpoint", volume, str(package)], check=True)
        try:
            assert (Path(volume) / "Applications").is_symlink()
            source = str(Path(volume) / program.name)
            refused = subprocess.run([f"{source}/Contents/MacOS/{NAME}-cli", "uninstall"], capture_output=True)
            assert refused.returncode == 1, "a disk image is not an installation"
            subprocess.run(["ditto", source, str(program)], check=True)
        finally:
            subprocess.run(["hdiutil", "detach", "-force", volume], check=True)


def uninstall(*arguments: str) -> None:
    subprocess.run([str(terminal), "uninstall", *arguments], check=True, timeout=120)
    deadline = time.monotonic() + WAIT
    while program.exists() and time.monotonic() < deadline:
        time.sleep(0.5)
    left = [str(path) for path in program.rglob("*")][:20] if program.exists() else []
    assert not program.exists(), f"left behind: {left}"
    assert MACOS or not shortcut.exists(), "the Start menu entry was left behind"


def made() -> int:
    try:
        return (terminal if MACOS else terminal.with_name("_internal")).stat().st_ino
    except FileNotFoundError:
        return 0


def update() -> None:
    before = made()
    subprocess.run([str(terminal), "update", "--package", str(package)], check=True, timeout=300)
    deadline = time.monotonic() + WAIT
    while made() in (0, before) and time.monotonic() < deadline:
        time.sleep(0.5)
    assert made() not in (0, before), "the update did not replace the app"
    while not MACOS and setup_runs() and time.monotonic() < deadline:
        time.sleep(0.5)


def setup_runs() -> bool:
    listed = subprocess.run(["tasklist", "/FI", f"IMAGENAME eq {package.name}"], capture_output=True, text=True)
    return package.name[:20].lower() in listed.stdout.lower()


def scheduled() -> bool:
    asked = ["launchctl", "print", f"gui/{os.getuid()}/local.{NAME}"] if MACOS else ["schtasks", "/Query", "/TN", NAME]
    return subprocess.run(asked, capture_output=True).returncode == 0


with tempfile.TemporaryDirectory() as parent:
    home = Path(parent) / "home"
    os.environ["LITTLE_GENERALS_HOME"] = str(home)
    install()
    install()
    update()
    subprocess.run([sys.executable, str(root / "packaging" / "check.py"), str(terminal.parent)], check=True)
    if "--schedule" in sys.argv:
        subprocess.run([str(terminal), "schedule", "on"], check=True, timeout=400)
        assert scheduled(), "the daily start was not added"
    uninstall()
    assert not scheduled(), "the daily start was left behind"
    assert home.exists(), "the data was deleted without asking"
    install()
    uninstall("--data")
    assert not home.exists(), f"data left behind: {list(home.rglob('*'))}"
print("installed, updated and removed cleanly")
