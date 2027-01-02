import pytest
from PIL import Image

from little_generals import towers, worker
from little_generals.control import Control
from little_generals.device import DeviceError
from little_generals.frame import Frame
from little_generals.layout import Word
from little_generals.settings import Settings
from little_generals.turns import CLIMBS
from tests.game import Clock

DOORS = {
    "Tháp Hồn Tống": (244, 152),
    "Tháp Hồn Tần": (518, 56),
    "Tháp Hồn Đường": (519, 362),
    "Tháp Hồn Hán": (153, 502),
}
ELSEWHERE = [
    ("Tài khoản này đang đăng nhập ở thiết bị khác", 360, 590),
    ("Xác nhận", 360, 770),
    ("Nhấn vào chỗ trống để đóng", 360, 905),
]
CHALLENGE = {"main": "Thách", "trial": "Khiêu Chiến", "nightmare": "Khiêu Chiến"}


class Climbing:
    def __init__(self, fights, open_souls=("Tháp Hồn Hán",), **more):
        self.clock, self.page, self.place = Clock(), "login", ""
        self.fights = {place: list(results) for place, results in fights.items()}
        self.open_souls, self.rounds = open_souls, more.get("rounds", 1)
        self.empty, self.kicked = more.get("empty", ()), more.get("kicked", 0)
        self.locked_level, self.popup = more.get("locked_level", False), more.get("popup", False)
        self.left, self.played, self.strays, self.toasts, self.seen = 0, [], [], 0, 0

    def words(self):
        top = {"main": "Viễn Chinh", "trial": "BXH Tức Thời", "nightmare": "BXH Tức Thời"}
        pages = {
            "login": [("Vào game", 360, 924)],
            "city": [("Xuất", 56, 1240), ("Thí", 600, 400), ("Luyện", 600, 430), ("Lôi", 340, 500)],
            "towers": [
                *((name, *at) for name, at in DOORS.items()),
                ("Tháp Ác Mộng", 171, 943),
                ("Tháp Thí Luyện", 482, 736),
            ],
            "place": [
                (top.get(self.place, "BXH Tức Thời"), 200, 200),
                ("Tự động khiêu chiến", 360, 1000),
                (CHALLENGE.get(self.place, "Thách"), 360, 1060),
            ],
            "lineup": [("Bày trận nhanh", 180, 1084), ("Vào trận chiến", 531, 1084)],
            "battle": [("Lượt hiện tại: 1/15", 360, 180)],
            "won": [("Nhận thưởng", 360, 700), ("Xác nhận", 190, 1090), (self.onward(), 531, 1090)],
            "level": [("Nhận thưởng", 360, 700), ("Xác nhận", 360, 1090)],
            "last": [("Nhận thưởng", 360, 700), ("Xác nhận", 190, 1090), ("Trở về", 531, 1090)],
            "lost": [("Nâng Tướng", 250, 800), ("Mặc trang bị", 500, 800), ("Xác nhận", 354, 1090)],
            "elsewhere": ELSEWHERE,
            "gift": [("Chúc mừng nhận được", 360, 500), ("Nhấn vào chỗ trống để đóng", 360, 900)],
        }
        return pages[self.page]

    def onward(self):
        return "Ải sau" if self.place == "main" else "Tầng sau"

    def look(self, top=0):
        self.clock.sleep(0.3)
        self.seen += 1
        if self.kicked and self.seen > self.kicked:
            self.page = "elsewhere"
        return Frame(Image.new("RGBX", (720, 1280)))

    def read(self, frame, top=0, bottom=None):
        rows = range(top, bottom or 1280)
        return [Word(text, (x - 60, y - 15, x + 60, y + 15)) for text, x, y in self.words() if y in rows]

    def swipe(self, height, up):
        pass

    def ensure_game(self):
        pass

    def tap(self, x, y):
        text = next((t for t, wx, wy in self.words() if abs(wx - x) <= 60 and abs(wy - y) <= 15), "")
        near = lambda cx, cy: abs(x - cx) + abs(y - cy) < 30  # noqa: E731
        if near(61, 1215) and self.page in ("place", "towers"):
            self.page = "towers" if self.page == "place" and self.place != "main" else "city"
        elif self.page == "login" and text:
            self.page = "city"
        elif self.page == "city" and near(56, 1201):
            self.page, self.place = "place", "main"
        elif self.page == "city" and abs(x - 600) < 60 and 340 < y < 400:
            self.page = "towers"
        elif self.page == "towers":
            soul = [name for name, (wx, wy) in DOORS.items() if abs(wx - x) < 80 and 60 < y - wy < 160]
            if soul and soul[0] in self.open_souls:
                self.page, self.place = "place", soul[0]
            elif near(171, 1081):
                self.page, self.place = "place", "nightmare"
            elif near(482, 691):
                self.page, self.place = "place", "trial"
        elif self.page == "place" and text == CHALLENGE.get(self.place, "Thách"):
            if self.fights.get(self.place):
                self.page = "lineup"
            else:
                self.toasts += 1
        elif self.page == "lineup" and text == "Vào trận chiến" and self.place not in self.empty:
            self.start()
        elif self.page == "battle" and abs(x - 649) < 20 and abs(y - 1057) < 20:
            self.left -= 1
            if not self.left:
                self.end()
        elif self.page in ("won", "last", "level", "lost"):
            self.leave(text)
        elif self.page == "elsewhere" and text:
            self.page = "login"
        elif self.page == "gift" and not text:
            self.page = "place"
        elif text:
            self.strays.append((self.page, text))

    def start(self):
        self.page, self.left = "battle", self.rounds

    def end(self):
        won = self.fights[self.place].pop(0)
        self.played.append((self.place, won))
        self.page = "lost" if not won else "won" if self.fights[self.place] else "last"
        if won and self.locked_level:
            self.page = "won"

    def leave(self, text):
        if text == self.onward() and not self.locked_level:
            self.start()
        elif text in ("Xác nhận", "Trở về"):
            self.page = "city" if self.place == "main" else "gift" if self.popup else "place"


def climb(game, chosen, **losses):
    reports = []
    ascent = towers.Ascent(game, game.read, losses, game.clock, game.clock.sleep, report=reports.append)
    visits = ascent.climb(chosen)
    return {visit.tower.title: (visit.why, visit.won, visit.lost) for visit in visits}, reports


def test_a_tower_is_climbed_until_the_losses_in_a_row_reach_the_limit():
    game = Climbing({"trial": [True, False, True, True, False, False, True]})
    results, _ = climb(game, ("trial",), trial=2)
    assert results == {"tower.trial": ("stuck", 3, 3)}
    assert game.fights["trial"] == [True]
    assert game.strays == []


def test_the_main_stages_go_on_from_the_city_after_a_loss_and_end_when_none_is_left():
    game = Climbing({"main": [False, True, False, True]})
    results, _ = climb(game, ("main",), main=3)
    assert results == {"tower.main": ("finished", 2, 2)}


def test_every_team_of_a_nightmare_floor_is_skipped_through():
    game = Climbing({"nightmare": [True, True, False]}, rounds=3)
    results, _ = climb(game, ("nightmare",), nightmare=1)
    assert results == {"tower.nightmare": ("stuck", 2, 1)}


def test_only_the_soul_towers_open_today_are_climbed():
    game = Climbing({"Tháp Hồn Hán": [True, False], "Tháp Hồn Tống": [True]}, ("Tháp Hồn Hán", "Tháp Hồn Tống"))
    results, _ = climb(game, ("souls",), souls=1)
    assert results == {
        "tower.soul_qin": ("closed", 0, 0),
        "tower.soul_han": ("stuck", 1, 1),
        "tower.soul_tang": ("closed", 0, 0),
        "tower.soul_song": ("finished", 1, 0),
    }


def test_places_without_limit_come_last_and_take_turns_until_they_are_done():
    game = Climbing({"main": [False] * 25 + [True], "trial": [False] * 12 + [True], "nightmare": [False, True]})
    results, reports = climb(game, ("main", "trial", "nightmare"), main=0, trial=0, nightmare=1)
    assert results["tower.nightmare"] == ("stuck", 0, 1)
    assert results["tower.main"] == ("finished", 1, 25)
    assert results["tower.trial"] == ("finished", 1, 12)
    order = [place for place, _ in game.played]
    assert order[0] == "nightmare"
    assert order[1:12] == ["main"] * 10 + ["trial"]
    assert reports[0] == ["nightmare", "main", "trial"]
    assert reports[-1] == ["main"]


def test_an_empty_line_up_is_left_alone():
    results, _ = climb(Climbing({"trial": [True]}, empty=("trial",)), ("trial",))
    assert results == {"tower.trial": ("lineup", 0, 0)}


def test_a_next_button_that_does_nothing_ends_the_climb():
    game = Climbing({"main": [True]}, locked_level=True)
    results, _ = climb(game, ("main",))
    assert results == {"tower.main": ("finished", 1, 0)}


def test_a_pop_up_over_the_page_is_closed_before_the_next_challenge():
    game = Climbing({"trial": [False, False, True]}, popup=True)
    results, _ = climb(game, ("trial",), trial=5)
    assert results == {"tower.trial": ("finished", 1, 2)}
    assert game.strays == []


def test_the_bot_stops_when_the_player_logs_in_elsewhere():
    game = Climbing({"trial": [False] * 50}, kicked=40)
    with pytest.raises(DeviceError, match="another device"):
        climb(game, ("trial",), trial=0)
    assert game.page == "elsewhere"


def test_an_old_notice_of_another_login_is_closed_when_the_player_starts_the_bot():
    game = Climbing({"trial": [True]})
    game.page = "elsewhere"
    assert climb(game, ("trial",))[0] == {"tower.trial": ("finished", 1, 0)}


@pytest.fixture
def home(tmp_path, monkeypatch):
    monkeypatch.setenv("LITTLE_GENERALS_HOME", str(tmp_path / "home"))


def test_the_chosen_places_and_limits_are_kept_clean(home):
    Control().save({"climbs": ["souls", "moon", "main"], "climb_losses": {"main": 0, "trial": "x", "souls": -4}})
    settings = Settings.load()
    assert settings.climbs == ("main", "souls")
    assert settings.climb_losses == {"main": 0, "trial": 3, "nightmare": 3, "souls": 0}
    assert {tower.place for tower in towers.PLACES} == set(CLIMBS)


def test_a_climb_paused_by_a_race_goes_on_after_it(home, monkeypatch):
    seen = []
    monkeypatch.setattr(worker, "run_towers", lambda climber, chosen: seen.append(chosen))
    worker.keep_progress(pid=1, mode="towers", left=["souls", "main"], resume=True)
    worker.resume_daily("climber")
    assert seen == [("main", "souls")]
