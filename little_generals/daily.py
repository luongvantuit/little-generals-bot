import logging
import re
import time
from dataclasses import dataclass, field
from difflib import SequenceMatcher

from little_generals.device import DeviceError
from little_generals.layout import ADVENTURE_ICON, BACK, BLANK, Word, from_bottom, likeness, plain
from little_generals.messages import Message
from little_generals.turns import SWEEPS, TURNS, VOYAGES, settled

GOAL = 100
SETTLE = 1.0
BRISK = 0.5
PATIENCE = 20.0
LOST_AFTER = 90.0
TRIES = 2
ALIKE = 0.8
ROW = 90
TITLE = 150
SWEEP = "Càn quét nhanh"
PICKING = "Chỉ định Tướng"
MOST_VOYAGES = 15
REFRESHES = 60
PAID_REFRESHES = 20
VOYAGE_ENERGY = 2000
REFRESH_PRICE = 30
PURSE = (440, 60)
ENTER = (499, 88)
FLOOR = re.compile(r"t\w{0,2}ng\d+|\d+t\w{0,2}ng")
HOURS = re.compile(r"(\d+)\s*g", re.IGNORECASE)
DUNGEONS = ("Phó Bản Vàng", "Phó Bản EXP", "Phó Bản Rèn", "Phó Bản Đá Quý")
AT_ONCE = ("donate", "quick")
SCROLLS = 6
LINE_GAP = 14
WORD_GAP = 30
DROPPED = 2
ICON = 45
CORNER = 160
MIDDLE = 360
WAIT = 10.0
STEPS_BACK = 6
BRIEF = 3.0
HEADER = 180
STILL = 4
FROM_TOP = (False, False, True, True, True)
SEARCH = (True, True, False, False, False, False)
COUNT = re.compile(r"(\d+)\s*/\s*(\d+)")
SPENDING = ("cotieu", "cantieu", "khongdubaongoc", "xacnhandungbaongoc")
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


ERRANDS = (
    Errand("donate", "Cúng Tế Bang", "errand.donate", ()),
    Errand("recruit", "Chiêu mộ 1 lần", "errand.recruit", (Step("Miễn phí"), Step("Xác nhận"))),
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
    lift: int = 0
    across: int = 0
    scroll: bool = False
    unless: str = ""
    never: str = ""


@dataclass(frozen=True)
class Chore:
    name: str
    title: str
    start: str
    taps: tuple[Tap, ...]
    uses: tuple[str, str] | None = None
    via: str = ""


MENU = (655, 1213)
MARCH = (56, 1201)
CHEST = (360, 899)
GUILD = (412, 1204)
VOYAGE = (656, 300)
TOWER_GIFT = (659, 295)
REALM = (553, 1090)
TRIALS = (356, 1090)
TRAINING = (651, 930)
BATTLEFIELD_GIFT = (662, 950)
GENERALS_CHEST = (660, 185)
ARENA_CHEST = (640, 1060)
CHARGE = (660, 160)
TOWER_DOOR = 100
NIGHTMARE_DOOR = -138
BATTLEFIELD_DOOR = -107
ENTRANCE = 590
TOWERS = "Tháp Ác Mộng"
ADVENTURE = "PB Ngày"
CHORES = (
    Chore("mail", "errand.mail", "menu", (Tap("Thư"), Tap("Nhận nhanh"))),
    Chore("sign", "errand.sign", "menu", (Tap("Phúc lợi"), Tap("Điểm danh", times=2, every=True))),
    Chore("idle", "errand.idle", "city", (Tap(bottom=MARCH), Tap(bottom=CHEST), Tap("Nhận thu hoạch"))),
    Chore(
        "voyage", "errand.voyage", "city", (Tap(bottom=MARCH), Tap(top=VOYAGE, when="Viễn Chinh"), Tap("Nhận nhanh"))
    ),
    Chore("quick", "errand.quick", "city", (Tap(bottom=MARCH), Tap(bottom=CHEST), Tap("Thu hoạch 2 tiếng"))),
    Chore(
        "tower",
        "errand.tower",
        "city",
        (
            Tap("Thí Luyện", lift=ICON),
            Tap("Tháp Thí Luyện", optional=True, lift=ICON),
            Tap(top=TOWER_GIFT, when="Thưởng ngày"),
            Tap("Nhận", unless="Đã nhận"),
        ),
        via=TOWERS,
    ),
    Chore(
        "nightmare",
        "errand.nightmare",
        "city",
        (
            Tap("Thí Luyện", lift=ICON),
            Tap("Tháp Ác Mộng", lift=NIGHTMARE_DOOR),
            Tap(top=TOWER_GIFT, when="Thưởng ngày"),
            Tap("Nhận", unless="Đã nhận"),
        ),
        via=TOWERS,
    ),
    Chore(
        "training",
        "errand.training",
        "city",
        (Tap("Thí Luyện", lift=ICON),),
        uses=("Số lần rèn luyện còn", "Rèn luyện"),
        via=TOWERS,
    ),
    Chore(
        "battlefield",
        "errand.battlefield",
        "city",
        (
            Tap(bottom=ADVENTURE_ICON),
            Tap(bottom=TRIALS, when="PB Ngày"),
            Tap("Viễn Cổ", lift=BATTLEFIELD_DOOR, across=ENTRANCE, scroll=True),
            Tap(bottom=BATTLEFIELD_GIFT, when="Thưởng ngày"),
            Tap("Nhận", unless="số sao đạt được hôm qua"),
        ),
        via=ADVENTURE,
    ),
    Chore(
        "river",
        "errand.river",
        "city",
        (
            Tap(bottom=ADVENTURE_ICON),
            Tap(bottom=REALM, when="PB Ngày"),
            Tap("Khúc Thủy Lưu Thương", lift=ICON, scroll=True),
        ),
        uses=("miễn phí", "Mở rương báu"),
        via=ADVENTURE,
    ),
    Chore(
        "generals",
        "errand.generals",
        "city",
        (
            Tap(bottom=ADVENTURE_ICON),
            Tap(bottom=REALM, when="PB Ngày"),
            Tap("Qua Ải Trảm Tướng", lift=ICON, scroll=True),
            Tap(top=GENERALS_CHEST, when="Chiến Báo"),
            Tap("Nhận thu hoạch"),
        ),
        via=ADVENTURE,
    ),
    Chore(
        "horse",
        "errand.horse",
        "city",
        (
            Tap(bottom=ADVENTURE_ICON),
            Tap(bottom=REALM, when="PB Ngày"),
            Tap("Chuồng Ngựa Tiên Cung", lift=ICON, scroll=True),
            Tap("Nhận nhanh"),
        ),
        via=ADVENTURE,
    ),
    Chore("dungeon", "errand.dungeon", "city", (Tap(bottom=ADVENTURE_ICON), Tap("PB Ngày")), via=ADVENTURE),
    Chore(
        "arena",
        "errand.arena",
        "city",
        (
            Tap("Lôi Đài", lift=ICON),
            Tap("Đấu Trường Cao Cấp", lift=ICON),
            Tap(bottom=ARENA_CHEST, when="SV tham gia"),
        ),
    ),
    Chore(
        "card",
        "errand.card",
        "city",
        (
            Tap(top=CHARGE),
            Tap("Thẻ Tháng", lift=ICON),
            Tap("Nhận", never="Đã nhận"),
            Tap("Nhận", never="Đã nhận", optional=True),
        ),
    ),
    Chore(
        "likes",
        "errand.likes",
        "city",
        (
            Tap("BXH", lift=ICON),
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
        (Tap("Quán Trọ", lift=ICON), Tap("Thu lấy", optional=True), Tap("Chiêu Tài", lift=ICON)),
    ),
    Chore("donate", "errand.donate", "city", (Tap(bottom=GUILD), Tap("Cúng tế", lift=ICON))),
    Chore("friends", "errand.friends", "menu", (Tap("Bạn"), Tap("Nhận/Gửi nhanh"))),
)
COLLECT = "collect"
OFF_AT_FIRST = ("card",)
ASSISTANT = (671, 790)
ASSISTED = {
    "Thích BXH": "likes",
    "Chiêu Mộ Tướng Miễn Phí": "recruit",
    "Thái Cực Tự Do Dòng Xuân": "river",
    "Khoá thưởng hàng ngày thử nghiệm tháp": "tower",
    "Thưởng Ngày Chiến Trường Viễn Cổ": "battlefield",
    "Tặng Quà Bạn Bè": "friends",
    "Thu Nhập Treo Máy Đấu Trường Cao Cấp": "arena",
    "Thưởng Ngày Tháp Ác Mộng": "nightmare",
    "Thưởng Ngày Tháp Thế Lực": "training",
    "Thu Nhập Treo Máy Qua Ải Trảm Tướng": "generals",
    "Thu Nhập Treo Máy Chuồng Ngựa Tiên Cung": "horse",
}
ASSISTANT_TIME = 90.0
ASSISTANT_PAGES = 5
ASSISTANT_ROW = 120
NAMES = tuple(dict.fromkeys((*(chore.name for chore in CHORES), *(errand.name for errand in ERRANDS), COLLECT)))
TITLES = {job.name: job.title for job in (*CHORES, *ERRANDS)} | {COLLECT: "errand.collect"}


@dataclass
class Row:
    errand: Errand | None
    button: Word


@dataclass
class Outcome:
    points: int = 0
    spent: int = 0
    done: list[str] = field(default_factory=list)
    skipped: list[str] = field(default_factory=list)


def centre(word: Word) -> tuple[int, int]:
    left, top, right, bottom = word.box
    return (left + right) // 2, (top + bottom) // 2


def matching(words: list[Word], text: str) -> list[Word]:
    return [word for word in words if likeness(word.text, text) >= ALIKE]


def merged(first: Word, second: Word) -> Word:
    boxes = zip(first.box, second.box, strict=True)
    sides = [pick(pair) for pick, pair in zip((min, min, max, max), boxes, strict=True)]
    return Word(f"{first.text} {second.text}", tuple(sides))


def joined(words: list[Word]) -> list[Word]:
    found = []
    for upper in words:
        for lower in words:
            if abs(centre(upper)[1] - centre(lower)[1]) < LINE_GAP and lower.box[0] > upper.box[0]:
                if lower.box[0] - upper.box[2] < WORD_GAP:
                    found.append(merged(upper, lower))
                continue
            left, top = max(upper.box[0], lower.box[0]), upper.box[3]
            right = min(upper.box[2], lower.box[2])
            if left < right and abs(lower.box[1] - top) < LINE_GAP and centre(lower)[1] > centre(upper)[1]:
                found.append(merged(upper, lower))
    return found


def closeness(text: str, part: str) -> float:
    whole, wanted = plain(text), plain(part)
    size = len(wanted)
    windows = (
        whole[start : start + length]
        for length in range(size - DROPPED, size + 1)
        for start in range(max(1, len(whole) - length + 1))
    )
    return max(SequenceMatcher(None, window, wanted).ratio() for window in windows)


def holds(text: str, part: str) -> bool:
    return closeness(text, part) >= ALIKE


def seen(words: list[Word], text: str) -> bool:
    return any(holds(word.text, text) for word in words)


def rewarded(words: list[Word]) -> bool:
    return seen(words, "Chúc mừng nhận được")


def taken_over(words: list[Word]) -> bool:
    return seen(words, "đăng nhập ở thiết bị khác")


def closable(words: list[Word]) -> bool:
    return seen(words, "Nhấn vào chỗ trống") or seen(words, "Hôm nay không nhắc")


def in_city(words: list[Word], height: int) -> bool:
    return any(
        likeness(word.text, "Xuất") >= ALIKE and centre(word)[0] < CORNER and centre(word)[1] > height - CORNER
        for word in words
    )


def on_menu(words: list[Word]) -> bool:
    return bool(matching(words, "Phúc lợi") and matching(words, "Nhiệm vụ"))


def on_list(words: list[Word]) -> bool:
    return bool(matching(words, "Hằng Ngày") and matching(words, "Thành tựu"))


def on_assistant(words: list[Word]) -> bool:
    return all(matching(words, tab) for tab in ("Hằng Ngày", "Lối Chơi", "Cửa Hàng"))


def assisted(words: list[Word]) -> list[str]:
    finished = [centre(word)[1] for word in words if holds(word.text, "Đã hoàn thành")]
    found = []
    for word in words:
        title = max(ASSISTED, key=lambda name: likeness(word.text, name))
        top = word.box[1]
        if likeness(word.text, title) >= ALIKE and any(top <= y < top + ASSISTANT_ROW for y in finished):
            found.append(ASSISTED[title])
    return found


def points(words: list[Word]) -> int | None:
    counts = [COUNT.search(word.text) for word in words]
    return max((int(count[1]) for count in counts if count and int(count[2]) == GOAL), default=None)


def named(text: str) -> Errand | None:
    return next((errand for errand in ERRANDS if holds(text, errand.wanted)), None)


def rows(words: list[Word], label: str) -> list[Row]:
    found = []
    for button in matching(words, label):
        beside = [word for word in words if 0 <= centre(button)[1] - centre(word)[1] < TITLE and word is not button]
        beside.sort(key=lambda word: -centre(word)[1])
        errand = next((match for word in beside if (match := named(word.text))), None)
        found.append(Row(errand, button))
    return found


def asks_to_spend(words: list[Word]) -> bool:
    if any(sign in plain(word.text) for word in words for sign in SPENDING):
        return True
    return bool(matching(words, "Hủy")) and any(seen(words, sign) for sign in SPENDING)


@dataclass(frozen=True)
class Offer:
    index: int
    left: int
    button: Word


def numbers(words: list[Word]) -> set[int]:
    return {int(number) for word in words for number in re.findall(r"\d+", word.text)}


def left_of(words: list[Word], line: str) -> tuple[Word, list[int]] | None:
    for word in words:
        if holds(word.text, line) and (found := re.findall(r"\d+", word.text)):
            return word, [int(number) for number in found]
    return None


def lowest(words: list[Word], text: str, below: int) -> Word | None:
    found = [word for word in matching(words, text) if word.box[1] > below]
    return max(found, key=lambda word: word.box[1], default=None)


def nearest(words: list[Word], text: str, below: int) -> Word | None:
    found = [word for word in matching(words, text) if word.box[1] > below]
    return min(found, key=lambda word: word.box[1], default=None)


def sweep_button(words: list[Word]) -> Word | None:
    return lowest([*words, *joined(words)], SWEEP, 0)


def sweeps_left(words: list[Word]) -> bool:
    counts = [COUNT.search(word.text) for word in words if holds(word.text, "Càn quét")]
    return any(count and int(count[1]) > 0 for count in counts)


def dungeon_named(words: list[Word], button: Word) -> str:
    above = sorted((word for word in words if word.box[3] < button.box[1]), key=lambda word: -word.box[1])
    guesses = [(word.text, max(DUNGEONS, key=lambda name: closeness(word.text, name))) for word in above]
    return next((name for text, name in guesses if holds(text, name)), "")


def donate_offer(words: list[Word]) -> Offer | None:
    line = left_of(words, "Số lần cúng tế hôm nay còn")
    if not line or len(line[1]) < 2:
        return None
    word, (left, total, *_) = line
    button = nearest(words, "Cúng tế", word.box[3])
    index = total - left
    prices = TURNS["donate"].prices
    if not button or index < 0:
        return None
    if index >= len(prices):
        return Offer(index, left, button)
    between = [other for other in words if word.box[3] <= centre(other)[1] < button.box[1]]
    if prices[index] and prices[index] not in numbers(between):
        return None
    return Offer(index, left, button)


def donate_door(words: list[Word]) -> Word | None:
    if seen(words, "Số lượng") or seen(words, "Số lần cúng tế hôm nay còn"):
        return None
    return lowest(words, "Cúng tế", 0) if seen(words, "miễn phí cúng tế") else None


def quick_offer(words: list[Word]) -> Offer | None:
    line = left_of(words, "Số lần còn lại hôm nay")
    if not line:
        return None
    word, (left, *_) = line
    if button := lowest(words, "Tác chiến nhanh", word.box[3]):
        return Offer(0, left, button)
    for other in words:
        price = re.fullmatch(r"\D{0,2}(\d+)\D{0,2}", other.text.strip())
        near = 0 <= centre(other)[1] - word.box[3] < ROW and abs(centre(other)[0] - centre(word)[0]) < CORNER
        if near and price and int(price[1]) in TURNS["quick"].prices[1:]:
            return Offer(TURNS["quick"].prices.index(int(price[1])), left, other)
    return None


def inn_offer(words: list[Word]) -> Offer | None:
    titles = [word for word in matching(words, "Chiêu Tài") if abs(centre(word)[0] - MIDDLE) < CORNER]
    paid = len(TURNS["inn"].prices) - 1
    if free := next(iter(matching(words, "Miễn phí")), None):
        button = max(titles, key=lambda word: word.box[1], default=None)
        return Offer(0, paid + 1, button) if button and button.box[1] > free.box[1] else None
    line = left_of(words, "Số lần còn")
    if not line or not titles or line[1][0] < 1:
        return None
    left = line[1][0]
    button = max(titles, key=lambda word: word.box[1])
    return Offer(paid - left + 1, left, button) if button.box[1] > line[0].box[1] else None


OFFERS = {"donate": donate_offer, "quick": quick_offer, "inn": inn_offer}


@dataclass(frozen=True)
class Voyage:
    quality: int
    key: str
    button: Word


def on_voyages(words: list[Word]) -> bool:
    return bool(matching(words, "Nhận nhanh") or seen(words, "Đặc quyền viễn chinh"))


def energy(words: list[Word]) -> int | None:
    counts = [COUNT.search(word.text) for word in words]
    return next((int(count[1]) for count in counts if count and int(count[2]) > VOYAGE_ENERGY), None)


def free_refresh(words: list[Word]) -> Word | None:
    return lowest(words, "Làm mới miễn phí", 0)


def tickets(words: list[Word]) -> int:
    left, bottom = PURSE
    shown = [word.text.strip() for word in words if word.box[0] > left and centre(word)[1] < bottom]
    found = [re.fullmatch(r"(\d+)(\.\d+K|K)?", text) for text in shown]
    return next((int(count[1]) for count in found if count), 0)


def voyages(words: list[Word]) -> list[Voyage]:
    found = []
    for button in matching(words, "Phái"):
        middle = centre(button)[1]
        beside = [word for word in words if word is not button and abs(centre(word)[1] - middle) < ROW]
        beside.sort(key=lambda word: abs(centre(word)[1] - middle))
        hours = [int(hour[1]) for word in beside if (hour := HOURS.search(word.text)) and int(hour[1]) in VOYAGES]
        if hours:
            names = sorted(plain(word.text) for word in beside if centre(word)[0] < centre(button)[0])
            found.append(Voyage(VOYAGES[hours[0]], " ".join(names), button))
    return sorted(found, key=lambda voyage: -voyage.quality)


def floors(words: list[Word]) -> list[tuple[int, int]]:
    left = [word for word in words if FLOOR.fullmatch(plain(word.text)) and word.box[0] < CORNER]
    return [(centre(word)[0] + ENTER[0], centre(word)[1] + ENTER[1]) for word in left]


class Runner:
    def __init__(self, device, read, clock=time.monotonic, sleep=time.sleep, **choices) -> None:
        self.turns = settled(choices.get("turns") or {})
        self.voyage_from = choices.get("voyage_from", 4)
        self.buy_dungeons = choices.get("buy_dungeons", False)
        self.use_up_energy = choices.get("use_up_energy", False)
        self.quick_settled = False
        self.outcome = Outcome()
        self.report = choices.get("report", lambda done: None)
        self.device = device
        self.read = read
        self.clock = clock
        self.sleep = sleep
        self.height = 0
        self.entered = False

    def run(self, chosen: tuple[str, ...], until: float) -> Outcome:
        outcome = self.outcome
        before = None
        if "card" in chosen:
            outcome.done += [name for name in self._ask_assistant() if name in chosen]
            self.report(outcome.done)
        for chore in CHORES:
            if chore.name in chosen and chore.name not in outcome.done and self.clock() < until:
                log.info(Message("log.errand_started", {"errand": Message(chore.title)}))
                if self._walk(chore, before):
                    outcome.done.append(chore.name)
                before = chore
                self.report(outcome.done)
        errands = tuple(errand.name for errand in ERRANDS if errand.name in {*chosen} - {*outcome.done})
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
                self._do(row.errand)
            elif scrolls < SCROLLS and set(chosen) - tries.keys() - set(outcome.done):
                self.device.swipe(self.height, up=True)
                self.sleep(SETTLE)
                scrolls += 1
            else:
                return

    def _walk(self, chore: Chore, before: Chore | None = None) -> bool:
        near = bool(before and chore.via and chore.via == before.via and self._go_back(chore.via))
        if not near and not (self._open_city() if chore.start == "city" else self._open_menu()):
            return False
        for index, tap in enumerate(chore.taps):
            if near and index == 0:
                continue
            search = chore.start == "city" and index == 0 and bool(tap.text)
            for _ in range(tap.times):
                pressed = self._press(tap, search)
                if pressed is None:
                    log.info(Message("log.errand_costs", {"errand": Message(chore.title)}))
                    return False
                if not pressed and not tap.optional:
                    return False
        if chore.name == "training" and not self._open_training():
            return False
        if chore.uses:
            return self._use_free_turns(*chore.uses)
        if chore.name in OFFERS:
            return self._buy(chore.name, chore.title)
        if chore.name == "voyage":
            return self._send_voyages()
        if chore.name == "dungeon":
            return self._sweep_dungeons(chore.title)
        self.sleep(SETTLE - BRISK)
        words = self._look()
        if asks_to_spend(words):
            self._refuse(words)
            return False
        return True

    def _ask_assistant(self) -> list[str]:
        if not self._open_city():
            return []
        self._tap_at(ASSISTANT)
        words = self._look()
        button = lowest([*words, *joined(words)], "Hoàn Thành Nhanh", 0)
        if not (on_assistant(words) and button):
            return []
        self._tap(button)
        limit = self.clock() + ASSISTANT_TIME
        while self.clock() < limit:
            words = self._look()
            if asks_to_spend(words):
                self._refuse(words)
                return []
            if over := matching(words, "Xác định"):
                self._tap(over[0])
                break
            self.sleep(SETTLE)
        finished: list[str] = []
        for _ in range(ASSISTANT_PAGES):
            words = self._look()
            if not on_assistant(words):
                break
            finished += [name for name in assisted(words) if name not in finished]
            self.device.swipe(self.height, up=True)
            self.sleep(SETTLE)
        return finished

    def _go_back(self, mark: str) -> bool:
        for _ in range(STEPS_BACK):
            words = self._look()
            if asks_to_spend(words):
                self._refuse(words)
            elif closable(words) or rewarded(words):
                self._tap_at(from_bottom(BLANK, self.height))
            elif in_city(words, self.height):
                return False
            elif matching(words, mark):
                return True
            else:
                self._tap_at(from_bottom(BACK, self.height))
        return False

    def _open_training(self) -> bool:
        self.sleep(SETTLE - BRISK)
        words = self._look()
        doors = [word for word in words if holds(word.text, "Tháp Hồn")]
        if not doors:
            self.sleep(SETTLE)
            doors = [word for word in self._look() if holds(word.text, "Tháp Hồn")]
        for door in doors:
            x, y = centre(door)
            self._tap_at((x, y + TOWER_DOOR))
            self.sleep(SETTLE)
            if not seen(self._look(), "Tháp Ác Mộng"):
                return bool(self._press(Tap(bottom=TRAINING, when="Lịch luyện"), False))
        return False

    def _use_free_turns(self, line: str, text: str) -> bool:
        last, pressed, idle = None, False, 0
        limit = self.clock() + WAIT
        while self.clock() < limit:
            words = self._look()
            if asks_to_spend(words):
                self._refuse(words)
                return pressed
            if rewarded(words):
                self._tap_at(from_bottom(BLANK, self.height))
                continue
            button = lowest(words, text, 0)
            counted = left_of(words, line)
            left = counted[1][0] if counted else None
            idle = idle + 1 if button and left is None else 0
            if button and (left == 0 or (left is None and last == 1) or idle > TRIES):
                return True
            if button and left and (last is None or left < last):
                last, pressed = left, True
                limit = self.clock() + WAIT
                self._tap(button)
            else:
                self.sleep(SETTLE)
        return pressed

    def _buy(self, name: str, title: str) -> bool:
        prices, most = TURNS[name].prices, self.turns[name]
        last, bought = None, False
        opened = False
        limit = self.clock() + PATIENCE
        while self.clock() < limit:
            words = self._look()
            if asks_to_spend(words):
                if last is None or not self._accept(words, title, {prices[last.index]}):
                    self._refuse(words)
                    return bought
                continue
            offer = OFFERS[name](words)
            if rewarded(words):
                self._tap_at(from_bottom(BLANK, self.height))
            elif offer and (last is None or offer.left < last.left):
                bought = last is not None
                if offer.index >= most:
                    return True
                price, last = prices[offer.index], offer
                opened = False
                limit = self.clock() + PATIENCE
                self._tap(offer.button)
                if price and name in AT_ONCE:
                    self._note(title, price)
            elif name == "donate" and not opened and (button := donate_door(words)):
                opened = True
                self._tap(button)
            elif offer is None and seen(words, "Nhấn vào chỗ trống"):
                self._tap_at(from_bottom(BLANK, self.height))
            else:
                self.sleep(SETTLE)
        return bought

    def _accept(self, words: list[Word], title: str, prices: set[int]) -> bool:
        asked = [word for word in words if any(holds(word.text, sign) for sign in SPENDING)]
        button = lowest(words, "Xác nhận", 0)
        price = max(numbers(asked) & prices, default=0)
        if not button or not price:
            return False
        self._tap(button)
        self._note(title, price)
        return True

    def _note(self, title: str, price: int) -> None:
        self.outcome.spent += price
        log.info(Message("log.spent", {"errand": Message(title), "price": price}))

    def _send_voyages(self) -> bool:
        sent = refreshed = paid = moved = missed = 0
        refused: set[str] = set()
        while sent < MOST_VOYAGES and missed < TRIES:
            words = self._look()
            if asks_to_spend(words):
                agree = lowest(words, "Xác nhận", 0)
                if paid and agree and seen(words, "để làm mới"):
                    self._tap(agree)
                    continue
                self._refuse(words)
                break
            if rewarded(words) or (not on_voyages(words) and seen(words, "Nhấn vào chỗ trống")):
                self._tap_at(from_bottom(BLANK, self.height))
                continue
            if (left := energy(words)) is not None and left < VOYAGE_ENERGY:
                break
            shown = voyages(words)
            wanted = [voyage for voyage in shown if voyage.quality >= self.voyage_from]
            if voyage := next((voyage for voyage in wanted if voyage.key not in refused), None):
                missed = 0
                went = self._send(voyage, [other.key for other in shown].count(voyage.key))
                if went:
                    sent += 1
                elif went is not None:
                    refused.add(voyage.key)
            elif shown and moved < TRIES and not (refreshed and shown[-1].quality < self.voyage_from):
                self.device.swipe(self.height, up=True)
                self.sleep(SETTLE)
                moved += 1
            elif not refused and refreshed < REFRESHES and (button := self._refresh_button(words, paid)):
                refreshed += 1
                if not free_refresh(words) and not tickets(words):
                    paid += 1
                    self._note("errand.voyage", REFRESH_PRICE)
                for _ in range(moved):
                    self.device.swipe(self.height, up=False)
                moved = 0
                self._tap(button)
                words = self._look()
                if seen(words, "chưa nhận, tiếp tục") and (button := lowest(words, "Xác nhận", 0)):
                    self._tap(button)
            else:
                missed += 1
                self.sleep(SETTLE)
        log.info(Message("log.voyages_sent", {"count": sent}))
        return True

    def _refresh_button(self, words: list[Word], paid: int) -> Word | None:
        if free := free_refresh(words):
            return free
        button = next((word for word in words if holds(word.text, "Làm mới")), None)
        if not button or not self.use_up_energy:
            return None
        if tickets(words):
            return button
        x, y = centre(button)
        beside = [word for word in words if abs(centre(word)[1] - y) < LINE_GAP and centre(word)[0] <= x]
        return button if paid < PAID_REFRESHES and REFRESH_PRICE in numbers(beside) else None

    def _send(self, voyage: Voyage, before: int) -> bool | None:
        self._tap(voyage.button)
        words = self._look()
        if seen(words, PICKING):
            if not self.quick_settled:
                self.quick_settled = True
                self._tap_at(from_bottom(BLANK, self.height))
                words = self._look()
                if on_voyages(words) and (toggle := lowest(words, "Phái nhanh", 0)):
                    self._tap(toggle)
                return None
            self._press(Tap("Phái nhanh", when=PICKING, optional=True), False)
            self._press(Tap("Phái", when=PICKING, optional=True), False)
            self.sleep(SETTLE - BRISK)
            words = self._look()
        else:
            self.quick_settled = True
        if seen(words, PICKING) or not on_voyages(words):
            self._tap_at(from_bottom(BLANK, self.height))
            return False
        return [other.key for other in voyages(words)].count(voyage.key) < before

    def _sweep_dungeons(self, title: str) -> bool:
        swept: set[str] = set()
        self.sleep(SETTLE - BRISK)
        self.device.swipe(self.height, up=False)
        self.sleep(SETTLE)
        for page in range(TRIES):
            for enter in floors(self._look()):
                self._tap_at(enter)
                self._sweep(title, swept)
            if page == 0:
                self.device.swipe(self.height, up=True)
                self.sleep(SETTLE)
        return bool(swept)

    def _sweep(self, title: str, swept: set[str]) -> None:
        limit = self.clock() + WAIT
        presses = 0
        while self.clock() < limit:
            words = self._look()
            button = sweep_button(words)
            if asks_to_spend(words):
                if not self.buy_dungeons or not self._accept(words, title, SWEEPS):
                    self._refuse(words)
                break
            if seen(words, "Hiện có ải cao hơn") and (agree := lowest(words, "Xác nhận", 0)):
                self._tap(agree)
            elif rewarded(words) or (not button and seen(words, "Nhấn vào chỗ trống")):
                self._tap_at(from_bottom(BLANK, self.height))
            elif presses > self.buy_dungeons:
                break
            elif button:
                name = dungeon_named(words, button) or str(len(swept))
                if presses == 0 and name in swept:
                    break
                swept.add(name)
                if not sweeps_left(words) and not self.buy_dungeons:
                    break
                presses += 1
                x, y = centre(button)
                self._tap_at((x, y - ICON))
            elif floors(words):
                return
            else:
                self.sleep(SETTLE)
        for _ in range(TRIES):
            if sweep_button(self._look()):
                self._tap_at(from_bottom(BLANK, self.height))

    def _press(self, tap: Tap, search: bool) -> bool | None:
        limit = self.clock() + (BRIEF if tap.optional else WAIT)
        swipes = iter(FROM_TOP if tap.scroll else SEARCH)
        height = 0
        while self.clock() < limit:
            words = self._look()
            if asks_to_spend(words):
                self._refuse(words)
                return None
            if tap.when and not seen(words, tap.when):
                if closable(words) and not tap.optional:
                    self._tap_at(from_bottom(BLANK, self.height))
                else:
                    self.sleep(SETTLE)
                continue
            found = matching([*words, *joined(words)], tap.text) if tap.text else []
            if tap.never:
                found = [word for word in found if likeness(word.text, tap.never) < likeness(word.text, tap.text)]
            if tap.scroll:
                found = [word for word in found if centre(word)[1] > HEADER]
                resting = bool(found) and abs(centre(found[0])[1] - height) < STILL
                height = centre(found[0])[1] if found else 0
                if found and not resting:
                    continue
            if not found and tap.unless and seen(words, tap.unless):
                return True
            if rewarded(words) or (not found and closable(words)):
                self._tap_at(from_bottom(BLANK, self.height))
                continue
            if tap.top or tap.bottom:
                self._tap_at(tap.top or from_bottom(tap.bottom, self.height), BRISK)
                return True
            if found:
                aside = sorted(found, key=lambda word: (abs(centre(word)[0] - MIDDLE) > CORNER, -word.box[1]))
                for word in found if tap.every else aside[:1]:
                    x, y = centre(word)
                    self._tap_at((tap.across or x, y - tap.lift), SETTLE if tap.every else BRISK)
                return True
            if (search or tap.scroll) and (up := next(swipes, None)) is not None:
                self.device.swipe(self.height, up=up)
                limit += SETTLE * 3
            self.sleep(SETTLE)
        return False

    def _look(self) -> list[Word]:
        frame = self.device.look()
        self.height = frame.height
        return self._checked(self.read(frame))

    def _checked(self, words: list[Word]) -> list[Word]:
        if not taken_over(words):
            return words
        if self.entered:
            raise DeviceError("problem.logged_in_elsewhere")
        if button := lowest(words, "Xác nhận", 0):
            self._tap(button)
        return []

    def _tap(self, word: Word) -> None:
        self._tap_at(centre(word))

    def _tap_at(self, point: tuple[int, int], pause: float = SETTLE) -> None:
        self.device.tap(*point)
        self.sleep(pause)

    def _open_menu(self) -> bool:
        limit = self.clock() + LOST_AFTER
        lost = 0
        asked = False
        while self.clock() < limit:
            words = self._look()
            if asks_to_spend(words):
                self._refuse(words)
            elif on_menu(words) and not in_city(words, self.height):
                self.entered = True
                return True
            elif button := lowest([*words, *joined(words)], "Vào game", 0):
                self._tap(button)
            elif in_city(words, self.height) and not asked:
                asked = True
                self._tap_at(from_bottom(MENU, self.height))
            else:
                asked = False
                lost += 1
                self._tap_at(from_bottom(BLANK if lost % 3 == 1 else BACK, self.height))
        return False

    def _open_city(self) -> bool:
        limit = self.clock() + LOST_AFTER
        lost = 0
        while self.clock() < limit:
            words = self._look()
            if asks_to_spend(words):
                self._refuse(words)
            elif closable(words):
                self._tap_at(from_bottom(BLANK, self.height))
            elif in_city(words, self.height):
                self.entered = True
                return True
            elif button := lowest([*words, *joined(words)], "Vào game", 0):
                self._tap(button)
            else:
                lost += 1
                self._tap_at(from_bottom(BLANK if lost % 5 == 0 else BACK, self.height))
        return False

    def _open_list(self) -> list[Word]:
        for _ in range(TRIES + 1):
            words = self._look()
            while rewarded(words):
                self._tap_at(from_bottom(BLANK, self.height))
                words = self._look()
            if on_list(words):
                return words
            if self._open_menu() and self._press(Tap("Nhiệm vụ"), False):
                self.sleep(SETTLE - BRISK)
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

    def _do(self, errand: Errand) -> None:
        if errand.name in OFFERS:
            self._buy(errand.name, errand.title)
            return
        pressed = dict.fromkeys(errand.steps, 0)
        finished = False
        limit = self.clock() + PATIENCE
        while self.clock() < limit:
            words = self._look()
            if asks_to_spend(words):
                log.info(Message("log.errand_costs", {"errand": Message(errand.title)}))
                self._refuse(words)
                return
            if finished:
                return
            step, button = self._next(words, pressed)
            if button is None:
                if any(pressed.values()) and on_list(words):
                    return
                self.sleep(SETTLE)
                continue
            pressed[step] += 1
            limit = self.clock() + PATIENCE
            self._tap(button)
            finished = all(pressed[step] >= step.most for step in errand.steps)

    def _next(self, words: list[Word], pressed: dict[Step, int]):
        for step in pressed:
            if pressed[step] < step.most and (button := lowest(words, step.text, 0)):
                return step, button
        return None, None
