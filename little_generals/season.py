import json
import re
from datetime import date, datetime, time, timedelta

from little_generals.layout import Word, likeness, without_accents
from little_generals.settings import data_dir

OPENS_AT = time(8, 0)
HERO_OPENS_AT = time(10, 0)
KNOWN_START = date(2026, 12, 29)
SEASON_DAYS = 28
CYCLE_DAYS = 31
CHAPTER_OFFSETS = (0, 7, 14, 21)

LABEL = "dem nguoc mua giai"
LABEL_ROWS = (170, 250)
DAYS_LEFT = re.compile(r"(\d{1,2})\s*n[a-z]*\s*(\d{1,2})\s*g")
CLOCK_LEFT = re.compile(r"(\d{1,2}):(\d\d):(\d\d)")


def stored_start() -> date | None:
    try:
        stored = json.loads((data_dir() / "season.json").read_text(encoding="utf-8"))
        return date.fromisoformat(stored["start"])
    except (OSError, ValueError, KeyError, TypeError):
        return None


def store_start(start: date) -> None:
    (data_dir() / "season.json").write_text(json.dumps({"start": start.isoformat()}), encoding="utf-8")


def is_known(day: date) -> bool:
    start = stored_start()
    return start is not None and 0 <= (day - start).days < SEASON_DAYS


def time_left(words: list[Word]) -> timedelta | None:
    line = sorted((w for w in words if LABEL_ROWS[0] < w.box[1] < LABEL_ROWS[1]), key=lambda w: w.box[0])
    text = without_accents(" ".join(word.text for word in line))
    label = re.split(r"\d", text, maxsplit=1)[0]
    if likeness(label, LABEL) < 0.6:
        return None
    if found := CLOCK_LEFT.search(text):
        hours, minutes, seconds = map(int, found.groups())
        left = timedelta(hours=hours, minutes=minutes, seconds=seconds)
    elif found := DAYS_LEFT.search(text):
        days, hours = map(int, found.groups())
        left = timedelta(days=days, hours=hours, minutes=30)
    else:
        return None
    return left if left <= timedelta(days=SEASON_DAYS) else None


def start_from(now: datetime, left: timedelta) -> date | None:
    end = now + left
    day = (end - timedelta(hours=OPENS_AT.hour) + timedelta(hours=12)).date()
    if abs(datetime.combine(day, OPENS_AT) - end) > timedelta(hours=1):
        return None
    return day - timedelta(days=SEASON_DAYS)


def chapter_opening(day: date) -> int | None:
    offset = (day - (stored_start() or KNOWN_START)).days % CYCLE_DAYS
    return CHAPTER_OFFSETS.index(offset) + 1 if offset in CHAPTER_OFFSETS else None


def next_hero(now: datetime) -> datetime:
    today = datetime.combine(now.date(), HERO_OPENS_AT)
    return today if today > now else today + timedelta(days=1)


def upcoming(now: datetime, chapters: tuple[int, ...], count: int) -> list[tuple[datetime, int]]:
    found: list[tuple[datetime, int]] = []
    for ahead in range(CYCLE_DAYS * count + 1):
        opening = datetime.combine(now.date() + timedelta(days=ahead), OPENS_AT)
        chapter = chapter_opening(opening.date())
        if chapter in chapters and opening > now:
            found.append((opening, chapter))
        if len(found) == count:
            break
    return found
