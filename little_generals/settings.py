import json
import os
import shutil
import sys
from dataclasses import asdict, dataclass, field, fields
from pathlib import Path

from little_generals.messages import Problem
from little_generals.turns import CLIMBS, climb_limits, settled

NAME = "little-generals-bot"
LOCATION = "location.json"
MOVED = (
    "settings.json",
    "season.json",
    "activity.log",
    "activity.log.1",
    "bot.log",
    "bot.log.1",
    "daily.json",
    "profiles",
    "shots",
)


def home_dir() -> Path:
    if chosen := os.environ.get("LITTLE_GENERALS_HOME"):
        path = Path(chosen)
    elif sys.platform == "win32":
        path = Path(os.environ["LOCALAPPDATA"]) / NAME
    elif sys.platform == "darwin":
        path = Path.home() / "Library" / "Application Support" / NAME
    else:
        path = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share")) / NAME
    path.mkdir(parents=True, exist_ok=True)
    return path


def chosen_dir() -> Path | None:
    try:
        stored = json.loads((home_dir() / LOCATION).read_text(encoding="utf-8"))
        return Path(stored["data"])
    except (OSError, ValueError, KeyError, TypeError):
        return None


def data_dir() -> Path:
    chosen = chosen_dir()
    return chosen if chosen and chosen.is_dir() else home_dir()


def move_data(folder: Path | None) -> Path:
    source = data_dir()
    target = home_dir() if folder is None else folder.expanduser().absolute() / NAME
    if target == source:
        return target
    if target.is_relative_to(source) or source.is_relative_to(target):
        raise Problem("problem.folder_inside")
    if folder is not None and not folder.expanduser().is_dir():
        raise Problem("problem.folder_missing", folder=str(folder))
    target.mkdir(parents=True, exist_ok=True)
    for name in MOVED:
        item = source / name
        if item.is_dir():
            shutil.copytree(item, target / name, dirs_exist_ok=True)
        elif item.exists():
            shutil.copy2(item, target / name)
    pointer = home_dir() / LOCATION
    if target == home_dir():
        pointer.unlink(missing_ok=True)
    else:
        pointer.write_text(json.dumps({"data": str(target)}), encoding="utf-8")
    for name in MOVED:
        item = source / name
        if item.is_dir():
            shutil.rmtree(item)
        else:
            item.unlink(missing_ok=True)
    return target


@dataclass
class Settings:
    chapters: tuple[int, ...] = (2, 3, 4)
    sea: bool = True
    hero: bool = False
    errands: tuple[str, ...] = (
        "mail",
        "sign",
        "idle",
        "voyage",
        "quick",
        "tower",
        "nightmare",
        "training",
        "battlefield",
        "river",
        "generals",
        "horse",
        "dungeon",
        "arena",
        "likes",
        "inn",
        "donate",
        "friends",
        "recruit",
        "collect",
    )
    turns: dict[str, int] = field(default_factory=lambda: settled({}))
    voyage_from: int = 4
    buy_dungeons: bool = False
    use_up_energy: bool = False
    climbs: tuple[str, ...] = CLIMBS
    climb_losses: dict[str, int] = field(default_factory=lambda: climb_limits({}))
    language: str = ""
    adb: str = ""
    serial: str = ""
    instance: str = ""
    close_emulator: bool = True

    @classmethod
    def load(cls) -> "Settings":
        path = data_dir() / "settings.json"
        try:
            stored = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return cls()
        known = {known.name for known in fields(cls)}
        settings = cls(**{key: value for key, value in stored.items() if key in known})
        settings.chapters = tuple(settings.chapters)
        settings.errands = tuple(settings.errands)
        settings.turns = settled(settings.turns)
        settings.climbs = tuple(settings.climbs)
        settings.climb_losses = climb_limits(settings.climb_losses)
        return settings

    def save(self) -> None:
        (data_dir() / "settings.json").write_text(json.dumps(asdict(self), indent=2), encoding="utf-8")
