import os
import signal
import subprocess
import time
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta
from pathlib import Path

from little_generals import daily, emulators, engine, host, platform_tools, season, update, worker
from little_generals.messages import Entry, Message, Problem, message_of, read_entry
from little_generals.profile import Profile, needed
from little_generals.settings import Settings, chosen_dir, data_dir, move_data
from little_generals.turns import CLIMBS, TURNS, VOYAGES, Turns, climb_limits, settled

VERSION = "0.4.0"
CHAPTERS = (1, 2, 3, 4)
AUTOMATIC = ("sea", "hero")
MODES = (*AUTOMATIC, "daily", "towers")
LOG_LINES = 300
CHECK_FRESH = 10.0
STOP_WAIT = 8.0
RACE_BEFORE = timedelta(minutes=30)
RACE_AFTER = timedelta(minutes=45)


class ControlError(Problem):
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
    engine: str
    installed: bool
    has_adb: bool
    running: bool
    automatic: list[str]
    openings: list[Opening]
    hero_at: str
    settings: dict
    turns: dict[str, Turns]
    profiles: dict[str, ProfileState]
    data_folder: str
    data_folder_lost: str
    update: update.Update


def near_race(now: datetime) -> bool:
    return any(start - RACE_BEFORE <= now <= start + RACE_AFTER for start in worker.starts(now.date()))


def latest_profile() -> Path | None:
    paths = list((data_dir() / "profiles").glob("*.npz"))
    return max(paths, key=lambda path: path.stat().st_mtime) if paths else None


class Control:
    def __init__(self) -> None:
        self._process: subprocess.Popen | None = None
        self._scheduled = (0.0, False)
        self._adb = (0.0, False)
        self.updater = update.Updater(VERSION)

    def running(self) -> bool:
        started = self._process is not None and self._process.poll() is None
        return started or worker.running_pid() != 0

    def scheduled(self) -> bool:
        checked, answer = self._scheduled
        if not checked or time.monotonic() - checked > CHECK_FRESH:
            answer = host.is_scheduled()
            self._scheduled = (time.monotonic(), answer)
        return answer

    def has_adb(self) -> bool:
        checked, answer = self._adb
        if not checked or time.monotonic() - checked > CHECK_FRESH:
            answer = host.has_adb()
            self._adb = (time.monotonic(), answer)
        return answer

    def install_adb(self) -> str:
        path = platform_tools.install()
        self.save({"adb": ""})
        self._adb = (0.0, False)
        return path

    def go_wireless(self) -> str:
        if self.running():
            raise ControlError("problem.already_running")
        serial = emulators.go_wireless(Settings.load().serial)
        self.save({"serial": serial})
        return serial

    def automatic(self) -> list[str]:
        settings = Settings.load()
        return [mode for mode in AUTOMATIC if getattr(settings, mode)] if self.scheduled() else []

    def profile(self, mode: str) -> ProfileState:
        path = latest_profile()
        missing = Profile(path).missing(mode) if path else needed(mode)
        return ProfileState(path.stem if path else "", [name for name in needed(mode) if name not in missing], missing)

    def status(self) -> Status:
        settings = Settings.load()
        chosen = chosen_dir()
        now = datetime.now()
        coming = [season.upcoming(now, (chapter,), 1)[0] for chapter in CHAPTERS]
        return Status(
            version=VERSION,
            engine=engine.installed(),
            installed=host.installation() is not None,
            has_adb=self.has_adb(),
            running=self.running(),
            automatic=self.automatic(),
            openings=[Opening(chapter, at.isoformat()) for at, chapter in coming],
            hero_at=season.next_hero(now).isoformat(),
            settings=asdict(settings),
            turns=TURNS,
            profiles={mode: self.profile(mode) for mode in MODES},
            data_folder=str(data_dir()),
            data_folder_lost=str(chosen) if chosen and not chosen.is_dir() else "",
            update=self.updater.state,
        )

    def log(self, lines: int = LOG_LINES) -> list[Entry]:
        path = worker.log_path()
        if not path.exists():
            return []
        return [read_entry(line) for line in path.read_text(encoding="utf-8", errors="replace").splitlines()[-lines:]]

    def start(self, mode: str = "sea", fights: int = 0, only: tuple[str, ...] = ()) -> None:
        if mode not in MODES:
            raise ControlError("problem.unknown_mode", mode=mode)
        if self.running():
            raise ControlError("problem.already_running")
        extra = ["--fights", str(fights)] if fights else []
        if chores := [name for name in daily.NAMES if name in only]:
            extra += ["--only", *chores]
        self._process = subprocess.Popen(
            host.command("run", "--mode", mode, *extra),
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
        raise ControlError("problem.not_stopped")

    def save(self, changes: dict) -> None:
        stored = {**asdict(Settings.load()), **changes}
        settings = Settings(**stored)
        settings.chapters = tuple(sorted({int(chapter) for chapter in settings.chapters} & set(CHAPTERS)))
        settings.errands = tuple(name for name in daily.NAMES if name in settings.errands)
        settings.turns = settled(settings.turns)
        settings.climbs = tuple(name for name in CLIMBS if name in settings.climbs)
        settings.climb_losses = climb_limits(settings.climb_losses)
        if settings.voyage_from not in VOYAGES.values():
            settings.voyage_from = Settings.voyage_from
        settings.buy_dungeons = settings.buy_dungeons is True
        settings.use_up_energy = settings.use_up_energy is True
        settings.save()

    def watch_updates(self) -> None:
        if host.installation() is None:
            return
        if self.updater.clear_old():
            worker.note(Message("log.updated", {"version": VERSION}))
        self.updater.watch()

    def check_update(self) -> str:
        return self.updater.check()

    def prepare_update(self) -> Path:
        self._allow_update()
        ready = self.updater.fetch()
        self._allow_update()
        return ready

    def _allow_update(self) -> None:
        if self.running():
            raise ControlError("problem.update_while_running")
        if near_race(datetime.now()) and self.automatic():
            raise ControlError("problem.update_near_race")

    def set_auto(self, mode: str, enabled: bool) -> None:
        if mode not in AUTOMATIC:
            raise ControlError("problem.unknown_mode", mode=mode)
        others = [other for other in self.automatic() if other != mode]
        chosen = {other: other in others for other in AUTOMATIC} | {mode: enabled}
        installed = self.scheduled()
        if enabled and not installed:
            host.schedule(worker.starts(datetime.now().date()))
        elif installed and not any(chosen.values()):
            host.unschedule()
        self._scheduled = (0.0, False)
        self.save(chosen)
        worker.note(Message("log.auto_on" if enabled else "log.auto_off", {"mode": Message(f"mode.{mode}")}))

    def detect(self) -> list[emulators.Emulator]:
        return emulators.detect()

    def move(self, folder: str) -> str:
        if self.running():
            raise ControlError("problem.move_while_running")
        try:
            return str(move_data(Path(folder) if folder else None))
        except (OSError, Problem) as error:
            raise ControlError("problem.not_moved", reason=message_of(error)) from error
