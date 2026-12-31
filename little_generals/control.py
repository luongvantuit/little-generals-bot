import base64
import os
import signal
import subprocess
import time
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path

from little_generals import emulators, host, season, worker
from little_generals.layout import ELEMENTS
from little_generals.profile import RARE, Profile
from little_generals.settings import Settings, chosen_dir, data_dir, move_data

VERSION = "0.1.0"
TASKS = ("learn", "run")
LOG_LINES = 300
SCHEDULE_FRESH = 10.0
STOP_WAIT = 8.0


class ControlError(Exception):
    pass


@dataclass(frozen=True)
class Opening:
    chapter: int
    at: str


@dataclass(frozen=True)
class ProfileState:
    name: str
    learned: list[str]
    missing: list[str]


@dataclass(frozen=True)
class Status:
    version: str
    running: bool
    scheduled: bool
    openings: list[Opening]
    settings: dict
    profile: ProfileState
    data_folder: str
    data_folder_lost: str
    photo: str


def latest(folder: str, pattern: str) -> Path | None:
    paths = list((data_dir() / folder).glob(pattern))
    return max(paths, key=lambda path: path.stat().st_mtime) if paths else None


class Control:
    def __init__(self) -> None:
        self._process: subprocess.Popen | None = None
        self._scheduled = (0.0, False)

    def running(self) -> bool:
        started = self._process is not None and self._process.poll() is None
        return started or worker.running_pid() != 0

    def scheduled(self) -> bool:
        checked, answer = self._scheduled
        if not checked or time.monotonic() - checked > SCHEDULE_FRESH:
            answer = host.is_scheduled()
            self._scheduled = (time.monotonic(), answer)
        return answer

    def profile(self) -> ProfileState:
        path = latest("profiles", "*.npz")
        needed = [element.name for element in ELEMENTS if element.name != RARE]
        missing = Profile(path).missing() if path else needed
        return ProfileState(path.stem if path else "", [name for name in needed if name not in missing], missing)

    def status(self) -> Status:
        settings = Settings.load()
        photo, chosen = latest("shots", "*.png"), chosen_dir()
        coming = season.upcoming(datetime.now(), settings.chapters, 4)
        return Status(
            version=VERSION,
            running=self.running(),
            scheduled=self.scheduled(),
            openings=[Opening(chapter, at.isoformat()) for at, chapter in coming],
            settings=asdict(settings),
            profile=self.profile(),
            data_folder=str(data_dir()),
            data_folder_lost=str(chosen) if chosen and not chosen.is_dir() else "",
            photo=photo.name if photo else "",
        )

    def log(self, lines: int = LOG_LINES) -> list[str]:
        path = worker.log_path()
        return path.read_text(encoding="utf-8", errors="replace").splitlines()[-lines:] if path.exists() else []

    def photo(self, name: str) -> str:
        path = data_dir() / "shots" / Path(name).name
        return base64.b64encode(path.read_bytes()).decode() if path.is_file() else ""

    def start(self, task: str, fights: int = 0) -> None:
        if task not in TASKS:
            raise ControlError(f"unknown task {task}")
        if self.running():
            raise ControlError("the bot is already running")
        extra = ["--fights", str(fights)] if task == "run" and fights else []
        self._process = subprocess.Popen(
            host.command(task, *extra),
            cwd=host.work_dir(),
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            env={**os.environ, "PYINSTALLER_RESET_ENVIRONMENT": "1"},
            creationflags=host.NO_WINDOW,
            start_new_session=not host.WINDOWS,
        )

    def stop(self) -> bool:
        deadline = time.monotonic() + STOP_WAIT
        stopped = False
        while time.monotonic() < deadline:
            if pid := worker.running_pid():
                if not stopped:
                    os.kill(pid, signal.SIGTERM)
                    stopped = True
            elif not self.running():
                return stopped
            time.sleep(0.2)
        raise ControlError("the bot did not stop in time")

    def save(self, changes: dict) -> None:
        stored = {**asdict(Settings.load()), **changes}
        settings = Settings(**stored)
        settings.chapters = tuple(sorted({int(chapter) for chapter in settings.chapters} & {1, 2, 3, 4}))
        settings.save()

    def set_schedule(self, enabled: bool) -> None:
        self._scheduled = (0.0, False)
        if not enabled:
            host.unschedule()
            return
        host.schedule(datetime.combine(datetime.now().date(), season.OPENS_AT) - worker.LEAD)

    def detect(self) -> list[emulators.Emulator]:
        return emulators.detect()

    def move(self, folder: str) -> str:
        if self.running():
            raise ControlError("stop the bot before moving its data")
        try:
            return str(move_data(Path(folder) if folder else None))
        except (OSError, ValueError) as error:
            raise ControlError(f"the data was not moved: {error}") from error
