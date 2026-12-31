import logging
from importlib.metadata import entry_points

from little_generals.messages import Message

GROUP = "little_generals.engine"
log = logging.getLogger("bot")


def installed() -> str:
    return next((point.name for point in entry_points(group=GROUP)), "")


def choose(climber):
    for point in entry_points(group=GROUP):
        try:
            chosen = point.load()(climber)
        except Exception:
            log.exception(Message("log.engine_failed", {"name": point.name}))
            return climber
        log.info(Message("log.engine", {"name": point.name}))
        return chosen
    return climber
