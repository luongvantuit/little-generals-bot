import sys
import threading
from dataclasses import asdict
from pathlib import Path

import webview

from little_generals import host, speech, uninstall, update
from little_generals.control import Control
from little_generals.messages import Problem, message_of
from little_generals.settings import Settings

SIZE = (920, 620)
SMALLEST = (800, 560)
CLOSE_AFTER = 0.5


def page() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys._MEIPASS) / "ui" / "index.html"
    return Path(__file__).resolve().parent.parent / "ui" / "dist" / "index.html"


def answer(action, *arguments) -> dict:
    try:
        return {"value": action(*arguments), "error": None}
    except (Problem, OSError) as error:
        return {"value": None, "error": asdict(message_of(error))}


class Bridge:
    def __init__(self, control: Control) -> None:
        self._control = control
        self._window = None
        self._after = None

    def state(self) -> dict:
        return answer(
            lambda: {**asdict(self._control.status()), "log": [asdict(entry) for entry in self._control.log()]}
        )

    def start(self, mode: str, only: list[str] | None = None) -> dict:
        return answer(self._control.start, mode, 0, tuple(only or ()))

    def stop(self) -> dict:
        return answer(self._control.stop)

    def save(self, changes: dict) -> dict:
        return answer(self._control.save, changes)

    def speak(self, language: str) -> dict:
        return answer(self._speak, language)

    def _speak(self, language: str) -> None:
        if Settings.load().language != language:
            self._control.save({"language": language})
        self._window.set_title(speech.title())

    def automatic(self, mode: str, enabled: bool) -> dict:
        return answer(self._control.set_auto, mode, enabled)

    def install_adb(self) -> dict:
        return answer(self._control.install_adb)

    def go_wireless(self) -> dict:
        return answer(self._control.go_wireless)

    def detect(self) -> dict:
        return answer(lambda: [asdict(emulator) for emulator in self._control.detect()])

    def move(self, folder: str) -> dict:
        return answer(self._control.move, folder)

    def check_update(self) -> dict:
        return answer(self._control.check_update)

    def update(self) -> dict:
        return answer(self._update)

    def _update(self) -> None:
        ready = self._control.prepare_update()
        self._after = lambda: update.install(ready, reopen=True)
        threading.Timer(CLOSE_AFTER, self._window.destroy).start()

    def uninstall(self, data: bool) -> dict:
        return answer(self._uninstall, data)

    def _uninstall(self, data: bool) -> None:
        if not host.WINDOWS:
            uninstall.clean(data=False)
        self._after = lambda: uninstall.leave(data)
        threading.Timer(CLOSE_AFTER, self._window.destroy).start()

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
    control = Control()
    control.watch_updates()
    bridge = Bridge(control)
    bridge._window = webview.create_window(
        speech.title(),
        str(page()),
        js_api=bridge,
        width=SIZE[0],
        height=SIZE[1],
        min_size=SMALLEST,
        text_select=True,
    )
    webview.start(http_server=True)
    if bridge._after:
        bridge._after()
