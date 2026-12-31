import logging
import os
import signal
import sys
import time
from datetime import date, datetime, timedelta
from datetime import time as clock
from logging.handlers import RotatingFileHandler

from little_generals import host, season
from little_generals.climb import Climber, Result
from little_generals.device import Device, DeviceError
from little_generals.profile import Profile
from little_generals.settings import Settings, data_dir
from little_generals.sight import Sight

LEAD = timedelta(minutes=10)
STOPS_AT = clock(9, 50)
RETRY_WINDOW = timedelta(minutes=15)
RUN_LIMIT = timedelta(hours=1)
TITLE = "Little Generals Bot"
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


def open_climber(device: Device) -> Climber:
    device.ensure_game()
    name = device.profile_name()
    profile = Profile(data_dir() / "profiles" / f"{name}.npz")
    missing = profile.missing()
    log.info("profile %s: %s", name, f"still to learn {', '.join(missing)}" if missing else "complete")
    return Climber(device, Sight(profile))


def seconds_until(moment: datetime) -> float:
    return max(0.0, (moment - datetime.now()).total_seconds())


def fight(climber: Climber, opening: datetime, until: datetime, max_fights: int = 0) -> Result:
    total = Result()
    while True:
        part = climber.climb(time.monotonic() + seconds_until(until), max_fights=max_fights)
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
    text = f"{result.ended}: {result.fights} fights, {result.losses} losses, {seconds:.0f} seconds"
    log.info("%s; text read %d times; photo: %s", text, climber.sight.reads, climber.device.photograph("end").name)
    host.notify(TITLE, text)


def learn() -> None:
    climber = open_climber(Device())
    began = time.monotonic()
    report(climber, climber.climb(began + 300, fight=False), began)


def run(max_fights: int = 0) -> None:
    climber = open_climber(Device())
    began, now = time.monotonic(), datetime.now()
    report(climber, fight(climber, now - RETRY_WINDOW, now + RUN_LIMIT, max_fights), began)


def scheduled() -> None:
    settings = Settings.load()
    if season.chapter_opening(date.today()) not in settings.chapters:
        log.info("no chosen chapter opens today")
        return
    opening = datetime.combine(date.today(), season.OPENS_AT)
    device = Device()
    try:
        climber = open_climber(device)
        wait_at_login(climber, opening)
        log.info("logging in")
        report(climber, fight(climber, opening, datetime.combine(date.today(), STOPS_AT)), time.monotonic())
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
        host.notify(TITLE, str(error)[:120])
        return 1
    except Exception as error:
        log.exception("unexpected error")
        host.notify(TITLE, str(error)[:120])
        return 1
    return 0
