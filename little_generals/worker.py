import contextlib
import json
import logging
import os
import signal
import sys
import time
from datetime import date, datetime, timedelta
from datetime import time as clock
from logging.handlers import RotatingFileHandler

from little_generals import daily, engine, host, season, speech, towers
from little_generals.climb import Climber, Result
from little_generals.device import Device, DeviceError
from little_generals.messages import Message, message_of
from little_generals.profile import Profile, button
from little_generals.settings import Settings, data_dir
from little_generals.sight import Sight
from little_generals.turns import CLIMBS

SEA_LEAD = timedelta(minutes=10)
HERO_LEAD = timedelta(minutes=5)
HERO_FIGHTS = 20
RUSH_BEFORE = timedelta(seconds=25)
RUSH_AFTER = timedelta(seconds=2)
SEASON_LOOKS = 4
HERO_FROM = clock(9, 0)
STOPS_AT = clock(9, 50)
RETRY_WINDOW = timedelta(minutes=15)
RUN_LIMIT = timedelta(hours=1)
DAILY_LIMIT = 30 * 60
YIELD_WAIT = 20.0
ENDINGS = {
    "finished": "ended.finished",
    "locked": "ended.locked",
    "ready": "ended.ready",
    "limit": "ended.limit",
    "time is up": "ended.time_is_up",
    "lost": "ended.lost",
}
log = logging.getLogger("bot")


def log_path():
    return data_dir() / "activity.log"


def running_pid() -> int:
    path = data_dir() / "bot.lock"
    if not path.exists():
        return 0
    with open(path, "a+") as lock:
        if host.try_lock(lock):
            return 0
        lock.seek(0)
        return int(lock.read() or 0)


def progress() -> dict:
    try:
        stored = json.loads((data_dir() / "daily.json").read_text(encoding="utf-8"))
        return stored if stored["day"] == date.today().isoformat() else {}
    except (OSError, ValueError, KeyError, TypeError):
        return {}


def keep_progress(**changes) -> None:
    stored = {**progress(), "day": date.today().isoformat(), **changes}
    (data_dir() / "daily.json").write_text(json.dumps(stored), encoding="utf-8")


def set_up_log() -> None:
    handlers: list[logging.Handler] = [
        RotatingFileHandler(log_path(), maxBytes=1_000_000, backupCount=1, encoding="utf-8")
    ]
    if sys.stdout:
        handlers.append(logging.StreamHandler(sys.stdout))
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s", handlers=handlers)


def note(message: Message) -> None:
    with open(log_path(), "a", encoding="utf-8") as file:
        file.write(f"{datetime.now():%Y-%m-%d %H:%M:%S} {message}\n")


def open_climber(device: Device, mode: str = "sea") -> Climber:
    device.ensure_game()
    name = device.profile_name()
    profile = Profile(data_dir() / "profiles" / f"{name}.npz", device.look().height)
    missing = profile.missing(mode)
    if missing and mode in ("sea", "hero"):
        log.info(Message("log.profile_missing", {"name": name, "buttons": [button(item) for item in missing]}))
    elif not missing:
        log.info(Message("log.profile_complete", {"name": name}))
    return engine.choose(Climber(device, Sight(profile)))


def ending(ended: str) -> Message:
    return Message(ENDINGS.get(ended, ended))


def seconds_until(moment: datetime) -> float:
    return max(0.0, (moment - datetime.now()).total_seconds())


def fight(climber: Climber, opening: datetime, until: datetime, max_fights: int = 0, mode: str = "sea") -> Result:
    total = Result()
    while True:
        part = climber.climb(time.monotonic() + seconds_until(until), max_fights=max_fights, mode=mode)
        total.ended = part.ended
        total.fights += part.fights
        total.losses += part.losses
        if part.ended in ("time is up", "limit"):
            return total
        if part.ended in ("finished", "locked") and datetime.now() < opening + RUSH_AFTER:
            total = Result()
            continue
        given_up = datetime.now() > opening + RETRY_WINDOW
        if part.ended in ("finished", "locked") and (total.fights or given_up):
            return total
        log.info(Message("log.entering_again", {"ended": ending(part.ended)}))
        climber.device.restart_game()


def wait_at_login(climber: Climber, opening: datetime) -> None:
    device = climber.device
    device.restart_game()
    for check_at in (opening - timedelta(minutes=5), opening - timedelta(seconds=75)):
        limit = time.monotonic() + 60
        while climber.sight.screen(device.look()) != "login" and time.monotonic() < limit:
            time.sleep(0.5)
        while climber.sight.profile.learned.get("login") and not climber.sight.settled("login"):
            if climber.sight.screen(device.look()) != "login" or time.monotonic() > limit:
                break
        time.sleep(seconds_until(check_at))
        device.ensure_game()
        if climber.sight.screen(device.look()) != "login":
            log.warning(Message("log.not_at_login"))
            device.restart_game()
    log.info(Message("log.waiting_at_login", {"time": f"{opening:%H:%M}"}))
    time.sleep(seconds_until(opening))


def report(climber: Climber, result: Result, began: float) -> None:
    seconds = time.monotonic() - began
    outcome = Message(
        "log.result",
        {
            "ended": ending(result.ended),
            "fights": result.fights,
            "losses": result.losses,
            "seconds": round(seconds),
            "reads": climber.sight.reads,
            "photo": climber.device.photograph("end").name,
        },
    )
    log.info(outcome)
    host.notify(speech.title(), speech.say(outcome))


def read_season(climber: Climber) -> None:
    if season.is_known(date.today()):
        return
    for _ in range(SEASON_LOOKS):
        frame = climber.device.look()
        left = season.time_left(climber.sight.upper_words(frame))
        start = season.start_from(datetime.now(), left) if left else None
        if start:
            season.store_start(start)
            log.info(Message("log.season_read", {"day": f"{start:%d/%m/%Y}"}))
            return
        time.sleep(1.5)
    log.info(Message("log.season_computed"))


def run_daily(climber: Climber, chosen: tuple[str, ...] | None = None) -> None:
    sight = climber.sight
    settings = Settings.load()
    errands = settings.errands if chosen is None else chosen

    def report_progress(done: list[str]) -> None:
        keep_progress(left=[name for name in errands if name not in done])

    keep_progress(pid=os.getpid(), mode="daily", left=list(errands), resume=False)
    runner = daily.Runner(
        climber.device,
        lambda frame: sight.reader.read(frame.large),
        turns=settings.turns,
        voyage_from=settings.voyage_from,
        buy_dungeons=settings.buy_dungeons,
        use_up_energy=settings.use_up_energy,
        report=report_progress,
    )
    outcome = runner.run(errands, time.monotonic() + DAILY_LIMIT)
    titles = {name: Message(title) for name, title in daily.TITLES.items()}
    said = Message(
        "log.daily_result",
        {
            "points": outcome.points,
            "spent": outcome.spent,
            "done": [titles[name] for name in outcome.done] or "-",
            "skipped": [titles[name] for name in outcome.skipped] or "-",
        },
    )
    log.info(said)
    (data_dir() / "daily.json").unlink(missing_ok=True)
    host.notify(speech.title(), speech.say(said))


def run_towers(climber: Climber, chosen: tuple[str, ...] | None = None) -> None:
    settings = Settings.load()
    reader = climber.sight.reader
    places = settings.climbs if chosen is None else chosen

    def report_progress(left: list[str]) -> None:
        keep_progress(pid=os.getpid(), mode="towers", left=left, resume=False)

    report_progress(list(places))
    ascent = towers.Ascent(
        climber.device,
        lambda frame, top=0, bottom=None: reader.read(frame.large[:bottom], top),
        settings.climb_losses,
        report=report_progress,
    )
    visits = ascent.climb(places)
    (data_dir() / "daily.json").unlink(missing_ok=True)
    said = Message("log.towers_done", {"won": sum(visit.won for visit in visits), "lost": sum(v.lost for v in visits)})
    log.info(said)
    host.notify(speech.title(), speech.say(said))


def run(mode: str = "sea", max_fights: int = 0, only: tuple[str, ...] = ()) -> None:
    device = Device()
    try:
        climber = open_climber(device, mode)
        if mode == "daily":
            run_daily(climber, only or None)
            return
        if mode == "towers":
            run_towers(climber)
            return
        began, now = time.monotonic(), datetime.now()
        opening = datetime.combine(now.date(), season.HERO_OPENS_AT)
        if mode == "hero" and opening - HERO_LEAD <= now < opening:
            rush_hero(climber, opening, max_fights or HERO_FIGHTS)
            return
        limit = max_fights or (HERO_FIGHTS if mode == "hero" else 0)
        report(climber, fight(climber, now - RETRY_WINDOW, now + RUN_LIMIT, limit, mode), began)
        if mode == "sea":
            read_season(climber)
    finally:
        device.release()


def starts(day: date) -> list[datetime]:
    return [
        datetime.combine(day, season.OPENS_AT) - SEA_LEAD,
        datetime.combine(day, season.HERO_OPENS_AT) - HERO_LEAD,
    ]


def scheduled_sea(climber: Climber) -> None:
    opening = datetime.combine(date.today(), season.OPENS_AT)
    wait_at_login(climber, opening)
    log.info(Message("log.logging_in"))
    began = time.monotonic()
    climber.log_in()
    report(climber, fight(climber, opening, datetime.combine(date.today(), STOPS_AT)), began)
    read_season(climber)


def rush_hero(climber: Climber, opening: datetime, max_fights: int) -> None:
    rush_at = opening - RUSH_BEFORE
    walk = climber.climb(time.monotonic() + max(20.0, seconds_until(rush_at)), fight=False, mode="hero")
    if walk.ended == "ready":
        log.info(Message("log.waiting_at_hero", {"time": f"{rush_at:%H:%M:%S}"}))
    time.sleep(seconds_until(rush_at))
    climber.device.ensure_game()
    log.info(Message("log.rushing", {"time": f"{opening:%H:%M}"}))
    result = fight(climber, opening, opening + RETRY_WINDOW, max_fights, "hero")
    report(climber, result, time.monotonic() - max(0.0, (datetime.now() - opening).total_seconds()))


def scheduled_hero(climber: Climber) -> None:
    climber.device.restart_game()
    rush_hero(climber, datetime.combine(date.today(), season.HERO_OPENS_AT), HERO_FIGHTS)


def due_mode() -> str:
    settings = Settings.load()
    if datetime.now().time() >= HERO_FROM:
        return "hero" if settings.hero else ""
    return "sea" if settings.sea and season.chapter_opening(date.today()) in settings.chapters else ""


def clear_way(lock) -> bool:
    lock.seek(0)
    pid = int(lock.read() or 0)
    if not pid or progress().get("pid") != pid or not due_mode():
        return False
    log.info(Message("log.daily_paused"))
    for force, patience in ((signal.SIGTERM, YIELD_WAIT), (getattr(signal, "SIGKILL", signal.SIGTERM), YIELD_WAIT)):
        with contextlib.suppress(OSError):
            os.kill(pid, force)
        limit = time.monotonic() + patience
        while time.monotonic() < limit:
            if host.try_lock(lock):
                keep_progress(resume=True)
                return True
            time.sleep(0.2)
    return False


def resume_daily(climber: Climber) -> None:
    stored = progress()
    if stored.get("resume") and stored.get("left"):
        log.info(Message("log.daily_resumed"))
        if stored.get("mode") == "towers":
            run_towers(climber, tuple(name for name in CLIMBS if name in stored["left"]))
        else:
            run_daily(climber, tuple(name for name in daily.NAMES if name in stored["left"]))


def scheduled() -> None:
    settings = Settings.load()
    mode = due_mode()
    if not mode:
        early = datetime.now().time() < HERO_FROM
        log.info(Message("log.no_chapter_today" if early else "log.hero_off"))
        return
    opening = season.OPENS_AT if mode == "sea" else season.HERO_OPENS_AT
    log.info(Message("log.auto_started", {"mode": Message(f"mode.{mode}"), "time": f"{opening:%H:%M}"}))
    device = Device()
    try:
        climber = open_climber(device, mode)
        (scheduled_sea if mode == "sea" else scheduled_hero)(climber)
        resume_daily(climber)
    finally:
        device.release()
        if settings.close_emulator:
            device.close_emulator()


def work(task, clear=None) -> int:
    set_up_log()
    with open(data_dir() / "bot.lock", "a+") as lock:
        if not host.try_lock(lock) and not (clear and clear(lock)):
            log.error(Message("problem.already_running"))
            return 1
        lock.truncate(0)
        lock.write(str(os.getpid()))
        lock.flush()
        return attempt(task)


def attempt(task) -> int:
    host.stay_awake()
    signal.signal(signal.SIGTERM, signal.default_int_handler)
    try:
        task()
    except KeyboardInterrupt:
        log.info(Message("log.stopped"))
        return 1
    except (DeviceError, host.HostError) as error:
        failure = Message("log.failed", {"reason": message_of(error)})
        log.error(failure)
        host.notify(speech.title(), speech.say(failure))
        return 1
    except Exception as error:
        failure = Message("log.unexpected", {"reason": str(error)[:120]})
        log.exception(failure)
        host.notify(speech.title(), speech.say(failure))
        return 1
    return 0
