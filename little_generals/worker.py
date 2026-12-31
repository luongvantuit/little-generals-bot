import logging
import os
import signal
import sys
import time
from datetime import date, datetime, timedelta
from datetime import time as clock
from logging.handlers import RotatingFileHandler

from little_generals import engine, host, season, speech
from little_generals.climb import Climber, Result
from little_generals.device import Device, DeviceError
from little_generals.profile import Profile
from little_generals.settings import Settings, data_dir
from little_generals.sight import Sight

SEA_LEAD = timedelta(minutes=10)
HERO_LEAD = timedelta(minutes=5)
HERO_FIGHTS = 20
SEASON_LOOKS = 4
HERO_FROM = clock(9, 0)
STOPS_AT = clock(9, 50)
RETRY_WINDOW = timedelta(minutes=15)
RUN_LIMIT = timedelta(hours=1)
log = logging.getLogger("bot")


def log_path():
    return data_dir() / "bot.log"


def running_pid() -> int:
    path = data_dir() / "bot.lock"
    if not path.exists():
        return 0
    with open(path, "a+") as lock:
        if host.try_lock(lock):
            return 0
        lock.seek(0)
        return int(lock.read() or 0)


def set_up_log() -> None:
    handlers: list[logging.Handler] = [
        RotatingFileHandler(log_path(), maxBytes=1_000_000, backupCount=1, encoding="utf-8")
    ]
    if sys.stdout:
        handlers.append(logging.StreamHandler(sys.stdout))
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s", handlers=handlers)


def open_climber(device: Device, mode: str = "sea") -> Climber:
    device.ensure_game()
    name = device.profile_name()
    profile = Profile(data_dir() / "profiles" / f"{name}.npz", device.look().height)
    missing = profile.missing(mode)
    log.info("profile %s: %s", name, f"still to learn {', '.join(missing)}" if missing else "complete")
    return engine.choose(Climber(device, Sight(profile)))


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
        given_up = datetime.now() > opening + RETRY_WINDOW
        if part.ended in ("finished", "locked") and (total.fights or given_up):
            return total
        log.info("%s, entering again", part.ended)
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
            log.warning("not on the login page, restarting the game")
            device.restart_game()
    time.sleep(seconds_until(opening))


def report(climber: Climber, result: Result, began: float) -> None:
    seconds = time.monotonic() - began
    outcome = (result.ended, result.fights, result.losses, seconds)
    text = speech.result(*outcome, "en")
    log.info("%s; text read %d times; photo: %s", text, climber.sight.reads, climber.device.photograph("end").name)
    host.notify(speech.title(), speech.result(*outcome, speech.language()))


def read_season(climber: Climber) -> None:
    if season.is_known(date.today()):
        return
    for _ in range(SEASON_LOOKS):
        frame = climber.device.look()
        left = season.time_left(climber.sight.upper_words(frame))
        start = season.start_from(datetime.now(), left) if left else None
        if start:
            season.store_start(start)
            log.info("season started on %s, read from the game", start)
            return
        time.sleep(1.5)
    log.info("the season countdown was not read, the dates are computed")


def run(mode: str = "sea", max_fights: int = 0) -> None:
    climber = open_climber(Device(), mode)
    began, now = time.monotonic(), datetime.now()
    limit = max_fights or (HERO_FIGHTS if mode == "hero" else 0)
    report(climber, fight(climber, now - RETRY_WINDOW, now + RUN_LIMIT, limit, mode), began)
    if mode == "sea":
        read_season(climber)


def starts(day: date) -> list[datetime]:
    return [
        datetime.combine(day, season.OPENS_AT) - SEA_LEAD,
        datetime.combine(day, season.HERO_OPENS_AT) - HERO_LEAD,
    ]


def scheduled_sea(climber: Climber) -> None:
    opening = datetime.combine(date.today(), season.OPENS_AT)
    wait_at_login(climber, opening)
    log.info("logging in")
    began = time.monotonic()
    climber.log_in()
    report(climber, fight(climber, opening, datetime.combine(date.today(), STOPS_AT)), began)
    read_season(climber)


def scheduled_hero(climber: Climber) -> None:
    opening = datetime.combine(date.today(), season.HERO_OPENS_AT)
    climber.device.restart_game()
    for ready_at in (opening - timedelta(seconds=25), opening):
        climber.climb(time.monotonic() + max(20.0, seconds_until(ready_at)), fight=False, mode="hero")
        time.sleep(seconds_until(ready_at))
    began = time.monotonic()
    report(climber, fight(climber, opening, opening + RETRY_WINDOW, HERO_FIGHTS, "hero"), began)


def scheduled() -> None:
    settings = Settings.load()
    mode = "sea" if datetime.now().time() < HERO_FROM else "hero"
    if mode == "sea" and not (settings.sea and season.chapter_opening(date.today()) in settings.chapters):
        log.info("no chosen chapter opens today")
        return
    if mode == "hero" and not settings.hero:
        log.info("the hero challenge is off")
        return
    device = Device()
    try:
        (scheduled_sea if mode == "sea" else scheduled_hero)(open_climber(device, mode))
    finally:
        if settings.close_emulator:
            device.close_emulator()


def work(task) -> int:
    set_up_log()
    with open(data_dir() / "bot.lock", "a+") as lock:
        if not host.try_lock(lock):
            log.error("the bot is already running")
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
        log.info("stopped")
        return 1
    except (DeviceError, host.HostError) as error:
        log.error("failed: %s", error)
        host.notify(speech.title(), speech.problem(error))
        return 1
    except Exception as error:
        log.exception("unexpected error")
        host.notify(speech.title(), speech.problem(error))
        return 1
    return 0
