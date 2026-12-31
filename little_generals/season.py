from datetime import date, datetime, time, timedelta

OPENS_AT = time(8, 0)
HERO_OPENS_AT = time(10, 0)
ANCHOR = date(2026, 9, 27)
CYCLE_DAYS = 31
CHAPTER_OFFSETS = (0, 7, 14, 21)


def chapter_opening(day: date) -> int | None:
    offset = (day - ANCHOR).days % CYCLE_DAYS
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
