import logging
from importlib.metadata import entry_points

GROUP = "little_generals.engine"
log = logging.getLogger("bot")


def installed() -> str:
    return next((point.name for point in entry_points(group=GROUP)), "")


def choose(climber):
    for point in entry_points(group=GROUP):
        try:
            chosen = point.load()(climber)
        except Exception:
            log.exception("the %s engine did not start, using the built-in one", point.name)
            return climber
        log.info("engine: %s", point.name)
        return chosen
    return climber
