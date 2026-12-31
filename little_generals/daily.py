import logging
import re
import time
from dataclasses import dataclass, field
from difflib import SequenceMatcher

from little_generals.layout import BACK, BLANK, Word, from_bottom, likeness, plain
from little_generals.messages import Message

GOAL = 100
SETTLE = 1.0
PATIENCE = 20.0
LOST_AFTER = 90.0
TRIES = 2
ALIKE = 0.8
ROW = 90
SCROLLS = 6
LINE_GAP = 14
CORNER = 160
VOYAGE_CLAIM = 2
MIDDLE = 360
WAIT = 10.0
BRIEF = 3.0
SEARCH = (True, True, False, False, False, False)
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


@dataclass(frozen=True)
class Tap:
    text: str = ""
    top: tuple[int, int] | None = None
    bottom: tuple[int, int] | None = None
    when: str = ""
    times: int = 1
    optional: bool = False
    every: bool = False


@dataclass(frozen=True)
class Chore:
    name: str
    title: str
    start: str
    taps: tuple[Tap, ...]


MENU = (655, 1213)
MARCH = (56, 1201)
CHEST = (360, 899)
CHORES = (
    Chore("mail", "errand.mail", "menu", (Tap("Thư"), Tap("Nhận nhanh"))),
    Chore("sign", "errand.sign", "menu", (Tap("Phúc lợi"), Tap("Điểm danh", times=2, every=True))),
    Chore("idle", "errand.idle", "city", (Tap(bottom=MARCH), Tap(bottom=CHEST), Tap("Nhận thu hoạch"))),
    Chore(
        "voyage",
        "errand.voyage",
        "city",
        (
            Tap(bottom=MARCH),
            Tap("Viễn Chinh"),
            Tap("Nhận nhanh"),
            *(Tap("Phái"), Tap("Phái nhanh", when="Chỉ định Tướng"), Tap("Phái", when="Chỉ định Tướng")) * 3,
        ),
    ),
    Chore(
        "tower",
        "errand.tower",
        "city",
        (Tap("Thí Luyện"), Tap("Tháp Thí Luyện", optional=True), Tap("Thưởng ngày"), Tap("Nhận")),
    ),
    Chore(
        "likes",
        "errand.likes",
        "city",
        (
            Tap("BXH"),
            Tap(top=(360, 340), when="BXH thực lực"),
            Tap(top=(284, 246), when="Lượt thích hôm nay"),
            Tap(top=(479, 312), when="Lượt thích hôm nay"),
            Tap(top=(90, 293), when="Lượt thích hôm nay"),
        ),
    ),
    Chore(
        "inn",
        "errand.inn",
        "city",
        (Tap("Quán Trọ"), Tap("Chiêu Tài"), Tap("Chiêu Tài", when="Miễn phí")),
    ),
)
COLLECT = "collect"
NAMES = (*(chore.name for chore in CHORES), *(errand.name for errand in ERRANDS), COLLECT)
TITLES = {job.name: job.title for job in (*CHORES, *ERRANDS)} | {COLLECT: "errand.collect"}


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


def stacked(words: list[Word]) -> list[Word]:
    joined = []
    for upper in words:
        for lower in words:
            left, top = max(upper.box[0], lower.box[0]), upper.box[3]
            right = min(upper.box[2], lower.box[2])
            if left < right and abs(lower.box[1] - top) < LINE_GAP and centre(lower)[1] > centre(upper)[1]:
                boxes = zip(upper.box, lower.box, strict=True)
                sides = [pick(pair) for pick, pair in zip((min, min, max, max), boxes, strict=True)]
                joined.append(Word(f"{upper.text} {lower.text}", tuple(sides)))
    return joined


def holds(text: str, part: str) -> bool:
    whole, wanted = plain(text), plain(part)
    size = len(wanted)
    windows = (whole[start : start + size] for start in range(max(1, len(whole) - size + 1)))
    return any(SequenceMatcher(None, window, wanted).ratio() >= ALIKE for window in windows)


def seen(words: list[Word], text: str) -> bool:
    return any(holds(word.text, text) for word in words)


def in_city(words: list[Word], height: int) -> bool:
    return any(
        plain(word.text).startswith("xuat") and centre(word)[0] < CORNER and centre(word)[1] > height - CORNER
        for word in words
    )


def on_menu(words: list[Word]) -> bool:
    return bool(matching(words, "Phúc lợi") and matching(words, "Nhiệm vụ"))


def on_list(words: list[Word]) -> bool:
    return bool(matching(words, "Hằng Ngày") and matching(words, "Thành tựu"))


def points(words: list[Word]) -> int | None:
    counts = [COUNT.search(word.text) for word in words]
    return max((int(count[1]) for count in counts if count and int(count[2]) == GOAL), default=None)


def named(text: str) -> Errand | None:
    return next((errand for errand in ERRANDS if holds(text, errand.wanted)), None)


def rows(words: list[Word], label: str) -> list[Row]:
    found = []
    for button in matching(words, label):
        beside = [word for word in words if abs(centre(word)[1] - centre(button)[1]) < ROW and word is not button]
        errand = next((match for word in beside if (match := named(word.text))), None)
        found.append(Row(errand, button))
    return found


def asks_to_spend(words: list[Word]) -> bool:
    if any(sign in plain(word.text) for word in words for sign in SPENDING):
        return True
    return bool(matching(words, "Hủy")) and any(seen(words, sign) for sign in SPENDING)


def turns_used(words: list[Word], errand: Errand) -> int | None:
    for word in words:
        if errand.turns and holds(word.text, errand.turns) and (count := COUNT.search(word.text)):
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
        for chore in CHORES:
            if chore.name in chosen and self.clock() < until:
                log.info(Message("log.errand_started", {"errand": Message(chore.title)}))
                if self._walk(chore):
                    outcome.done.append(chore.name)
        errands = tuple(errand.name for errand in ERRANDS if errand.name in chosen)
        if errands or COLLECT in chosen:
            self._work_list(errands, COLLECT in chosen, until, outcome)
        outcome.skipped = [name for name in chosen if name not in outcome.done]
        return outcome

    def _work_list(self, chosen: tuple[str, ...], collect: bool, until: float, outcome: Outcome) -> None:
        tries: dict[str, int] = {}
        scrolls = 0
        chest = False
        while self.clock() < until:
            words = self._open_list()
            if not words:
                return
            if collect and COLLECT not in outcome.done:
                outcome.done.append(COLLECT)
            outcome.points = max(outcome.points, points(words) or 0)
            ready = rows(words, "Nhận")
            finished = {row.errand.name for row in ready if row.errand and row.errand.name in chosen}
            outcome.done += sorted(finished - set(outcome.done))
            if ready and collect:
                self._tap(ready[0].button)
                continue
            if collect and outcome.points >= GOAL and not chest:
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
            elif scrolls < SCROLLS and set(chosen) - tries.keys() - set(outcome.done):
                self.device.swipe(self.height, up=True)
                self.sleep(SETTLE)
                scrolls += 1
            else:
                return

    def _walk(self, chore: Chore) -> bool:
        if not self._open_menu():
            return False
        if chore.start == "city":
            self._tap_at(from_bottom(BACK, self.height))
        for index, tap in enumerate(chore.taps):
            search = chore.start == "city" and index == 0 and bool(tap.text)
            for _ in range(tap.times):
                pressed = self._press(tap, search)
                if pressed is None:
                    log.info(Message("log.errand_costs", {"errand": Message(chore.title)}))
                    return False
                if not pressed and not tap.optional:
                    return self._enough(chore, index)
        words = self._look()
        if asks_to_spend(words):
            self._refuse(words)
            return False
        return True

    def _enough(self, chore: Chore, index: int) -> bool:
        return chore.name == "voyage" and index > VOYAGE_CLAIM

    def _press(self, tap: Tap, search: bool) -> bool | None:
        limit = self.clock() + (BRIEF if tap.optional else WAIT)
        swipes = iter(SEARCH)
        while self.clock() < limit:
            words = self._look()
            if asks_to_spend(words):
                self._refuse(words)
                return None
            if seen(words, "Nhấn vào chỗ trống"):
                self._tap_at(from_bottom(BLANK, self.height))
                continue
            if tap.when and not seen(words, tap.when):
                self.sleep(SETTLE)
                continue
            if tap.top or tap.bottom:
                self._tap_at(tap.top or from_bottom(tap.bottom, self.height))
                return True
            found = matching([*words, *(stacked(words) if search else ())], tap.text)
            if found:
                aside = sorted(found, key=lambda word: (abs(centre(word)[0] - MIDDLE) > CORNER, -word.box[1]))
                for word in found if tap.every else aside[:1]:
                    self._tap(word)
                return True
            if search and (up := next(swipes, None)) is not None:
                self.device.swipe(self.height, up=up)
                limit += SETTLE * 3
            self.sleep(SETTLE)
        return False

    def _look(self) -> list[Word]:
        frame = self.device.look()
        self.height = frame.height
        return self.read(frame)

    def _tap(self, word: Word) -> None:
        self._tap_at(centre(word))

    def _tap_at(self, point: tuple[int, int]) -> None:
        self.device.tap(*point)
        self.sleep(SETTLE)

    def _open_menu(self) -> bool:
        limit = self.clock() + LOST_AFTER
        lost = 0
        asked = False
        while self.clock() < limit:
            words = self._look()
            if asks_to_spend(words):
                self._refuse(words)
            elif on_menu(words):
                return True
            elif button := next(iter(matching(words, "Vào game")), None):
                self._tap(button)
            elif in_city(words, self.height) and not asked:
                asked = True
                self._tap_at(from_bottom(MENU, self.height))
            else:
                asked = False
                lost += 1
                self._tap_at(from_bottom(BLANK if lost % 3 == 1 else BACK, self.height))
        return False

    def _open_list(self) -> list[Word]:
        for _ in range(TRIES + 1):
            words = self._look()
            if on_list(words):
                return words
            if self._open_menu() and self._press(Tap("Nhiệm vụ"), False):
                words = self._look()
                if on_list(words):
                    return words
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
        if errand.turns and any(pressed.values()) and not asked:
            return None, None
        for step in pressed:
            buttons = [] if pressed[step] >= step.most else matching(words, step.text)
            if asked:
                line = next(word for word in words if holds(word.text, errand.turns))
                buttons = [button for button in buttons if button.box[1] > line.box[1]]
            if buttons:
                pick = min if asked else max
                return step, pick(buttons, key=lambda word: word.box[1])
        return None, None
