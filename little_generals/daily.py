import logging
import re
import time
from dataclasses import dataclass, field

from little_generals.layout import BACK, BLANK, Word, from_bottom, likeness, plain
from little_generals.messages import Message

GOAL = 100
SETTLE = 1.0
PATIENCE = 20.0
LOST_AFTER = 90.0
TRIES = 2
ALIKE = 0.85
ROW = 90
SCROLLS = 6
COUNT = re.compile(r"(\d+)\s*/\s*(\d+)")
SPENDING = ("cotieu", "cantieu", "khongdubaongoc")
log = logging.getLogger("bot")


@dataclass(frozen=True)
class Step:
    text: str
    most: int = 1


@dataclass(frozen=True)
class Errand:
    name: str
    wanted: str
    title: str
    steps: tuple[Step, ...]
    turns: str = ""
    free: int = 0
    places: tuple[Step, ...] = ()


ERRANDS = (
    Errand("friends", "Tặng hảo hữu Điểm Tình Bạn", "errand.friends", (Step("Nhận/Gửi nhanh"),)),
    Errand(
        "donate",
        "Cúng Tế Bang",
        "errand.donate",
        (Step("Cúng tế", most=2),),
        turns="Số lần còn lại hôm nay",
        free=2,
    ),
    Errand("recruit", "Chiêu mộ 1 lần", "errand.recruit", (Step("Miễn phí"),)),
    Errand(
        "dungeon",
        "Tham dự PB Ngày",
        "errand.dungeon",
        (Step("Càn quét nhanh"),),
        places=(Step("Phó Bản Vàng"), Step("Phó Bản EXP")),
    ),
)
NAMES = tuple(errand.name for errand in ERRANDS)


@dataclass
class Row:
    errand: Errand | None
    button: Word


@dataclass
class Outcome:
    points: int = 0
    done: list[str] = field(default_factory=list)
    skipped: list[str] = field(default_factory=list)


def centre(word: Word) -> tuple[int, int]:
    left, top, right, bottom = word.box
    return (left + right) // 2, (top + bottom) // 2


def matching(words: list[Word], text: str) -> list[Word]:
    return [word for word in words if likeness(word.text, text) >= ALIKE]


def on_list(words: list[Word]) -> bool:
    return bool(matching(words, "Hằng Ngày") and matching(words, "Thành tựu"))


def points(words: list[Word]) -> int | None:
    counts = [COUNT.search(word.text) for word in words]
    return max((int(count[1]) for count in counts if count and int(count[2]) == GOAL), default=None)


def named(text: str) -> Errand | None:
    return next((errand for errand in ERRANDS if plain(errand.wanted) in plain(text)), None)


def rows(words: list[Word], label: str) -> list[Row]:
    found = []
    for button in (word for word in words if plain(word.text) == plain(label)):
        beside = [word for word in words if abs(centre(word)[1] - centre(button)[1]) < ROW and word is not button]
        errand = next((match for word in beside if (match := named(word.text))), None)
        found.append(Row(errand, button))
    return found


def asks_to_spend(words: list[Word]) -> bool:
    return any(sign in plain(word.text) for word in words for sign in SPENDING)


def turns_used(words: list[Word], errand: Errand) -> int | None:
    for word in words:
        if errand.turns and plain(errand.turns) in plain(word.text) and (count := COUNT.search(word.text)):
            return int(count[2]) - int(count[1])
    return None


class Runner:
    def __init__(self, device, read, clock=time.monotonic, sleep=time.sleep) -> None:
        self.device = device
        self.read = read
        self.clock = clock
        self.sleep = sleep
        self.height = 0

    def run(self, chosen: tuple[str, ...], until: float) -> Outcome:
        outcome = Outcome()
        tries: dict[str, int] = {}
        scrolls = 0
        chest = False
        while self.clock() < until:
            words = self._open_list()
            if not words:
                break
            outcome.points = max(outcome.points, points(words) or 0)
            if ready := rows(words, "Nhận"):
                if ready[0].errand:
                    outcome.done.append(ready[0].errand.name)
                self._tap(ready[0].button)
                continue
            if outcome.points >= GOAL and not chest:
                self._take_chest(words)
                chest = True
                continue
            waiting = [row for row in rows(words, "Đến") if row.errand and row.errand.name in chosen]
            row = next((row for row in waiting if tries.get(row.errand.name, 0) < TRIES), None)
            if row:
                scrolls = 0
                name = row.errand.name
                tries[name] = tries.get(name, 0) + 1
                log.info(Message("log.errand_started", {"errand": Message(row.errand.title)}))
                self._tap(row.button)
                self._do(row.errand, tries[name])
            elif scrolls < SCROLLS and set(chosen) - tries.keys():
                self.device.swipe(self.height, up=True)
                self.sleep(SETTLE)
                scrolls += 1
            else:
                break
        outcome.skipped = [name for name in chosen if name not in outcome.done]
        return outcome

    def _look(self) -> list[Word]:
        frame = self.device.look()
        self.height = frame.height
        return self.read(frame)

    def _tap(self, word: Word) -> None:
        self.device.tap(*centre(word))
        self.sleep(SETTLE)

    def _open_list(self) -> list[Word]:
        limit = self.clock() + LOST_AFTER
        blanks = 0
        while self.clock() < limit:
            words = self._look()
            if asks_to_spend(words):
                self._refuse(words)
            elif on_list(words):
                return words
            elif button := next(iter(matching(words, "Vào game") or matching(words, "Nhiệm vụ")), None):
                self._tap(button)
            else:
                blanks += 1
                self.device.tap(*from_bottom(BACK if blanks % 3 == 0 else BLANK, self.height))
                self.sleep(SETTLE)
        return []

    def _refuse(self, words: list[Word]) -> None:
        if button := next(iter(matching(words, "Hủy")), None):
            self._tap(button)
        else:
            self.device.tap(*from_bottom(BLANK, self.height))
            self.sleep(SETTLE)

    def _take_chest(self, words: list[Word]) -> None:
        for word in words:
            if (count := COUNT.search(word.text)) and int(count[2]) == GOAL:
                self._tap(word)
                log.info(Message("log.chest_taken"))
                return

    def _do(self, errand: Errand, attempt: int) -> None:
        steps = (*errand.steps, *errand.places[attempt - 1 : attempt])
        pressed = dict.fromkeys(steps, 0)
        limit = self.clock() + PATIENCE
        while self.clock() < limit:
            words = self._look()
            if asks_to_spend(words):
                log.info(Message("log.errand_costs", {"errand": Message(errand.title)}))
                self._refuse(words)
                return
            used = turns_used(words, errand)
            if used is not None and used >= errand.free:
                return
            step, button = self._next(errand, words, pressed, used is not None)
            if button is None:
                if any(pressed.values()) and on_list(words):
                    return
                self.sleep(SETTLE)
                continue
            pressed[step] += 1
            limit = self.clock() + PATIENCE
            self._tap(button)
            if all(pressed[step] >= step.most for step in steps):
                return

    def _next(self, errand: Errand, words: list[Word], pressed: dict[Step, int], asked: bool):
        for step in pressed:
            buttons = [] if pressed[step] >= step.most else matching(words, step.text)
            if asked:
                line = next(word for word in words if plain(errand.turns) in plain(word.text))
                buttons = [button for button in buttons if button.box[1] > line.box[1]]
            if buttons:
                pick = min if asked else max
                return step, pick(buttons, key=lambda word: word.box[1])
        return None, None
