import json
import os
import sys
from dataclasses import asdict, dataclass, fields
from pathlib import Path

NAME = "little-generals-bot"


def data_dir() -> Path:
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


@dataclass
class Settings:
    chapters: tuple[int, ...] = (2, 3, 4)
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
        known = {field.name for field in fields(cls)}
        settings = cls(**{key: value for key, value in stored.items() if key in known})
        settings.chapters = tuple(settings.chapters)
        return settings

    def save(self) -> None:
        (data_dir() / "settings.json").write_text(json.dumps(asdict(self), indent=2), encoding="utf-8")
