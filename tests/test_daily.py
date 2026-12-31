import pytest
from PIL import Image

from little_generals import daily
from little_generals.control import Control, ControlError
from little_generals.frame import Frame
from little_generals.layout import Word
from little_generals.settings import Settings
from tests.game import Clock

LIST = {
    "friends": ("Tặng hảo hữu Điểm Tình Bạn 5 lần", 10),
    "donate": ("Cúng Tế Bang 2 lần", 20),
    "recruit": ("Chiêu mộ 1 lần", 10),
    "dungeon": ("Tham dự PB Ngày 3 lần", 10),
    "arena": ("Tham dự khiêu chiến Đấu Trường 3 lần", 10),
}


class Town:
    def __init__(self, open_tasks=tuple(LIST), points=0, donated=0, free=True, no_effect=(), visible=10):
        self.clock = Clock()
        self.tasks = dict.fromkeys(open_tasks, "go")
        self.points, self.donated, self.free = points, donated, free
        self.swept, self.mine = set(), ""
        self.no_effect, self.visible, self.scroll = no_effect, visible, 0
        self.page, self.behind, self.spent, self.chests, self.taps = "login", "city", 0, 0, []

    def shown(self):
        if self.page != "list":
            return PAGES[self.page](self)
        words = [("Hằng Ngày", 120, 1200), ("Thành tựu", 360, 1200), (f"{self.points}/100", 360, 150)]
        order = {"get": 0, "go": 1}
        listed = sorted((state for state in self.tasks.items() if state[1] != "got"), key=lambda s: order[s[1]])
        for i, (name, state) in enumerate(listed[self.scroll : self.scroll + self.visible]):
            y = 300 + i * 150
            button = "Nhận  " if state == "get" else "Đến"
            words += [(LIST[name][0], 250, y), ("0/2", 250, y + 45), (button, 620, y + 20)]
        return words

    def look(self, top=0):
        self.clock.sleep(0.5)
        return Frame(Image.new("RGBX", (720, 1280)))

    def read(self, frame):
        return [Word(text, (x - 60, y - 15, x + 60, y + 15)) for text, x, y in self.shown()]

    def swipe(self, height, up):
        self.scroll += 1

    def finish(self, name):
        if name not in self.no_effect:
            self.tasks[name] = "get"

    def tap(self, x, y):
        text = next((t for t, wx, wy in reversed(self.shown()) if abs(wx - x) <= 60 and abs(wy - y) <= 15), "")
        self.taps.append((self.page, text))
        if self.page == "list" and text.strip() in ("Nhận", "Đến"):
            name = next(n for n, (t, _) in LIST.items() for s, _, wy in self.shown() if s == t and wy == y - 20)
            self.scroll = 0
            if text == "Đến":
                self.page = name
            else:
                self.tasks[name] = "got"
                self.points += LIST[name][1]
                self.page = "reward"
        elif self.page == "list" and text.endswith("/100"):
            self.chests += 1
            self.points = 0
        else:
            ACTIONS.get((self.page, text), lambda town: None)(self)
            if not text and self.page not in ("login", "list"):
                self.page = "list" if self.page == "reward" else "city"


def go(page):
    return lambda town: setattr(town, "page", page)


def enter(mine):
    def opened(town):
        town.mine, town.page = mine, "sweep"

    return opened


def donate(town):
    town.spent += 0 if town.donated < 2 else 20
    town.donated = max(2, town.donated + 1)
    town.finish("donate")
    town.page = "donate"


def recruit(town):
    town.finish("recruit")
    town.free = False


def sweep(town):
    town.swept.add(town.mine)
    if len(town.swept) == 2:
        town.finish("dungeon")


PAGES = {
    "login": lambda town: [("Vào game", 360, 924)],
    "city": lambda town: [("Nhiệm vụ", 80, 400), ("Chiêu mộ", 300, 700)],
    "reward": lambda town: [("Nhấn vào chỗ trống để đóng", 360, 900)],
    "friends": lambda town: [("Quản lý bạn bè", 200, 1100), ("Nhận/Gửi nhanh", 520, 1100)],
    "donate": lambda town: [("Mỗi ngày có thể miễn phí cúng tế 2 lần", 360, 500), ("Cúng tế", 360, 1100)],
    "ask": lambda town: [
        ("Cúng tế", 360, 300),
        (f"Số lần còn lại hôm nay {20 - town.donated}/20(2 lần đầu miễn phí)", 360, 600),
        ("Cúng tế", 360, 800),
        ("Cúng tế", 360, 1100),
    ],
    "recruit": lambda town: [("Miễn phí" if town.free else "Một lần", 200, 1050), ("Mười lần", 520, 1050)],
    "dungeon": lambda town: [("Phó Bản Vàng", 360, 400), ("Phó Bản EXP", 360, 700)],
    "sweep": lambda town: [("Càn quét nhanh", 360, 1000), ("Khiêu Chiến", 360, 1100)],
    "costs": lambda town: [
        ("Có tiêu 50 để càn quét nhanh không?", 360, 600),
        ("Hủy", 200, 800),
        ("Xác nhận", 520, 800),
    ],
    "arena": lambda town: [("Thách", 360, 1100)],
}
ACTIONS = {
    ("login", "Vào game"): go("city"),
    ("city", "Nhiệm vụ"): go("list"),
    ("friends", "Nhận/Gửi nhanh"): lambda town: town.finish("friends"),
    ("donate", "Cúng tế"): go("ask"),
    ("ask", "Cúng tế"): donate,
    ("recruit", "Miễn phí"): recruit,
    ("recruit", "Một lần"): lambda town: setattr(town, "spent", town.spent + 1),
    ("dungeon", "Phó Bản Vàng"): enter("gold"),
    ("dungeon", "Phó Bản EXP"): enter("experience"),
    ("sweep", "Càn quét nhanh"): sweep,
    ("costs", "Hủy"): go("city"),
    ("costs", "Xác nhận"): lambda town: setattr(town, "spent", town.spent + 50),
}


def play(town, chosen=daily.NAMES):
    runner = daily.Runner(town, town.read, town.clock, town.clock.sleep)
    return runner.run(chosen, town.clock() + 1200)


@pytest.fixture(autouse=True)
def home(tmp_path, monkeypatch):
    monkeypatch.setenv("LITTLE_GENERALS_HOME", str(tmp_path / "home"))


def test_every_chosen_task_is_done_and_claimed_without_spending():
    town = Town()
    outcome = play(town)
    assert (sorted(outcome.done), outcome.skipped) == (sorted(daily.NAMES), [])
    assert (outcome.points, town.spent, town.donated) == (50, 0, 2)
    assert town.tasks["arena"] == "go"


def test_only_the_tasks_that_are_switched_on_are_done():
    town = Town()
    outcome = play(town, ("friends",))
    assert (outcome.done, outcome.points) == (["friends"], 10)
    assert {name for name, state in town.tasks.items() if state == "go"} == {"donate", "recruit", "dungeon", "arena"}


def test_a_task_the_account_does_not_have_is_skipped():
    outcome = play(Town(open_tasks=("friends", "recruit")))
    assert (sorted(outcome.done), sorted(outcome.skipped)) == (["friends", "recruit"], ["donate", "dungeon"])


def test_tasks_below_the_fold_are_found():
    assert sorted(play(Town(visible=2)).done) == sorted(daily.NAMES)


def test_used_up_free_turns_are_never_paid_for():
    town = Town(donated=2, free=False)
    outcome = play(town)
    assert (town.spent, sorted(outcome.skipped)) == (0, ["donate", "recruit"])


def test_a_question_about_spending_is_refused(monkeypatch):
    monkeypatch.setitem(ACTIONS, ("sweep", "Càn quét nhanh"), go("costs"))
    town = Town(open_tasks=("dungeon",))
    outcome = play(town)
    assert (town.spent, outcome.skipped) == (0, ["friends", "donate", "recruit", "dungeon"])
    assert ("costs", "Hủy") in town.taps


def test_a_stuck_task_is_tried_twice_and_the_others_still_run():
    town = Town(no_effect=("friends",))
    outcome = play(town)
    assert outcome.skipped == ["friends"]
    assert town.taps.count(("friends", "Nhận/Gửi nhanh")) == 2
    assert len(outcome.done) == 3


def test_the_chest_is_taken_once_at_a_hundred_points():
    town = Town(points=60)
    outcome = play(town)
    assert (outcome.points, town.chests, town.spent, len(outcome.done)) == (100, 1, 0, 4)


def test_the_choice_is_saved_and_daily_tasks_do_not_start_by_themselves():
    Control().save({"errands": ["recruit", "friends", "unknown"]})
    assert Settings.load().errands == ("friends", "recruit")
    with pytest.raises(ControlError, match="Unknown mode"):
        Control().set_auto("daily", True)
