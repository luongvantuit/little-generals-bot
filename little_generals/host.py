import contextlib
import logging
import os
import plistlib
import re
import shutil
import subprocess
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import TextIO
from xml.sax.saxutils import escape

from little_generals.messages import Problem, message_of
from little_generals.settings import NAME, Settings, home_dir

MACOS = sys.platform == "darwin"
WINDOWS = sys.platform == "win32"

LAUNCH_AGENTS = Path.home() / "Library" / "LaunchAgents"
PLAYER = "HD-Player.exe" if WINDOWS else "BlueStacks"
LOCKED_BYTE = 1 << 20
KEEP_SYSTEM_AND_DISPLAY_ON = 0x80000003
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)
UNINSTALLER = "unins000.exe"

TASK = """<?xml version="1.0" encoding="UTF-16"?>
<Task version="1.2" xmlns="http://schemas.microsoft.com/windows/2004/02/mit/task">
  <Triggers>
{triggers}
  </Triggers>
  <Settings>
    <MultipleInstancesPolicy>IgnoreNew</MultipleInstancesPolicy>
    <DisallowStartIfOnBatteries>false</DisallowStartIfOnBatteries>
    <StopIfGoingOnBatteries>false</StopIfGoingOnBatteries>
    <WakeToRun>true</WakeToRun>
    <ExecutionTimeLimit>PT3H</ExecutionTimeLimit>
  </Settings>
  <Actions>
    <Exec>
      <Command>{command}</Command>
      <Arguments>{arguments}</Arguments>
      <WorkingDirectory>{directory}</WorkingDirectory>
    </Exec>
  </Actions>
</Task>
"""

WINDOWS_ADBS = (
    "LDPlayer/LDPlayer*/adb.exe",
    "Program Files/Netease/MuMu*/shell/adb.exe",
    "Program Files/Netease/MuMu*/nx_main/adb.exe",
    "Program Files*/Nox/bin/nox_adb.exe",
    "Program Files/Microvirt/MEmu/adb.exe",
)

TRIGGER = """    <CalendarTrigger>
      <StartBoundary>{start}</StartBoundary>
      <ScheduleByDay><DaysInterval>1</DaysInterval></ScheduleByDay>
    </CalendarTrigger>"""

log = logging.getLogger("bot")


class HostError(Problem):
    pass


def _registry(name: str, default: str) -> Path:
    import winreg

    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\BlueStacks_nxt") as key:
            return Path(winreg.QueryValueEx(key, name)[0])
    except OSError:
        return Path(default)


def _install_dir() -> Path:
    return _registry("InstallDir", r"C:\Program Files\BlueStacks_nxt")


def known_adbs() -> list[Path]:
    home = Path.home()
    if MACOS:
        return [
            Path("/Applications/BlueStacks.app/Contents/MacOS/hd-adb"),
            *Path("/Applications").glob("MuMuPlayer*.app/Contents/**/tools/adb"),
            *Path("/Applications").glob("NoxAppPlayer.app/Contents/MacOS/adb"),
            home / "Library/Android/sdk/platform-tools/adb",
            Path("/opt/homebrew/bin/adb"),
            Path("/usr/local/bin/adb"),
        ]
    if WINDOWS:
        drives = [Path(f"{letter}:/") for letter in "CDE"]
        found = [_install_dir() / "HD-Adb.exe"]
        for drive in drives:
            for pattern in WINDOWS_ADBS:
                with contextlib.suppress(OSError):
                    found.extend(drive.glob(pattern))
        return [*found, home / "AppData/Local/Android/Sdk/platform-tools/adb.exe"]
    return [Path("/usr/bin/adb"), home / "Android/Sdk/platform-tools/adb"]


def own_adb() -> Path:
    return home_dir() / "platform-tools" / ("adb.exe" if WINDOWS else "adb")


def has_adb() -> bool:
    try:
        return bool(adb_path())
    except HostError:
        return False


def adb_path() -> str:
    if chosen := Settings.load().adb:
        if not Path(chosen).exists():
            raise HostError("problem.chosen_adb_missing", path=chosen)
        return chosen
    found = next((str(path) for path in (*known_adbs(), own_adb()) if path.exists()), None) or shutil.which("adb")
    if not found:
        raise HostError("problem.adb_missing")
    return found


def _settings() -> str:
    if MACOS:
        path = Path("/Users/Shared/Library/Application Support/BlueStacks/bluestacks.conf")
    elif WINDOWS:
        path = _registry("UserDefinedDir", r"C:\ProgramData\BlueStacks_nxt") / "bluestacks.conf"
    else:
        return ""
    return path.read_text(encoding="utf-8", errors="replace") if path.exists() else ""


def instance() -> str:
    if chosen := Settings.load().instance:
        return chosen
    names = sorted(set(re.findall(r"^bst\.instance\.(\w+)\.", _settings(), re.MULTILINE)))
    if len(names) > 1:
        raise HostError("problem.several_instances", names=names)
    return names[0] if names else ""


def bluestacks_serial() -> str:
    key = rf'bst\.instance\.{re.escape(instance())}\.status\.adb_port="(\d+)"'
    found = re.search(key, _settings())
    return f"127.0.0.1:{found.group(1) if found else 5555}"


def is_bluestacks() -> bool:
    return not Settings.load().serial and bool(_settings())


def emulator_running() -> bool:
    if WINDOWS:
        listed = subprocess.run(
            ["tasklist", "/FI", f"IMAGENAME eq {PLAYER}"],
            capture_output=True,
            text=True,
            errors="replace",
            creationflags=NO_WINDOW,
        )
        return PLAYER.lower() in listed.stdout.lower()
    if MACOS:
        return subprocess.run(["pgrep", "-x", PLAYER], capture_output=True).returncode == 0
    return False


def open_emulator() -> None:
    if MACOS:
        subprocess.run(["open", "-a", "BlueStacks", "--args", "--instance", instance()])
    elif WINDOWS:
        player = _install_dir() / PLAYER
        if not player.exists():
            raise HostError("problem.bluestacks_missing", path=str(player))
        subprocess.Popen([str(player), "--instance", instance()])
    else:
        raise HostError("problem.open_by_hand")


def quit_emulator(force: bool = False) -> None:
    if WINDOWS:
        subprocess.run(
            ["taskkill", *(["/F"] if force else []), "/IM", PLAYER], capture_output=True, creationflags=NO_WINDOW
        )
    elif MACOS:
        subprocess.run(["pkill", *(["-9"] if force else []), "-x", PLAYER])


def notify(title: str, message: str) -> None:
    if MACOS:
        script = "on run a\ndisplay notification (item 2 of a) with title (item 1 of a)\nend run"
        subprocess.run(["osascript", "-e", script, title, message], capture_output=True)
    elif WINDOWS:
        script = (
            "Add-Type -AssemblyName System.Windows.Forms, System.Drawing;"
            "$n = New-Object System.Windows.Forms.NotifyIcon;"
            "$n.Icon = [System.Drawing.SystemIcons]::Information; $n.Visible = $true;"
            "$n.ShowBalloonTip(10000, $env:BOT_TITLE, $env:BOT_MESSAGE, 'Info');"
            "Start-Sleep 10; $n.Dispose()"
        )
        subprocess.Popen(
            ["powershell", "-NoProfile", "-Command", script],
            env={**os.environ, "BOT_TITLE": title, "BOT_MESSAGE": message},
            creationflags=NO_WINDOW,
        )
    elif shutil.which("notify-send"):
        subprocess.run(["notify-send", title, message], capture_output=True)


def stay_awake() -> None:
    if WINDOWS:
        import ctypes

        ctypes.windll.kernel32.SetThreadExecutionState(KEEP_SYSTEM_AND_DISPLAY_ON)


def try_lock(file: TextIO) -> bool:
    try:
        if WINDOWS:
            import msvcrt

            file.seek(LOCKED_BYTE)
            msvcrt.locking(file.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl

            fcntl.flock(file, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        return False
    return True


def command(*arguments: str) -> list[str]:
    if getattr(sys, "frozen", False):
        return [sys.executable, *arguments]
    return [sys.executable, "-m", "little_generals", *arguments]


def read_only(path: Path) -> bool:
    return bool(os.statvfs(path).f_flag & os.ST_RDONLY)


def installation() -> Path | None:
    if not getattr(sys, "frozen", False):
        return None
    program = Path(sys.executable)
    if WINDOWS:
        uninstaller = program.with_name(UNINSTALLER)
        return uninstaller if uninstaller.exists() else None
    app = program.parents[2]
    if not MACOS or app.suffix != ".app" or read_only(app) or not os.access(app.parent, os.W_OK):
        return None
    return app


def close_other_copies() -> None:
    if WINDOWS and getattr(sys, "frozen", False):
        for name in (NAME, f"{NAME}-cli"):
            subprocess.run(
                ["taskkill", "/F", "/IM", f"{name}.exe", "/FI", f"PID ne {os.getpid()}"],
                capture_output=True,
                creationflags=NO_WINDOW,
            )


def work_dir() -> Path:
    return home_dir() if getattr(sys, "frozen", False) else Path(__file__).resolve().parent.parent


def launch_agent(starts: list[datetime], arguments: list[str], directory: Path) -> tuple[Path, dict]:
    label = f"local.{NAME}"
    output = str(home_dir() / "schedule.log")
    return LAUNCH_AGENTS / f"{label}.plist", {
        "Label": label,
        "ProgramArguments": ["/usr/bin/caffeinate", "-dims", *arguments],
        "WorkingDirectory": str(directory),
        "StartCalendarInterval": [{"Hour": start.hour, "Minute": start.minute} for start in starts],
        "StandardOutPath": output,
        "StandardErrorPath": output,
    }


def windows_task(starts: list[datetime], arguments: list[str], directory: Path) -> str:
    return TASK.format(
        triggers="\n".join(TRIGGER.format(start=start.strftime("%Y-%m-%dT%H:%M:%S")) for start in starts),
        command=escape(arguments[0]),
        arguments=escape(subprocess.list2cmdline(arguments[1:])),
        directory=escape(str(directory)),
    )


def _rehearse(domain: str, content: dict, arguments: list[str]) -> None:
    at = datetime.now() + timedelta(minutes=1 if datetime.now().second < 50 else 2)
    label = f"{content['Label']}.rehearsal"
    trial = {
        **content,
        "Label": label,
        "ProgramArguments": [*content["ProgramArguments"][:2], *arguments],
        "StartCalendarInterval": {"Hour": at.hour, "Minute": at.minute},
    }
    path = home_dir() / f"{label}.plist"
    path.write_bytes(plistlib.dumps(trial))
    subprocess.run(["launchctl", "bootout", f"{domain}/{label}"], capture_output=True)
    subprocess.run(["launchctl", "bootstrap", domain, str(path)], check=True, capture_output=True)
    state = ""
    try:
        while datetime.now() < at + timedelta(minutes=4):
            time.sleep(1)
            state = subprocess.run(["launchctl", "print", f"{domain}/{label}"], capture_output=True, text=True).stdout
            if "last exit code = 0" in state:
                return
            if "last exit code = " in state and "(never exited)" not in state:
                break
        raise HostError("problem.launchd_run", state=state)
    finally:
        subprocess.run(["launchctl", "bootout", f"{domain}/{label}"], capture_output=True)
        path.unlink(missing_ok=True)


def schedule(starts: list[datetime]) -> str:
    times = " and ".join(f"{start:%H:%M}" for start in starts)
    arguments, directory = command("scheduled"), work_dir()
    if MACOS:
        if getattr(sys, "frozen", False) and read_only(Path(sys.executable)):
            raise HostError("problem.not_in_applications")
        domain = f"gui/{os.getuid()}"
        path, content = launch_agent(starts, arguments, directory)
        LAUNCH_AGENTS.mkdir(parents=True, exist_ok=True)
        subprocess.run(["launchctl", "bootout", f"{domain}/{content['Label']}"], capture_output=True)
        path.write_bytes(plistlib.dumps(content))
        try:
            subprocess.run(["launchctl", "bootstrap", domain, str(path)], check=True, capture_output=True)
            _rehearse(domain, content, command("calendar"))
        except (subprocess.CalledProcessError, HostError) as error:
            unschedule()
            raise HostError("problem.launchd_refused", reason=message_of(error)) from error
        return f"every day at {times}, rehearsed through launchd"
    if WINDOWS:
        path = home_dir() / "task.xml"
        path.write_text(windows_task(starts, arguments, directory), encoding="utf-16")
        try:
            created = subprocess.run(
                ["schtasks", "/Create", "/F", "/TN", NAME, "/XML", str(path)],
                capture_output=True,
                text=True,
                errors="replace",
                creationflags=NO_WINDOW,
            )
        finally:
            path.unlink()
        if created.returncode:
            raise HostError("problem.task_refused", reason=created.stderr.strip())
        return f"every day at {times} through Task Scheduler"
    raise HostError(
        "problem.crontab_add",
        lines="\n".join(
            f"{start.minute} {start.hour} * * * cd '{directory}' && {subprocess.list2cmdline(arguments)}"
            for start in starts
        ),
    )


def unschedule() -> str:
    if MACOS:
        label = f"local.{NAME}"
        subprocess.run(["launchctl", "bootout", f"gui/{os.getuid()}/{label}"], capture_output=True)
        (LAUNCH_AGENTS / f"{label}.plist").unlink(missing_ok=True)
    elif WINDOWS:
        subprocess.run(["schtasks", "/Delete", "/F", "/TN", NAME], capture_output=True, creationflags=NO_WINDOW)
    else:
        raise HostError("problem.crontab_remove")
    return "off"


def is_scheduled() -> bool:
    if MACOS:
        return (LAUNCH_AGENTS / f"local.{NAME}.plist").exists()
    if WINDOWS:
        found = subprocess.run(["schtasks", "/Query", "/TN", NAME], capture_output=True, creationflags=NO_WINDOW)
        return found.returncode == 0
    return False


def schedule_is_packaged() -> bool:
    if MACOS:
        job = plistlib.loads((LAUNCH_AGENTS / f"local.{NAME}.plist").read_bytes())
        return any(Path(argument).name.startswith(NAME) for argument in job["ProgramArguments"])
    if WINDOWS:
        found = subprocess.run(
            ["schtasks", "/Query", "/TN", NAME, "/XML"],
            capture_output=True,
            text=True,
            errors="replace",
            creationflags=NO_WINDOW,
        )
        return re.search(rf"{NAME}(-cli)?\.exe\"?</Command>", found.stdout) is not None
    return False
