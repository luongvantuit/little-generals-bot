import json
import logging
import os
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from little_generals.frame import HEIGHT, Frame
from little_generals.layout import BY_NAME, ENTRY_ROWS, Box, Element
from little_generals.messages import Message

NEEDED = 3
STARTER = Path(__file__).with_name("starter.npz")
RARE = "done"
MATCH = 0.8
STARTER_REACH = 40
MAX_BRIGHTNESS_GAP = 25
BUTTONS = {
    "battle": "button.battle",
    "next": "button.next",
    "lineup": "button.lineup",
    "loss": "button.loss",
    "stage": "button.stage",
    "done": "button.done",
    "hero": "button.hero",
    "confirm": "button.confirm",
    "login": "button.login",
    "realm": "button.realm",
    "adventure": "button.adventure",
    "city": "button.city",
    "entry": "button.entry",
    "hero_entry": "button.hero_entry",
}
log = logging.getLogger("bot")


@dataclass
class Learned:
    box: Box
    patch: np.ndarray
    sightings: int = 1
    starter: bool = False

    @property
    def centre(self) -> tuple[int, int]:
        left, top, right, bottom = self.box
        return (left + right) // 2, (top + bottom) // 2


def button(name: str) -> Message:
    return Message(BUTTONS.get(name, name))


def needed(mode: str) -> list[str]:
    return [e.name for e in BY_NAME.values() if e.mode in ("", mode) and e.name != RARE]


def cut(frame: Frame, box: Box) -> np.ndarray:
    left, top, right, bottom = (max(0, value // 2) for value in box)
    return frame.small[top:bottom, left:right]


def alike(part: np.ndarray, patch: np.ndarray) -> float:
    if part.shape != patch.shape or not patch.size:
        return 0.0
    level, wanted = part.mean(axis=(0, 1)), patch.mean(axis=(0, 1))
    if abs(level - wanted).max() > MAX_BRIGHTNESS_GAP:
        return 0.0
    a, b = part - level, patch - wanted
    return float((a * b).sum() / (np.sqrt((a * a).sum() * (b * b).sum()) + 1e-6))


def read_items(source) -> dict[str, Learned]:
    with np.load(source, allow_pickle=False) as stored:
        facts = json.loads(str(stored["facts"]))
        return {
            name: Learned(tuple(fact["box"]), stored[name], fact["sightings"])
            for name, fact in facts.items()
            if name in BY_NAME
        }


def write_items(path: Path, items: dict[str, Learned]) -> None:
    facts = {name: {"box": item.box, "sightings": item.sightings} for name, item in items.items()}
    part = path.with_suffix(".part")
    with open(part, "wb") as file:
        np.savez_compressed(file, facts=json.dumps(facts), **{name: item.patch for name, item in items.items()})
    os.replace(part, path)


def starter_items(height: int) -> dict[str, Learned]:
    items = read_items(STARTER)
    for name, item in items.items():
        item.starter, item.sightings = True, 0
        if not BY_NAME[name].anywhere:
            left, top, right, bottom = item.box
            item.box = left, top + height - HEIGHT, right, bottom + height - HEIGHT
    return items


class Profile:
    def __init__(self, path: Path, height: int = HEIGHT) -> None:
        self.path = path
        self.learned: dict[str, Learned] = {}
        self._load()
        self.learned = starter_items(height) | self.learned

    def _load(self) -> None:
        try:
            self.learned = read_items(self.path)
        except FileNotFoundError:
            return
        except (OSError, ValueError, KeyError) as error:
            log.warning(Message("log.profile_damaged", {"reason": str(error)}))

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        write_items(self.path, {name: item for name, item in self.learned.items() if not item.starter})

    def trusted(self, name: str) -> bool:
        return name in self.learned and self.learned[name].sightings >= NEEDED

    def usable(self, name: str) -> bool:
        return self.trusted(name) or (name in self.learned and self.learned[name].starter)

    def confirm(self, name: str) -> None:
        item = self.learned[name]
        if item.starter:
            item.starter, item.sightings = False, NEEDED
            log.info(Message("log.button_learned", {"button": button(name), "at": item.centre}))
            self.save()

    def missing(self, mode: str = "sea") -> list[str]:
        return [name for name in needed(mode) if not self.trusted(name)]

    def forget(self, name: str) -> None:
        if self.learned.pop(name, None):
            log.info(Message("log.button_changed", {"button": button(name)}))
            self.save()

    def matches(self, name: str, frame: Frame) -> bool:
        item = self.learned.get(name)
        return item is not None and alike(cut(frame, item.box), item.patch) > MATCH

    def fits(self, name: str, frame: Frame) -> bool:
        item = self.learned[name]
        if not item.starter:
            return self.matches(name, frame)
        left, top, right, bottom = item.box
        moves = range(-STARTER_REACH, STARTER_REACH + 1, 2)
        boxes = [(left, top + move, right, bottom + move) for move in moves]
        score, box = max((alike(cut(frame, box), item.patch), box) for box in boxes)
        if score <= MATCH:
            return False
        item.box = box
        return True

    def note(self, name: str, box: Box, frame: Frame) -> None:
        item = self.learned.get(name)
        if item and self.matches(name, frame):
            if item.sightings < NEEDED:
                item.sightings += 1
                if item.sightings == NEEDED:
                    log.info(Message("log.button_learned", {"button": button(name), "at": item.centre}))
                self.save()
            return
        self.learned[name] = Learned(box, cut(frame, box).copy())
        self.save()

    def note_moving(self, element: Element, box: Box, frame: Frame) -> None:
        item = self.learned.get(element.name)
        found = self.locate(element.name, frame) if item else None
        if found and abs(found[1] - (box[1] + box[3]) // 2) <= 12:
            if item.sightings < NEEDED:
                item.sightings += 1
                self.save()
            return
        self.learned[element.name] = Learned(box, cut(frame, box).copy())
        self.save()

    def locate(self, name: str, frame: Frame) -> tuple[int, int] | None:
        item = self.learned.get(name)
        if item is None:
            return None
        left = item.box[0] // 2
        high, wide = item.patch.shape[:2]
        column = frame.small[:, left : left + wide].mean(axis=2)
        patch = item.patch.mean(axis=2)
        if column.shape[1] != wide:
            return None
        tops = np.arange(ENTRY_ROWS[0] // 2, min(ENTRY_ROWS[1] + frame.height - 1280, frame.height) // 2 - high)
        windows = np.lib.stride_tricks.sliding_window_view(column, (high, wide))[tops, 0]
        level = windows.mean(axis=(1, 2))
        a = windows - level[:, None, None]
        b = patch - patch.mean()
        scores = (a * b).sum(axis=(1, 2)) / (np.sqrt((a * a).sum(axis=(1, 2)) * (b * b).sum()) + 1e-6)
        scores[abs(level - patch.mean()) > MAX_BRIGHTNESS_GAP] = 0
        best = int(scores.argmax())
        if scores[best] < MATCH:
            return None
        return item.centre[0], int(tops[best] + high / 2) * 2
