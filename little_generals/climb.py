import logging
import time
from dataclasses import dataclass

from little_generals.layout import ABOVE_MENU, ADVENTURE_ICON, BACK, BLANK, SAFE
from little_generals.messages import Message
from little_generals.pace import Pace
from little_generals.sight import ENTRIES, Sight

REFUSED_AFTER = 4.0
LOST_AFTER = 45.0
STUCK_AFTER = 8.0
UNSETTLED_LOOKS = 8
PRESS_AGAIN = 0.3
WHOLE_AFTER = 1.5
BLANK_EVERY = 0.5
BACK_EVERY = 12
GATE_HOLD = 0.6
HIGH_PRESSES = 4
WALK_SETTLE = 0.6
SAFE_EVERY = 0.2
SAFE_BACK_EVERY = 30
WALK_BLANK_EVERY = 0.3
WALK_BACK_EVERY = 24
FIGHT_TOP = 0.75
WALK_TOP = 0.65
WALK = ("login", "city", "adventure", "realm")
FIGHT = ("stage", "hero", "lineup", "battle", "next", "loss", "confirm")
GATES = {"sea": "stage", "hero": "hero"}
log = logging.getLogger("bot")


@dataclass
class Result:
    ended: str = "lost"
    fights: int = 0
    losses: int = 0


class Climber:
    def __init__(self, device, sight: Sight, pace: Pace | None = None, clock=time.monotonic, sleep=time.sleep) -> None:
        self.device = device
        self.sight = sight
        self.pace = pace or Pace()
        self.clock = clock
        self.sleep = sleep

    def log_in(self) -> None:
        if self.sight.settled("login"):
            self.device.tap(*self.sight.target("login"))

    def climb(self, until: float, fight: bool = True, max_fights: int = 0, mode: str = "sea") -> Result:
        result = Result()
        gate, self.sight.mode = GATES[mode], mode
        last, before, place, since, pressed = "", "", "", self.clock(), 0.0
        progress = self.clock()
        stage_pressed: float | None = None
        entered = float("-inf")
        looks = swipes = blanks = presses = 0
        entry_seen: tuple[int, int] | None = None
        while True:
            now = self.clock()
            if now >= until:
                result.ended = "time is up"
                return result
            fighting = last in FIGHT or (not last and before in FIGHT and now - since < WHOLE_AFTER)
            walking = place in WALK
            wanted = (*WALK, gate) if walking else FIGHT
            top = 0.0
            if last != "realm" and (walking or fighting) and not self.sight.missing(wanted):
                top = WALK_TOP if walking else FIGHT_TOP
            frame = self.device.look(top)
            screen = self.sight.screen(frame, wanted if walking else None)
            if screen == "realm" and top:
                frame = self.device.look()
            now = self.clock()
            if screen != last:
                log.info(Message("log.play", {"screen": screen, "fights": result.fights, "losses": result.losses}))
                if screen == "battle":
                    result.fights += 1
                    log.info(Message("log.fight", {"number": result.fights}))
                elif screen == "loss":
                    result.losses += 1
                if screen in FIGHT and place not in FIGHT:
                    self.pace.restart()
                before, place = last, screen or place
                last, since, looks, presses, pressed = screen, now, 0, 0, 0.0
                fresh = True
            else:
                fresh = False
            if screen:
                progress = now
                blanks = 0
            elif now - progress > LOST_AFTER:
                return result
            if screen in ("battle", "next", "lineup", "loss", "confirm", *WALK):
                stage_pressed = None

            if not screen:
                hero_fight = mode == "hero" and place in FIGHT
                every, back_every, spare = BLANK_EVERY, BACK_EVERY, BLANK
                if walking:
                    every, back_every = WALK_BLANK_EVERY, WALK_BACK_EVERY
                elif hero_fight:
                    every, back_every, spare = SAFE_EVERY, SAFE_BACK_EVERY, SAFE
                patience = 1.0
                if walking:
                    patience = 0.0 if place == "login" else WALK_SETTLE
                elif hero_fight and not self.sight.missing(FIGHT):
                    patience = 0.0
                if now - since >= patience and now - pressed > every:
                    blanks += 1
                    point = BACK if blanks % back_every == 0 else spare
                    self.device.tap(*self.sight.fixed(point, frame))
                    pressed = self.clock()
                continue

            looks += 1
            if screen != "battle" and not self.sight.settled(screen) and looks < UNSETTLED_LOOKS:
                continue

            if screen == "done":
                if now - since > 1.0:
                    result.ended = "finished"
                    return result
                continue
            if screen in GATES.values() and screen != gate:
                if now - pressed > 1.0:
                    self.device.tap(*self.sight.fixed(BACK, frame))
                    pressed = self.clock()
                continue
            if screen == gate and now - entered < GATE_HOLD:
                continue
            if screen == gate:
                if not fight:
                    result.ended = "ready"
                    return result
                if stage_pressed is not None and now - stage_pressed > REFUSED_AFTER:
                    result.ended = "finished" if mode == "hero" and result.fights else "locked"
                    return result
                if stage_pressed is None:
                    stage_pressed = now
            if screen in ("next", "loss", "confirm") and max_fights and result.fights >= max_fights:
                result.ended = "limit"
                return result
            if screen in ("next", "lineup", "loss", "confirm", "adventure") and now - since > STUCK_AFTER:
                self.sight.profile.forget(screen)
                last = ""
                continue
            if screen == "realm":
                spot = self.sight.entry(frame)
                if spot is None:
                    entry_seen = None
                    self.device.swipe(frame.height, up=swipes % 14 < 7)
                    swipes += 1
                    if swipes > 42:
                        return result
                    self.sleep(0.2)
                elif entry_seen == spot and (self.sight.settled(ENTRIES[mode]) or looks > UNSETTLED_LOOKS):
                    self.device.tap(*spot)
                    entry_seen = None
                    self.sleep(0.5)
                else:
                    entry_seen = spot
                continue
            if now - pressed < PRESS_AGAIN:
                continue
            spot = self.sight.fixed(ADVENTURE_ICON, frame) if screen == "city" else self.sight.target(screen)
            if screen in ("hero", "confirm") and presses < HIGH_PRESSES:
                spot = spot[0], min(spot[1], self.sight.fixed(ABOVE_MENU, frame)[1])
            self._press(spot, screen in FIGHT and (fresh or pressed == 0.0))
            presses += 1
            pressed = self.clock()
            if screen == "lineup":
                entered = pressed

    def _press(self, spot: tuple[int, int], paced: bool) -> None:
        if paced and self.sight.mode == "sea":
            self.pace.wait()
        self.device.tap(*spot)
