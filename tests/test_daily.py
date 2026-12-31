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


BLURRED = str.maketrans("", "", "ậữạảẩ")
CORNERS = {
    ("city", "menu"): (655, 1213),
    ("city", "march"): (56, 1201),
    ("march", "hangup"): (360, 899),
    ("ranks", "rank"): (360, 340),
}
HEARTS = ((284, 246), (479, 312), (90, 293))


class Town:
    def __init__(
        self,
        open_tasks=tuple(LIST),
        points=0,
        donated=0,
        free=True,
        turns=None,
        slow=0,
        no_effect=(),
        visible=10,
        energy=3,
    ):
        self.clock = Clock()
        self.free_coins = free
        self.tasks = dict.fromkeys(open_tasks, "go")
        self.points, self.donated, self.free = points, donated, free
        self.turns, self.slow, self.quick, self.coins, self.wanted = turns, slow, 0, 0, 0
        self.energy, self.claimed, self.liked, self.view = energy, [], set(), 0
        self.swept, self.bought, self.mine, self.dungeon_price = set(), set(), "", 20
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
        return [Word(text.translate(BLURRED), (x - 60, y - 15, x + 60, y + 15)) for text, x, y in self.shown()]

    def swipe(self, height, up):
        self.scroll += self.page == "list"
        self.view += (1 if up else -1) if self.page == "city" else 0

    def finish(self, name):
        if name not in self.no_effect:
            self.tasks[name] = "get"

    def tap(self, x, y):
        text = next((t for t, wx, wy in reversed(self.shown()) if abs(wx - x) <= 60 and abs(wy - y) <= 15), "")
        self.taps.append((self.page, text))
        near = [to for (page, to), (cx, cy) in CORNERS.items() if page == self.page and abs(x - cx) + abs(y - cy) < 30]
        if near:
            self.page = near[0]
        elif self.page == "rank" and (x, y) in HEARTS:
            self.liked.add((x, y))
        elif abs(x - 61) + abs(y - 1215) < 20 and self.page != "login":
            self.page = "city"
        elif self.page == "list" and text.strip() in ("Nhận", "Đến"):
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
            if not text and self.page in ("reward", "ask", "costs", "pick"):
                self.page = {"reward": "list", "ask": "donate"}.get(self.page, "city")


def go(page):
    return lambda town: setattr(town, "page", page)


def claim(name, page=None):
    def claimed(town):
        town.claimed.append(name)
        town.page = page or town.page

    return claimed


def send(town):
    town.energy -= 1
    town.claimed.append("sent")
    town.page = "voyage"


def city(town):
    signs = [("BXH", 200, 600), ("Quán", 500, 600), ("Trọ", 500, 630), ("Thí", 600, 400), ("Luyện", 600, 430)]
    return [("Xuất", 56, 1240), ("Chiêu", 300, 700), ("mộ", 300, 732), *(signs if town.view < 0 else [])]


def enter(mine):
    def opened(town):
        town.mine, town.page = mine, "sweep"

    return opened


def donate(town):
    if town.slow:
        town.slow -= 1
        return
    if town.donated < 2:
        town.donated = 2
    else:
        town.spent += (20, 40, 60)[town.donated - 2]
        town.donated += 1
    town.finish("donate")
    town.page = "donate"


def fight_quickly(town):
    town.spent += (0, 50, 100, 200, 300)[town.quick]
    town.quick += 1
    town.claimed.append("quick")


def call_coins(town):
    if town.free_coins:
        town.free_coins = False
        town.claimed.append("inn")
    else:
        town.wanted, town.page, town.behind = 50 * (town.coins + 1), "costs", "coins"


def pay(town):
    town.spent += town.wanted
    town.page = town.behind
    if town.behind == "coins":
        town.coins += 1
    else:
        town.bought.add(town.mine)


def quick_words(town):
    label = ("Tác chiến nhanh", "50", "100", "200", "300", "300")[town.quick]
    return [("Tác chiến nhanh", 360, 230), (f"Số lần còn lại hôm nay: {5 - town.quick}", 345, 903), (label, 345, 960)]


def recruit(town):
    town.finish("recruit")
    town.free = False


def sweep(town):
    if town.mine in town.swept:
        town.wanted, town.page, town.behind = town.dungeon_price, "costs", "sweep"
    town.swept.add(town.mine)
    if len(town.swept) == 2:
        town.finish("dungeon")


PAGES = {
    "login": lambda town: [("Vào game", 360, 924)],
    "city": city,
    "menu": lambda town: [("Phúc lợi", 309, 670), ("Nhiệm vụ", 533, 670), ("Thư", 253, 880), ("Bạn", 588, 880)],
    "mail": lambda town: [("Xóa thư đã đọc", 200, 1000), ("Nhận nhanh", 500, 1000)],
    "welfare": lambda town: [("Điểm Danh", 120, 150), ("Hằng Ngày", 120, 180), ("Gói quà", 300, 150)],
    "sign": lambda town: [
        ("Điểm Danh", 120, 150),
        ("Nhận thêm 1 lần" if "sign" in town.claimed else "Điểm danh", 360, 1000),
    ],
    "march": lambda town: [("Viễn Chinh", 656, 346), ("Cấp 126 mở khóa", 360, 1064)],
    "hangup": lambda town: [
        ("68.000 VNĐ kích hoạt", 460, 460),
        ("Tác chiến nhanh", 160, 1060),
        ("Nhận thu hoạch", 470, 1060),
    ],
    "voyage": lambda town: [
        ("Nhận nhanh", 360, 1000),
        ("Tiêu hao:", 400, 500),
        ("Phái", 600, 500),
        ("Tăng tốc", 600, 650),
    ],
    "pick": lambda town: [("Chỉ định Tướng", 360, 500), ("Phái nhanh", 200, 900), ("Phái", 520, 900)],
    "quick": quick_words,
    "tower": lambda town: [("Thưởng ngày", 660, 330), ("Khiêu Chiến", 360, 1070)],
    "tower_gift": lambda town: [("Thưởng ngày", 360, 250), ("Nhận", 360, 1000)],
    "ranks": lambda town: [("BXH lối chơi", 500, 1200), ("BXH thực lực", 640, 1200)],
    "rank": lambda town: [(f"Lượt thích hôm nay: {len(town.liked)}/3", 93, 145)],
    "inn": lambda town: [("Mục tiêu kinh doanh", 100, 1100), ("Chiêu Tài", 660, 1000)],
    "coins": lambda town: [
        ("Chiêu Tài", 360, 300),
        ("Miễn phí" if town.free_coins else f"Số lần còn: {4 - town.coins}/4", 360, 920),
        ("Chiêu Tài", 360, 960),
    ],
    "reward": lambda town: [("Nhấn vào chỗ trống để đóng", 360, 900)],
    "friends": lambda town: [("Quản lý bạn bè", 200, 1100), ("Nhận/Gửi nhanh", 520, 1100)],
    "donate": lambda town: [("Mỗi ngày có thể miễn phí cúng tế 2 lần", 360, 500), ("Cúng tế", 360, 1100)],
    "ask": lambda town: [
        ("Cúng tế", 360, 300),
        (f"Số lần cúng tế hôm nay còn {5 - town.donated}/5 (2 lần đầu miễn phí)", 360, 600),
        ("1", 360, 650),
        (str((0, 0, 20, 40, 60, 60)[town.donated]), 360, 700),
        ("Cúng tế", 360, 800),
        ("Cúng tế", 360, 1100),
    ],
    "recruit": lambda town: [("Miễn phí" if town.free else "Một lần", 200, 1050), ("Mười lần", 520, 1050)],
    "dungeon": lambda town: [("Phó Bản Vàng", 360, 400), ("Phó Bản EXP", 360, 700)],
    "sweep": lambda town: [("Càn quét nhanh", 360, 1000), ("Khiêu Chiến", 360, 1100)],
    "costs": lambda town: [
        (f"Có tiêu {town.wanted} để mua không?", 360, 600),
        ("Hủy", 200, 800),
        ("Xác nhận", 520, 800),
    ],
    "arena": lambda town: [("Thách", 360, 1100)],
}
ACTIONS = {
    ("login", "Vào game"): go("city"),
    ("menu", "Nhiệm vụ"): go("list"),
    ("menu", "Thư"): go("mail"),
    ("menu", "Phúc lợi"): go("welfare"),
    ("welfare", "Điểm Danh"): go("sign"),
    ("sign", "Điểm danh"): claim("sign"),
    ("sign", "Nhận thêm 1 lần"): claim("paid"),
    ("mail", "Nhận nhanh"): claim("mail"),
    ("mail", "Xóa thư đã đọc"): claim("deleted"),
    ("hangup", "Nhận thu hoạch"): claim("idle"),
    ("hangup", "68.000 VNĐ kích hoạt"): claim("paid"),
    ("hangup", "Tác chiến nhanh"): go("quick"),
    ("march", "Viễn Chinh"): go("voyage"),
    ("voyage", "Nhận nhanh"): claim("voyage"),
    ("voyage", "Tăng tốc"): claim("paid"),
    ("voyage", "Phái"): lambda town: setattr(town, "page", "pick" if town.energy else "voyage"),
    ("pick", "Phái"): send,
    ("city", "BXH"): go("ranks"),
    ("city", "Quán"): go("inn"),
    ("city", "Trọ"): go("inn"),
    ("city", "Thí"): go("tower"),
    ("city", "Luyện"): go("tower"),
    ("tower", "Thưởng ngày"): go("tower_gift"),
    ("tower_gift", "Nhận"): claim("tower"),
    ("inn", "Chiêu Tài"): go("coins"),
    ("coins", "Chiêu Tài"): call_coins,
    ("friends", "Nhận/Gửi nhanh"): lambda town: town.finish("friends"),
    ("donate", "Cúng tế"): go("ask"),
    ("ask", "Cúng tế"): donate,
    ("recruit", "Miễn phí"): recruit,
    ("recruit", "Một lần"): lambda town: setattr(town, "spent", town.spent + 1),
    ("dungeon", "Phó Bản Vàng"): enter("gold"),
    ("dungeon", "Phó Bản EXP"): enter("experience"),
    ("sweep", "Càn quét nhanh"): sweep,
    ("costs", "Hủy"): go("city"),
    ("costs", "Xác nhận"): pay,
    ("quick", "Tác chiến nhanh"): fight_quickly,
    **{("quick", str(price)): fight_quickly for price in (50, 100, 200, 300)},
}


LISTED = ("friends", "donate", "recruit", "dungeon", "collect")
WALKED = ("mail", "sign", "idle", "voyage", "quick", "tower", "likes", "inn")


def play(town, chosen=LISTED):
    runner = daily.Runner(town, town.read, town.clock, town.clock.sleep, town.turns)
    return runner.run(chosen, town.clock() + 1200)


@pytest.fixture(autouse=True)
def home(tmp_path, monkeypatch):
    monkeypatch.setenv("LITTLE_GENERALS_HOME", str(tmp_path / "home"))


def test_every_chosen_task_is_done_and_claimed_without_spending():
    town = Town()
    outcome = play(town)
    assert (sorted(outcome.done), outcome.skipped) == (sorted(LISTED), [])
    assert (outcome.points, town.spent, town.donated) == (50, 0, 2)
    assert town.tasks["arena"] == "go"


def test_only_the_tasks_that_are_switched_on_are_done():
    town = Town()
    outcome = play(town, ("friends", "collect"))
    assert (outcome.done, outcome.points) == (["collect", "friends"], 10)
    assert {name for name, state in town.tasks.items() if state == "go"} == {"donate", "recruit", "dungeon", "arena"}


def test_a_task_the_account_does_not_have_is_skipped():
    outcome = play(Town(open_tasks=("friends", "recruit")))
    assert (sorted(outcome.done), sorted(outcome.skipped)) == (["collect", "friends", "recruit"], ["donate", "dungeon"])


def test_tasks_below_the_fold_are_found():
    assert sorted(play(Town(visible=2)).done) == sorted(LISTED)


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
    assert len(outcome.done) == 4


def test_the_chest_is_taken_once_at_a_hundred_points():
    town = Town(points=60)
    outcome = play(town)
    assert (outcome.points, town.chests, town.spent, len(outcome.done)) == (100, 1, 0, 5)


@pytest.mark.parametrize("name", WALKED)
def test_each_everyday_chore_is_done_alone(name):
    town = Town()
    assert play(town, (name,)).done == [name]
    assert "paid" not in town.claimed and "deleted" not in town.claimed
    assert len(town.liked) == 3 if name == "likes" else name in town.claimed


def test_everything_together_never_presses_what_costs():
    town = Town()
    outcome = play(town, daily.NAMES)
    assert (outcome.skipped, town.spent) == ([], 0)
    assert set(town.claimed) == {"mail", "sign", "idle", "voyage", "sent", "quick", "tower", "inn"}


def test_three_voyages_are_sent_while_there_is_energy():
    full, tired = Town(), Town(energy=1)
    play(full, ("voyage",))
    assert play(tired, ("voyage",)).done == ["voyage"]
    assert (full.claimed.count("sent"), tired.claimed.count("sent")) == (3, 1)


def test_the_inn_is_skipped_without_a_free_turn():
    town = Town(free=False)
    assert play(town, ("inn",)).skipped == ["inn"]
    assert "paid" not in town.claimed


def test_task_rewards_are_left_alone_when_switched_off():
    town = Town()
    outcome = play(town, ("friends",))
    assert (outcome.done, town.points, town.tasks["friends"]) == (["friends"], 0, "get")


def test_the_donation_waits_for_the_line_that_says_it_is_free(monkeypatch):
    monkeypatch.setitem(PAGES, "ask", lambda town: [("Cúng tế", 360, 800)])
    town = Town(open_tasks=("donate",), donated=2)
    assert play(town, ("donate",)).skipped == ["donate"]
    assert town.spent == 0


@pytest.mark.parametrize(("count", "spent"), [(2, 0), (3, 20), (4, 60), (5, 120)])
def test_the_guild_donation_stops_at_the_chosen_turn(count, spent):
    town = Town(open_tasks=("donate",), turns={"donate": count})
    outcome = play(town)
    assert (town.donated, town.spent, outcome.spent) == (count, spent, spent)


def test_turns_already_used_today_count():
    town = Town(open_tasks=("donate",), donated=3, turns={"donate": 4})
    play(town)
    assert (town.donated, town.spent) == (4, 40)


def test_a_slow_answer_does_not_buy_twice():
    town = Town(open_tasks=("donate",), slow=1, turns={"donate": 3})
    play(town, ("donate",))
    assert town.spent <= 20


def test_a_price_that_differs_from_the_list_is_not_paid(monkeypatch):
    shown = PAGES["ask"]
    monkeypatch.setitem(
        PAGES, "ask", lambda town: [("999" if t in ("20", "40") else t, x, y) for t, x, y in shown(town)]
    )
    town = Town(open_tasks=("donate",), turns={"donate": 5})
    play(town)
    assert (town.donated, town.spent) == (2, 0)


@pytest.mark.parametrize(("count", "spent"), [(1, 0), (2, 50), (4, 350)])
def test_quick_battles_stop_at_the_chosen_turn(count, spent):
    town = Town(turns={"quick": count})
    outcome = play(town, ("quick",))
    assert (town.quick, town.spent, outcome.spent) == (count, spent, spent)


@pytest.mark.parametrize(("count", "spent"), [(1, 0), (2, 50), (3, 150)])
def test_the_inn_confirms_only_the_chosen_turns(count, spent):
    town = Town(turns={"inn": count})
    outcome = play(town, ("inn",))
    assert (town.spent, outcome.spent, outcome.done) == (spent, spent, ["inn"])


@pytest.mark.parametrize(("count", "price", "bought"), [(2, 20, 0), (3, 20, 2), (3, 50, 0), (4, 50, 2)])
def test_dungeon_sweeps_are_bought_up_to_the_chosen_price(count, price, bought):
    town = Town(open_tasks=("dungeon",), turns={"dungeon": count})
    town.dungeon_price = price
    play(town, ("dungeon",))
    assert (len(town.bought), town.spent) == (bought, bought * price)


def test_the_question_about_a_higher_floor_is_answered(monkeypatch):
    question = [("Hiện có ải cao hơn có thể khiêu chiến", 360, 600), ("Hủy", 200, 800), ("Xác nhận", 520, 800)]
    monkeypatch.setitem(PAGES, "higher", lambda town: question)
    monkeypatch.setitem(ACTIONS, ("sweep", "Càn quét nhanh"), go("higher"))
    monkeypatch.setitem(ACTIONS, ("higher", "Xác nhận"), lambda town: (sweep(town), go("sweep")(town)))
    town = Town(open_tasks=("dungeon",))
    assert play(town, ("dungeon",)).done == ["dungeon"]


def test_the_chosen_turns_are_kept_within_what_the_game_offers():
    Control().save({"turns": {"donate": 99, "quick": 0, "inn": "x"}})
    assert Settings.load().turns == {"voyage": 3, "quick": 1, "inn": 1, "donate": 5, "dungeon": 2}


def test_every_chore_has_a_switch_and_a_default():
    assert set(Settings().errands) == set(daily.NAMES) == set(daily.TITLES)


def test_the_choice_is_saved_and_daily_tasks_do_not_start_by_themselves():
    Control().save({"errands": ["recruit", "friends", "unknown"]})
    assert Settings.load().errands == ("friends", "recruit")
    with pytest.raises(ControlError, match="Unknown mode"):
        Control().set_auto("daily", True)
