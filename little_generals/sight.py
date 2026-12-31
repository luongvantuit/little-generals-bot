import time
from collections.abc import Iterable

from little_generals.frame import HEIGHT, Frame
from little_generals.layout import BY_NAME, SCREENS, Word, find, from_bottom, icon_box, signs_seen
from little_generals.profile import Profile
from little_generals.reader import Reader

LOWER_HALF = 850
ENTRIES = {"sea": "entry", "hero": "hero_entry"}
READ_AFTER = 0.4
READ_AFTER_WHEN_COMPLETE = 10.0


class Sight:
    def __init__(self, profile: Profile, reader: Reader | None = None, clock=time.monotonic) -> None:
        self.profile = profile
        self.reader = reader or Reader()
        self.clock = clock
        self.reads = 0
        self.mode = "sea"
        self._lost_since: float | None = None

    def known(self, frame: Frame) -> str:
        for element in SCREENS:
            if self.profile.usable(element.name) and self.profile.fits(element.name, frame):
                self.profile.confirm(element.name)
                return element.name
        return ""

    def missing(self, names: Iterable[str]) -> set[str]:
        return set(names).intersection(self.profile.missing(self.mode))

    def screen(self, frame: Frame, wanted: Iterable[str] | None = None) -> str:
        if name := self.known(frame):
            self._lost_since = None
            return name
        now = self.clock()
        if self._lost_since is None:
            self._lost_since = now
        missing = self.profile.missing(self.mode) if wanted is None else self.missing(wanted)
        patience = READ_AFTER if missing else READ_AFTER_WHEN_COMPLETE
        if now - self._lost_since < patience:
            return ""
        return self._read(frame)

    def _words(self, frame: Frame, top: int, bottom: int | None = None) -> list[Word]:
        self.reads += 1
        return self.reader.read(frame.large[:bottom], top)

    def _read(self, frame: Frame) -> str:
        battle = BY_NAME["battle"]
        if find(battle, self._words(frame, 0, 280), frame):
            self.profile.note("battle", icon_box(battle, frame), frame)
            return "battle"
        words = self._words(frame, min(LOWER_HALF, frame.height * LOWER_HALF // HEIGHT))
        for element in SCREENS:
            if element is battle:
                continue
            if element.signs:
                box = icon_box(element, frame) if signs_seen(element, words, frame) else None
            else:
                word = find(element, words, frame)
                box = word.box if word else None
            if box:
                self.profile.note(element.name, box, frame)
                return element.name
        return ""

    def upper_words(self, frame: Frame) -> list[Word]:
        return self._words(frame, 0, 280)

    def settled(self, name: str) -> bool:
        return self.profile.trusted(name)

    def target(self, name: str) -> tuple[int, int]:
        return self.profile.learned[name].centre

    def entry(self, frame: Frame) -> tuple[int, int] | None:
        entry = BY_NAME[ENTRIES[self.mode]]
        if self.profile.usable(entry.name):
            spot = self.profile.locate(entry.name, frame)
            if spot:
                self.profile.confirm(entry.name)
            if spot or self.profile.trusted(entry.name):
                return spot
        word = find(entry, self._words(frame, 0), frame)
        if word is None:
            return None
        self.profile.note_moving(entry, word.box, frame)
        left, top, right, bottom = word.box
        return (left + right) // 2, (top + bottom) // 2

    def fixed(self, point: tuple[int, int], frame: Frame) -> tuple[int, int]:
        return from_bottom(point, frame.height)
