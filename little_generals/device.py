import contextlib
import logging
import shutil
import subprocess
import time
from datetime import datetime
from pathlib import Path

from PIL import Image

from little_generals import emulators, host
from little_generals.frame import WIDTH, Frame
from little_generals.settings import data_dir

GAME = emulators.GAME
SHOTS_KEPT = 40
LOOKS = 5
LOW_DISK_GB = 5
log = logging.getLogger("bot")


class DeviceError(Exception):
    pass


class Device:
    def __init__(self) -> None:
        self.adb = host.adb_path()
        self.serial = emulators.choose_serial()
        self.scale = 0.0
        self.left = 0
        self.size: tuple[int, int] | None = None

    def _adb(self, *arguments: str, timeout: float = 20) -> bytes:
        try:
            return subprocess.run(
                [self.adb, *arguments], capture_output=True, timeout=timeout, creationflags=host.NO_WINDOW
            ).stdout
        except subprocess.TimeoutExpired:
            return b""

    def shell(self, *arguments: str) -> str:
        return self._adb("-s", self.serial, "shell", *arguments, timeout=8).decode(errors="replace").strip()

    def booted(self) -> bool:
        self.serial = emulators.choose_serial()
        for _ in range(2):
            if ":" in self.serial:
                self._adb("connect", self.serial, timeout=5)
            if self.shell("getprop", "sys.boot_completed") == "1":
                return True
            if ":" in self.serial:
                self._adb("disconnect", self.serial, timeout=5)
        return False

    def close_emulator(self) -> None:
        if not host.is_bluestacks():
            return
        host.quit_emulator()
        for _ in range(15):
            if not host.emulator_running():
                break
            time.sleep(1)
        else:
            host.quit_emulator(force=True)
        log.info("emulator closed")

    def ensure_emulator(self, timeout: float = 280) -> None:
        if self.booted():
            return
        if not host.is_bluestacks():
            raise DeviceError(f"no emulator answers at {self.serial}; open it and turn adb on")
        free = shutil.disk_usage(Path.home()).free / 1e9
        if free < LOW_DISK_GB:
            log.warning("only %.1f GB free on the system disk, the emulator may hang", free)
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            if host.emulator_running():
                log.info("the emulator does not answer, reopening it")
                self.close_emulator()
            log.info("opening the emulator")
            host.open_emulator()
            patience = min(deadline, time.monotonic() + 90)
            while time.monotonic() < patience:
                if self.booted():
                    return
                time.sleep(2)
        raise DeviceError("the emulator did not start, or adb is turned off")

    def game_in_front(self) -> bool:
        return GAME in self.shell("dumpsys activity activities | grep -i resumedActivity")

    def ensure_game(self, timeout: float = 120) -> None:
        self.ensure_emulator()
        if not self.shell("pm", "path", GAME):
            raise DeviceError("the game is not installed in this emulator")
        deadline = time.monotonic() + timeout
        while not self.game_in_front():
            if time.monotonic() > deadline:
                raise DeviceError("the game did not open")
            log.info("opening the game")
            self.shell("monkey", "-p", GAME, "-c", "android.intent.category.LAUNCHER", "1")
            time.sleep(2)

    def restart_game(self) -> None:
        self.ensure_emulator()
        self.shell("am", "force-stop", GAME)
        self.ensure_game()

    def look(self, top: float = 0) -> Frame:
        if top and self.size:
            width, height = self.size
            first = int(height * top)
            rows = self._adb(
                "-s", self.serial, "exec-out", f"screencap | tail -c {(height - first) * width * 4}", timeout=5
            )
            with contextlib.suppress(ValueError):
                return Frame.from_lower_rows(rows, self.size, first)
        for attempt in range(LOOKS):
            try:
                frame = Frame.from_screencap(self._adb("-s", self.serial, "exec-out", "screencap"))
            except ValueError:
                time.sleep(0.5)
                continue
            sideways = frame.screen[0] > frame.screen[1]
            if sideways and self.size != frame.screen and (attempt < LOOKS - 1 or not self.game_in_front()):
                time.sleep(0.5)
                continue
            self.scale, self.left, self.size = frame.scale, frame.left, frame.screen
            return frame
        raise DeviceError("no usable screenshot of the game from the emulator")

    def profile_name(self) -> str:
        frame = self.look()
        maker = "".join(c for c in self.shell("getprop", "ro.product.model").lower() if c.isalnum()) or "android"
        return f"{maker}-{frame.screen[0]}x{frame.screen[1]}"

    def tap(self, x: int, y: int) -> None:
        self.shell("input", "tap", str(self.left + round(x * self.scale)), str(round(y * self.scale)))

    def swipe(self, height: int, up: bool) -> None:
        low, high = round(height * 0.7 * self.scale), round(height * 0.35 * self.scale)
        start, end = (low, high) if up else (high, low)
        x = str(self.left + round(WIDTH / 2 * self.scale))
        self.shell("input", "swipe", x, str(start), x, str(end), "500")

    def photograph(self, name: str) -> Path:
        shots = data_dir() / "shots"
        shots.mkdir(exist_ok=True)
        path = shots / f"{datetime.now():%Y%m%d-%H%M%S}-{name}.png"
        image = self.look().image.convert("RGB")
        image.resize((WIDTH, round(image.height * WIDTH / image.width)), Image.Resampling.BOX).save(path)
        for old in sorted(shots.glob("*.png"))[:-SHOTS_KEPT]:
            old.unlink()
        return path
