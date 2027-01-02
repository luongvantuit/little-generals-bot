import logging
import time
from collections import deque
from dataclasses import dataclass
from functools import partial

from little_generals.daily import (
    BRISK,
    ICON,
    LOST_AFTER,
    MARCH,
    NIGHTMARE_DOOR,
    SETTLE,
    TOWER_DOOR,
    TOWERS,
    TRIES,
    WAIT,
    Runner,
    Tap,
    asks_to_spend,
    centre,
    closable,
    holds,
    in_city,
    joined,
    lowest,
    matching,
    rewarded,
    seen,
)
from little_generals.layout import BLANK, Word, from_bottom, likeness
from little_generals.messages import Message
from little_generals.turns import climb_limits

NEXT = ("Tầng sau", "Ải sau", "Chương sau")
LOSS = ("Mặc trang bị", "Chiêu mộ danh tướng", "Cách tăng", "Tác chiến thất bại")
SKIP = (649, 1057)
LOWER = 850
ROUND_LINE = (120, 250)
REFUSED = 4
ROUND = 10
SOUL = "Tháp Hồn"
WHYS = {
    "stuck": "climbed.stuck",
    "finished": "climbed.finished",
    "closed": "climbed.closed",
    "lineup": "climbed.lineup",
    "unreachable": "climbed.unreachable",
}
log = logging.getLogger("bot")


@dataclass(frozen=True)
class Tower:
    place: str
    title: str
    door: str
    lift: int = 0


PLACES = (
    Tower("main", "tower.main", ""),
    Tower("trial", "tower.trial", "Tháp Thí Luyện", ICON),
    Tower("nightmare", "tower.nightmare", TOWERS, NIGHTMARE_DOOR),
    Tower("souls", "tower.soul_qin", "Tháp Hồn Tần", -TOWER_DOOR),
    Tower("souls", "tower.soul_han", "Tháp Hồn Hán", -TOWER_DOOR),
    Tower("souls", "tower.soul_tang", "Tháp Hồn Đường", -TOWER_DOOR),
    Tower("souls", "tower.soul_song", "Tháp Hồn Tống", -TOWER_DOOR),
)
SOULS = tuple(tower.door for tower in PLACES if tower.place == "souls")


@dataclass
class Visit:
    tower: Tower
    won: int = 0
    lost: int = 0
    row: int = 0
    why: str = ""


def door_of(words: list[Word], tower: Tower) -> Word | None:
    if tower.place != "souls":
        return next(iter(matching(words, tower.door)), None)
    doors = [word for word in words if holds(word.text, SOUL)]
    return next(
        (word for word in doors if max(SOULS, key=lambda name: likeness(word.text, name)) == tower.door),
        None,
    )


def first_of(words: list[Word], texts: tuple[str, ...]) -> Word | None:
    return next((word for text in texts if (word := lowest(words, text, 0))), None)


class Ascent(Runner):
    def __init__(self, device, read, losses: dict[str, int], clock=time.monotonic, sleep=time.sleep, **choices) -> None:
        super().__init__(device, read, clock, sleep)
        self.report = choices.get("report", lambda left: None)
        self.losses = climb_limits(losses)
        self.visits: list[Visit] = []

    def climb(self, chosen: tuple[str, ...]) -> list[Visit]:
        self.visits = [Visit(tower) for tower in PLACES if tower.place in chosen]
        waiting = deque(sorted(self.visits, key=lambda visit: self.losses[visit.tower.place] == 0))
        while waiting:
            self._tell(waiting)
            visit = waiting.popleft()
            limit = self.losses[visit.tower.place]
            log.info(Message("log.tower_started", {"tower": Message(visit.tower.title)}))
            visit.row = 0
            left = [visit, *waiting]
            visit.why = self._visit(visit, limit or ROUND, partial(self._tell, left))
            if visit.why == "stuck" and not limit:
                waiting.append(visit)
                continue
            log.info(self.told(visit))
        return self.visits

    def told(self, visit: Visit) -> Message:
        return Message(
            "log.tower_result",
            {
                "tower": Message(visit.tower.title),
                "why": Message(WHYS.get(visit.why, "climbed.stopped")),
                "won": visit.won,
                "lost": visit.lost,
            },
        )

    def _tell(self, waiting) -> None:
        self.report(list(dict.fromkeys(visit.tower.place for visit in waiting)))

    def _visit(self, visit: Visit, limit: int, tell) -> str:
        misses = 0
        while misses <= TRIES:
            before = visit.won + visit.lost
            opened = self._enter(visit.tower)
            if opened is None:
                return "closed"
            why = self._fight(visit, limit, tell) if opened else ""
            if why:
                return why
            misses = 0 if visit.won + visit.lost > before else misses + 1
            self.device.ensure_game()
        return "unreachable"

    def _enter(self, tower: Tower) -> bool | None:
        if not tower.door:
            return bool(self._open_city() and self._press(Tap(bottom=MARCH), False))
        on_page = self._go_back(TOWERS) or (self._open_city() and self._press(Tap("Thí Luyện", lift=ICON), True))
        if not on_page:
            return False
        limit = self.clock() + WAIT
        pressed = 0
        while self.clock() < limit:
            words = self._look()
            if pressed and not matching(words, TOWERS):
                return True
            if pressed == TRIES:
                return None
            if matching(words, TOWERS) and (door := door_of(words, tower)):
                x, y = centre(door)
                self._tap_at((x, y - tower.lift))
                pressed += 1
            else:
                self.sleep(SETTLE)
        return False

    def _glance(self, top: int = 0, bottom: int | None = None) -> list[Word]:
        words = self.read(self.frame, top, bottom)
        return [*words, *joined(words)]

    def _fight(self, visit: Visit, limit: int, tell) -> str:
        fighting, refused, pushed, entered = False, 0, 0, 0
        quiet = self.clock()
        while self.clock() - quiet < LOST_AFTER:
            self.frame = self.device.look()
            self.height = self.frame.height
            lower = self._glance(self.height * LOWER // 1280)
            if button := lowest(lower, "Vào trận chiến", 0):
                entered += 1
                if entered > REFUSED:
                    return "lineup"
                refused, fighting = 0, True
                self._tap_at(centre(button), BRISK)
                continue
            if button := first_of(lower, NEXT):
                if fighting:
                    visit.won, visit.row, fighting, pushed = visit.won + 1, 0, False, 0
                    quiet = self.clock()
                    self._count(tell)
                pushed += 1
                if pushed > REFUSED and (button := lowest(lower, "Xác nhận", 0)) is None:
                    return ""
                refused = 0
                self._tap_at(centre(button), BRISK)
                continue
            if seen(self._glance(*ROUND_LINE), "Lượt hiện tại"):
                fighting, entered, refused, quiet = True, 0, 0, self.clock()
                self._tap_at(from_bottom(SKIP, self.height), BRISK)
                continue
            words = self._checked(self._glance())
            agree = lowest(words, "Xác nhận", 0)
            if asks_to_spend(words):
                self._refuse(words)
            elif first_of(words, LOSS):
                if fighting:
                    visit.lost, visit.row, fighting = visit.lost + 1, visit.row + 1, False
                    quiet = self.clock()
                    self._count(tell)
                if agree:
                    self._tap(agree)
                    if visit.row >= limit:
                        return "stuck"
            elif agree and not matching(words, "Hủy"):
                if fighting and (seen(words, "Nhận thưởng") or seen(words, "Trở về")):
                    visit.won, visit.row, fighting = visit.won + 1, 0, False
                    quiet = self.clock()
                    self._count(tell)
                self._tap(agree)
            elif rewarded(words) or closable(words):
                self._tap_at(from_bottom(BLANK, self.height))
            elif button := first_of(words, ("Khiêu Chiến", "Thách")):
                if refused == REFUSED:
                    return "finished"
                refused, fighting = refused + 1, False
                self._tap(button)
            elif in_city(words, self.height) or matching(words, TOWERS):
                return ""
            else:
                self.sleep(BRISK)
        return ""

    def _count(self, tell) -> None:
        fights = sum(visit.won + visit.lost for visit in self.visits)
        losses = sum(visit.lost for visit in self.visits)
        log.info(Message("log.play", {"screen": "battle", "fights": fights, "losses": losses}))
        tell()
