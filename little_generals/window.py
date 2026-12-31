import sys
from dataclasses import asdict
from pathlib import Path

import webview

from little_generals.control import Control, ControlError
from little_generals.host import HostError

SIZE = (1120, 740)
SMALLEST = (980, 680)


def page() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys._MEIPASS) / "ui" / "index.html"
    return Path(__file__).resolve().parent.parent / "ui" / "dist" / "index.html"


def answer(action, *arguments) -> dict:
    try:
        return {"value": action(*arguments), "error": ""}
    except (ControlError, HostError, OSError) as error:
        return {"value": None, "error": str(error)}


class Bridge:
    def __init__(self, control: Control) -> None:
        self._control = control
        self._window = None

    def state(self) -> dict:
        return answer(lambda: {**asdict(self._control.status()), "log": self._control.log()})

    def photo(self, name: str) -> dict:
        return answer(self._control.photo, name)

    def start(self, task: str) -> dict:
        return answer(self._control.start, task)

    def stop(self) -> dict:
        return answer(self._control.stop)

    def save(self, changes: dict) -> dict:
        return answer(self._control.save, changes)

    def schedule(self, enabled: bool) -> dict:
        return answer(self._control.set_schedule, enabled)

    def detect(self) -> dict:
        return answer(lambda: [asdict(emulator) for emulator in self._control.detect()])

    def move(self, folder: str) -> dict:
        return answer(self._control.move, folder)

    def choose_folder(self) -> dict:
        return answer(self._choose, webview.FileDialog.FOLDER)

    def choose_file(self) -> dict:
        return answer(self._choose, webview.FileDialog.OPEN)

    def _choose(self, kind) -> str:
        chosen = self._window.create_file_dialog(kind)
        return str(chosen[0]) if chosen else ""


def show() -> None:
    if not page().exists():
        raise SystemExit("the window is not built yet; run: pnpm --dir ui install && pnpm --dir ui build")
    bridge = Bridge(Control())
    bridge._window = webview.create_window(
        "Little Generals Bot",
        str(page()),
        js_api=bridge,
        width=SIZE[0],
        height=SIZE[1],
        min_size=SMALLEST,
        text_select=True,
    )
    webview.start(http_server=True)
