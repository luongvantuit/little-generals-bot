from datetime import date, datetime

import pytest

from little_generals import season, worker
from little_generals.layout import Word


@pytest.fixture(autouse=True)
def home(tmp_path, monkeypatch):
    monkeypatch.setenv("LITTLE_GENERALS_HOME", str(tmp_path / "home"))


def line(*texts):
    return [Word(text, (43 + 150 * i, 195, 180 + 150 * i, 229)) for i, text in enumerate(texts)]


@pytest.mark.parametrize(
    ("now", "texts", "start"),
    [
        (datetime(2026, 12, 29, 9, 24), ["Đm ngưc Mùa Gii:27 ngày22 giò"], date(2026, 12, 29)),
        (datetime(2026, 12, 29, 8, 0, 5), ["Đm ngưc Mùa Gii:", "27 ngày 23 gi"], date(2026, 12, 29)),
        (datetime(2027, 1, 12, 7, 59), ["Đếm ngược Mùa Giải:14 ngày 0 giờ"], date(2026, 12, 29)),
        (datetime(2026, 12, 25, 19, 43, 3), ["Đm nguc Mùa Gii:12:16:57"], date(2026, 11, 28)),
        (datetime(2027, 1, 7, 12, 30), ["Đếm ngược Mùa Giải:20 ngày 19 giờ"], date(2026, 12, 31)),
    ],
)
def test_the_season_start_is_read_from_the_countdown(now, texts, start):
    assert season.start_from(now, season.time_left(line(*texts))) == start


@pytest.mark.parametrize("text", ["Ải 2-1 ngày 8 mở khóa", "Đếm ngược Mùa Giải:", "Đếm ngược Mùa Giải:77 ngày 3 giờ"])
def test_other_text_is_not_a_countdown(text):
    assert season.time_left(line(text)) is None


def test_a_countdown_that_does_not_end_at_eight_is_refused():
    left = season.time_left(line("Đếm ngược Mùa Giải:27 ngày 2 giờ"))
    assert season.start_from(datetime(2026, 12, 29, 9, 24), left) is None


def test_a_server_with_other_dates_gets_its_own_openings():
    season.store_start(date(2026, 12, 31))
    assert season.upcoming(datetime(2027, 1, 1), (1, 2, 3, 4), 5) == [
        (datetime(2027, 1, 7, 8), 2),
        (datetime(2027, 1, 14, 8), 3),
        (datetime(2027, 1, 21, 8), 4),
        (datetime(2027, 1, 31, 8), 1),
        (datetime(2027, 2, 7, 8), 2),
    ]


class FakeClimber:
    def __init__(self, answers):
        self.answers, self.device, self.sight = list(answers), self, self

    def look(self):
        return None

    def upper_words(self, frame):
        return line(self.answers.pop(0))


def test_the_countdown_is_read_once_a_season(monkeypatch):
    monkeypatch.setattr(worker.time, "sleep", lambda seconds: None)
    now = datetime.now()
    end = datetime.combine(now.date(), season.OPENS_AT) + worker.timedelta(days=10)
    hours = int((end - now).total_seconds() // 3600)
    climber = FakeClimber(["Ải 2-1 ngày 8 mở khóa", f"Đếm ngược Mùa Giải:{hours // 24} ngày {hours % 24} giờ"])
    worker.read_season(climber)
    assert season.stored_start() == end.date() - worker.timedelta(days=28)
    worker.read_season(climber)
    assert climber.answers == []
