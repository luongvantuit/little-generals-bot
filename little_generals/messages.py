import json
import re
import sys
from dataclasses import asdict, dataclass, field
from functools import cache
from pathlib import Path

LANGUAGES = ("en", "vi")
PLACE = re.compile(r"\{(\w+)\}")
LINE = re.compile(r"(\S+) (\d\d:\d\d:\d\d)\S* (.*)")
CODED = re.compile(r"([a-z_]+(?:\.[a-z_]+)+) (\{.*\})")


def _folder() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys._MEIPASS) / "messages"
    return Path(__file__).resolve().parent.parent / "ui" / "messages"


@cache
def catalogue(language: str) -> dict[str, str]:
    groups = json.loads((_folder() / f"{language}.json").read_text(encoding="utf-8"))
    return {f"{group}.{name}": text for group, texts in groups.items() for name, text in texts.items()}


@dataclass(frozen=True)
class Message:
    code: str
    values: dict = field(default_factory=dict)

    def __str__(self) -> str:
        return f"{self.code} {json.dumps(self.values, default=asdict, ensure_ascii=False)}"

    def say(self, language: str) -> str:
        text = catalogue(language).get(self.code, self.code)
        return PLACE.sub(lambda place: _say(self.values.get(place[1], ""), language), text)


def _say(value, language: str) -> str:
    if isinstance(value, dict):
        value = Message(**value)
    if isinstance(value, Message):
        return value.say(language)
    if isinstance(value, list | tuple):
        return ", ".join(_say(item, language) for item in value)
    return str(value)


class Problem(Exception):
    def __init__(self, code: str, **values) -> None:
        super().__init__(code)
        self.message = Message(code, values)

    def __str__(self) -> str:
        return self.message.say("en")


def message_of(error: Exception) -> Message:
    return error.message if isinstance(error, Problem) else Message("problem.other", {"reason": str(error)})


@dataclass(frozen=True)
class Entry:
    day: str
    time: str
    message: Message

    def __str__(self) -> str:
        return f"{self.day} {self.time} {self.message.say('en')}".strip()


def read_entry(line: str) -> Entry:
    timed = LINE.fullmatch(line)
    day, time, text = timed.groups() if timed else ("", "", line)
    coded = CODED.fullmatch(text)
    if coded and coded[1] in catalogue("en"):
        return Entry(day, time, Message(coded[1], json.loads(coded[2])))
    return Entry(day, time, Message("log.other", {"text": text}))
