import contextlib
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from little_generals import host
from little_generals.control import Control
from little_generals.settings import LOCATION, MOVED, NAME, chosen_dir, home_dir

DATA = (*MOVED, "bot.lock", "schedule.log", "selftest.txt", "task.xml", LOCATION)
BUNDLE = f"local.{NAME}"
TRACES = (
    f"Caches/{BUNDLE}",
    f"HTTPStorages/{BUNDLE}",
    f"HTTPStorages/{BUNDLE}.binarycookies",
    f"Preferences/{BUNDLE}.plist",
    f"Saved Application State/{BUNDLE}.savedState",
    f"WebKit/{BUNDLE}",
)
REMOVE_AFTER_EXIT = 'while kill -0 "$0" 2>/dev/null; do sleep 0.2; done; rm -rf "$@"'


def delete_data() -> None:
    chosen = chosen_dir()
    for folder in {home_dir(), *([chosen] if chosen and chosen.is_dir() else [])}:
        for name in DATA:
            item = folder / name
            if item.is_dir() and not item.is_symlink():
                shutil.rmtree(item)
            else:
                item.unlink(missing_ok=True)
        with contextlib.suppress(OSError):
            folder.rmdir()


def clean(data: bool) -> None:
    Control().stop()
    if host.is_scheduled() and host.schedule_is_packaged():
        host.unschedule()
    host.close_other_copies()
    if data:
        delete_data()


def leave(data: bool) -> None:
    program = host.installation()
    if program is None:
        raise host.HostError("this copy was not installed; delete its folder")
    if host.WINDOWS:
        arguments = [str(program), "/SILENT", *(["/DELETEDATA"] if data else [])]
        subprocess.Popen(arguments, cwd=tempfile.gettempdir(), creationflags=host.NO_WINDOW)
        return
    if data:
        delete_data()
    library = Path.home() / "Library"
    leftovers = [str(program), *(str(library / trace) for trace in TRACES)]
    subprocess.run(["defaults", "delete", BUNDLE], capture_output=True)
    subprocess.Popen(
        ["/bin/sh", "-c", REMOVE_AFTER_EXIT, str(os.getpid()), *leftovers],
        cwd="/",
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        start_new_session=True,
    )


def run(data: bool) -> int:
    try:
        if host.installation() is None:
            raise host.HostError("this copy was not installed; delete its folder")
        if not host.WINDOWS:
            clean(data=False)
        leave(data)
    except (host.HostError, OSError) as error:
        print(error, file=sys.stderr)
        return 1
    return 0
