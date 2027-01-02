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
    ("city", "assistant"): (671, 790),
    ("city", "menu"): (655, 1213),
    ("city", "march"): (56, 1201),
    ("march", "hangup"): (360, 899),
    ("march", "voyage"): (656, 300),
    ("city", "guild"): (412, 1204),
    ("city", "mines"): (517, 1215),
    ("ranks", "rank"): (360, 340),
    **{(page, "trials"): (356, 1090) for page in ("mines", "trials", "realm")},
    **{(page, "realm"): (553, 1090) for page in ("mines", "trials", "realm")},
    ("trials", "battlefield"): (590, 683),
    ("battlefield", "battlefield_gift"): (662, 950),
    ("climb", "training"): (651, 930),
    ("raid", "raid_chest"): (660, 185),
    ("arena_cross", "arena_claimed"): (640, 1060),
    ("city", "shop"): (660, 160),
}
BACK_TO = {
    **dict.fromkeys(("tower", "tower_gift", "nightmare", "climb"), "towers"),
    **dict.fromkeys(("river", "raid", "stable"), "realm"),
    "battlefield": "trials",
}
TOWERS = {
    "Tháp Hồn Tống": (244, 152),
    "Tháp Hồn Tần": (518, 56),
    "Tháp Hồn Đường": (519, 362),
    "Tháp Hồn Hán": (153, 502),
}
MINES = ("Phó Bản Vàng", "Phó Bản EXP", "Phó Bản Rèn", "Phó Bản Đá Quý")
BEHIND = {
    "assistant": "city",
    "training": "climb",
    "nightmare_gift": "nightmare",
    "raid_chest": "raid",
    "battlefield_gift": "battlefield",
    "arena_report": "arena_cross",
    "reward": "list",
    "ask": "donate",
    "pick": "voyage",
    "sweep": "mines",
    "voyage": "march",
}
ICONS = {
    ("city", "BXH"),
    ("city", "Quán"),
    ("city", "Trọ"),
    ("city", "Thí"),
    ("city", "Luyện"),
    ("city", "Lôi"),
    ("city", "Đài"),
    ("towers", "Tháp Thí Luyện"),
    ("ring", "Đấu Trường Cao Cấp"),
    ("realm", "Qua Ải Trảm Tướng"),
    ("realm", "Khúc Thủy Lưu Thương"),
    ("realm", "Chuồng Ngựa Tiên Cung"),
    ("nightmare", "Thưởng ngày"),
    ("shop", "Thẻ Tháng"),
    ("tower", "Thưởng ngày"),
    ("guild", "Cúng tế"),
    ("inn", "Chiêu Tài"),
    ("sweep", "Càn quét"),
}
HEARTS = ((284, 246), (479, 312), (90, 293))


class Town:
    def __init__(self, open_tasks=tuple(LIST), points=0, donated=0, free=True, no_effect=(), visible=10, **more):
        turns, slow, energy = more.get("turns"), more.get("slow", 0), more.get("energy", 3)
        self.clock = Clock()
        self.free_coins = free
        self.tasks = dict.fromkeys(open_tasks, "go")
        self.points, self.donated, self.free = points, donated, free
        self.turns, self.slow, self.quick, self.coins, self.wanted = turns, slow, 0, 0, 0
        self.energy, self.claimed, self.liked, self.view = energy, [], set(), 0
        self.trips = list(more.get("trips", (("Thơ", 16), ("Trà", 8), ("Gạo", 8), ("Củi", 6))))
        self.fresh, self.heroes, self.trip = more.get("fresh", []), more.get("heroes", 9), None
        self.choices = {key: more[key] for key in ("voyage_from", "buy_dungeons", "use_up_energy") if key in more}
        self.deep, self.low, self.deep_help = 1, False, 0
        self.swept, self.bought, self.mine, self.dungeon_price = set(), set(), "", 20
        self.no_effect, self.visible, self.scroll = no_effect, visible, 0
        self.trainings, self.boxes, self.open_tower = 3, 2, more.get("open_tower", "Tháp Hồn Hán")
        self.card = more.get("card", True)
        self.assistant, self.helped, self.fails = more.get("assistant", False), 0, more.get("fails", ())
        self.refreshes, self.tickets = more.get("refreshes", 9), more.get("tickets", 0)
        self.agreed, self.has_quick, self.quick_on, self.panels = False, more.get("quick", False), False, 0
        self.page, self.behind, self.spent, self.chests, self.taps = "login", "city", 0, 0, []

    def shown(self):
        if self.page != "list":
            return PAGES[self.page](self)
        words = [("Hằng Ngày", 120, 1200), ("Thành tựu", 360, 1200), (f"{self.points}/100", 360, 150)]
        order = {"get": 0, "go": 1}
        listed = sorted((state for state in self.tasks.items() if state[1] != "got"), key=lambda s: order[s[1]])
        for i, (name, state) in enumerate(listed[self.scroll : self.scroll + self.visible]):
            y = 300 + i * 187
            button = "Nhận  " if state == "get" else "Đến"
            words += [(LIST[name][0], 250, y), ("0/2", 657, y + 3), (button, 568, y + 82)]
        return words

    def look(self, top=0):
        self.clock.sleep(0.5)
        return Frame(Image.new("RGBX", (720, 1280)))

    def read(self, frame):
        return [Word(text.translate(BLURRED), (x - 60, y - 15, x + 60, y + 15)) for text, x, y in self.shown()]

    def swipe(self, height, up):
        self.scroll += self.page == "list"
        self.deep = int(self.page == "mines" and up)
        self.deep_help = max(0, self.deep_help + (1 if up else -1)) if self.page == "assistant" else 0
        self.low = up if self.page in ("voyage", "realm") else self.low
        self.view += (1 if up else -1) if self.page == "city" else 0

    def mines(self):
        return [(name, 330 + 310 * i) for i, name in enumerate(MINES[self.deep : self.deep + 3])]

    def mine_at(self, x, y):
        return next((name for name, my in self.mines() if abs(x - 565) + abs(y - my) < 60), "")

    def gift(self, name):
        return "Đã nhận" if name in self.claimed else "Nhận"

    def finish(self, name):
        if name not in self.no_effect:
            self.tasks[name] = "get"

    def tap(self, x, y):
        text = next((t for t, wx, wy in reversed(self.shown()) if abs(wx - x) <= 60 and abs(wy - y) <= 15), "")
        above = [t for t, wx, wy in self.shown() if (self.page, t) in ICONS and abs(wx - x) <= 80 and 10 < wy - y < 70]
        text = above[0] if above else "" if (self.page, text) in ICONS else text
        self.taps.append((self.page, text))
        near = [to for (page, to), (cx, cy) in CORNERS.items() if page == self.page and abs(x - cx) + abs(y - cy) < 30]
        tower = [name for name, (wx, wy) in TOWERS.items() if abs(wx - x) < 80 and 60 < y - wy < 160]
        if near:
            self.page = near[0]
            if near[0] == "arena_claimed":
                self.claimed.append("arena")
                self.page = "arena_cross"
        elif self.page == "towers" and tower:
            self.page = "climb" if tower[0] == self.open_tower else "towers"
        elif self.page == "towers" and abs(x - 171) < 80 and 1000 < y < 1150:
            self.page = "nightmare"
        elif self.page == "mines" and (
            opened := [name for name, my in self.mines() if abs(x - 565) + abs(y - my) < 60]
        ):
            self.mine, self.page = opened[0], "sweep"
        elif self.page == "rank" and (x, y) in HEARTS:
            self.liked.add((x, y))
        elif abs(x - 61) + abs(y - 1215) < 20 and self.page not in ("login", "recruited"):
            self.page = BACK_TO.get(self.page, "city")
        elif self.page == "list" and text.strip() in ("Nhận", "Đến"):
            name = next(n for n, (t, _) in LIST.items() for s, _, wy in self.shown() if s == t and wy == y - 82)
            self.scroll = 0
            if text == "Đến":
                self.page = "mines" if name == "dungeon" else name
            else:
                self.tasks[name] = "got"
                self.points += LIST[name][1]
                self.page = "reward"
        elif self.page == "list" and text.endswith("/100"):
            self.chests += 1
            self.points = 0
        else:
            ACTIONS.get((self.page, text), lambda town: None)(self)
            if not text and self.page in (
                "reward",
                "ask",
                "costs",
                "pick",
                "sweep",
                "mail",
                "hangup",
                "voyage",
                *BEHIND,
            ):
                self.page = BEHIND.get(self.page, "city")


def assistant_words(town):
    names = list(daily.ASSISTED.items())[town.deep_help * 4 :][:4]
    words = [("Hằng Ngày", 223, 253), ("Lối Chơi", 361, 252), ("Cửa Hàng", 503, 253), CLOSE]
    for i, (title, name) in enumerate(names):
        words.append((title, 260, 312 + 150 * i))
        if town.helped > 1 and name not in town.fails:
            words.append(("Đã hoàn thành", 560, 360 + 150 * i))
    if town.assistant:
        return [*words, ("Hoàn Thành Nhanh", 360, 1020)]
    return [*words, ("Dùng Thử Miễn Phí", 500, 960), ("Kích hoạt Thẻ Tháng để mở Trợ Lý Game", 290, 1016)]


def help_log(town):
    town.helped += 1
    return [("Nhật Ký", 360, 200), ("Xác định" if town.helped > 20 else "Dừng lại", 360, 1000)]


def go(page):
    return lambda town: setattr(town, "page", page)


def claim(name, page=None):
    def claimed(town):
        town.claimed.append(name)
        town.page = page or town.page

    return claimed


def pick(index):
    def picked(town):
        if town.energy:
            town.trip, town.page = town.trips[index], "pick"
            town.panels += 1
            if town.quick_on:
                town.panels -= 1
                send(town)

    return picked


def send(town):
    if not town.heroes:
        return
    town.energy -= 1
    town.heroes -= 1
    town.trips.remove(town.trip)
    town.claimed.append(town.trip)
    town.page = "voyage"


def renew(town):
    if town.refreshes:
        town.refreshes -= 1
    elif town.tickets:
        town.tickets -= 1
    elif not town.agreed:
        town.page = "coins_for_refresh"
        return
    else:
        town.spent += 30
    town.trips = list(town.fresh.pop(0))


def agree(town):
    town.agreed, town.page = True, "voyage"
    renew(town)


def voyage_words(town):
    words = [("Nhận nhanh", 200, 1150), CLOSE]
    words += [(f"{town.energy * 2000}/22000", 410, 355), (str(town.tickets), 510, 38)]
    if town.fresh and town.refreshes:
        words.append(("Làm mới miễn phí", 520, 1150))
    elif town.fresh:
        words += [("1" if town.tickets else "30", 420, 1150), ("Làm mới", 520, 1150)]
    if town.has_quick:
        words.append(("Phái nhanh", 380, 1000))
    first = max(0, len(town.trips) - 4) if town.low else 0
    for i, (name, hours) in enumerate(town.trips[first : first + 4], first):
        y = 300 + 200 * (i - first)
        words += [(name, 200, y - 40), (f"Thời gian nhiệm vụ: {hours} giờ", 330, y - 20), (f"Phái{' ' * i}", 600, y)]
    return [*words, ("Tăng tốc", 600, 1050)]


def city(town):
    signs = [
        ("BXH", 200, 600),
        ("Quán", 500, 600),
        ("Trọ", 635, 604),
        ("Thí", 600, 400),
        ("Luyện", 600, 430),
        ("Lôi", 340, 500),
        ("Đài", 480, 503),
    ]
    icons = [("Phúc lợi", 400, 100), ("Nhiệm vụ", 120, 1100)]
    return [*icons, ("Xuất", 56, 1240), ("Chiêu", 300, 700), ("mộ", 300, 732), *(signs if town.view < 0 else [])]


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
    town.page = "recruited"


def sweep(town):
    if town.mine in town.swept:
        if town.mine not in town.bought:
            town.wanted, town.page, town.behind = town.dungeon_price, "costs", "sweep"
        return
    town.swept.add(town.mine)
    if len(town.swept) == 2:
        town.finish("dungeon")


def train(town):
    town.trainings -= 1
    town.claimed.append("training")
    town.spent += town.trainings < 0


def open_box(town):
    town.boxes -= 1
    town.claimed.append("river")
    town.spent += 50 * (town.boxes < 0)


def realm_words(town):
    shown = ("Khúc Thủy Lưu Thương", "Chuồng Ngựa Tiên Cung") if town.low else ("Qua Ải Trảm Tướng",)
    return [TABS, *((name, 360, 400 + 300 * i) for i, name in enumerate(shown))]


TABS = ("PB Ngày", 157, 1092)
CLOSE = ("Nhấn vào chỗ trống để đóng", 360, 1170)
PAGES = {
    "assistant": assistant_words,
    "assistant_log": help_log,
    "login": lambda town: [("Vào game", 360, 924)],
    "city": city,
    "menu": lambda town: [("Phúc lợi", 309, 670), ("Nhiệm vụ", 533, 670), ("Thư", 253, 880), ("Bạn", 588, 880)],
    "mail": lambda town: [("Xóa thư đã đọc", 200, 1000), ("Nhận nhanh", 500, 1000), CLOSE],
    "welfare": lambda town: [("Điểm Danh", 120, 150), ("Hằng Ngày", 120, 180), ("Gói quà", 300, 150)],
    "sign": lambda town: [
        ("Điểm Danh", 120, 150),
        ("Nhận thêm 1 lần" if "sign" in town.claimed else "Điểm danh", 360, 1000),
    ],
    "march": lambda town: [("Viễn Chinh", 656, 346), ("Cấp 126 mở khóa", 360, 1064)],
    "hangup": lambda town: [
        ("68.000 VNĐ kích hoạt", 460, 460),
        ("Thu hoạch 2 tiếng", 160, 1060),
        ("Nhận thu hoạch", 470, 1060),
        CLOSE,
    ],
    "voyage": voyage_words,
    "guild": lambda town: [("Đại Điện", 300, 400), ("Cúng tế", 500, 700), ("Xuất", 400, 1250)],
    "coins_for_refresh": lambda town: [
        ("Xác nhận dùng Bảo Ngọc để làm mới?", 360, 600),
        ("Hủy", 200, 800),
        ("Xác nhận", 520, 800),
    ],
    "pick": lambda town: [("Chỉ định Tướng", 360, 500), ("Phái nhanh", 200, 900), ("Phái", 520, 900)],
    "quick": quick_words,
    "towers": lambda town: [
        *((name, *at) for name, at in TOWERS.items()),
        ("Tháp Ác Mộng", 171, 943),
        ("Tháp Thí Luyện", 482, 736),
    ],
    "climb": lambda town: [("Lịch luyện", 651, 939), ("Thách", 365, 1042)],
    "training": lambda town: [
        ("Lịch luyện", 651, 939),
        ("Thưởng rèn luyện", 360, 760),
        ("Miễn phí (1/1)", 530, 932),
        ("Rèn luyện", 352, 1141),
        (f"Số lần rèn luyện còn: {town.trainings}", 360, 1195),
        CLOSE,
    ],
    "nightmare": lambda town: [("Thưởng ngày", 660, 333), ("Khiêu Chiến", 360, 1070)],
    "nightmare_gift": lambda town: [("Thưởng ngày", 360, 250), (town.gift("nightmare"), 360, 1000), CLOSE],
    "trials": lambda town: [TABS, ("Chiến Trường", 138, 538), ("Viễn Cổ", 141, 576)],
    "battlefield": lambda town: [("Thưởng ngày", 662, 1005), ("Chương 90", 540, 1090)],
    "battlefield_gift": lambda town: [
        *([] if "battlefield" in town.claimed else [("Nhận", 580, 1013)]),
        ("Đã theo số sao đạt được hôm qua, có thể nhận thưởng", 360, 1105),
        CLOSE,
    ],
    "realm": realm_words,
    "river": lambda town: [
        ("Mở rương báu", 360, 1038),
        (f"Số lần miễn phí: {town.boxes}" if town.boxes > 0 else "50", 360, 1091),
    ],
    "raid": lambda town: [("Chiến Báo", 655, 354), ("Thần Binh", 658, 469)],
    "raid_chest": lambda town: [("Chiến Báo", 655, 354), ("Nhận thu hoạch", 363, 967), CLOSE],
    "stable": lambda town: [("Nhận nhanh", 358, 1076), ("Chọn ngựa", 503, 1247)],
    "ring": lambda town: [("Võ Đài", 278, 354), ("Đấu Trường Cao Cấp", 533, 557)],
    "arena_report": lambda town: [("Xem Chiến Báo", 362, 984), ("Khiêu chiến", 361, 1080), CLOSE],
    "arena_cross": lambda town: [("SV tham gia", 65, 238), ("Khiêu chiến", 361, 1080)],
    "shop": lambda town: [("75000", 570, 635), ("Thẻ Tháng", 361, 1245), ("Thẻ", 505, 1243)],
    "cards": lambda town: [
        (town.gift("card") if town.card else "Đi nạp", 532, 925),
        ("Đi nạp", 184, 976),
        ("Nhận mỗi ngày", 470, 758),
        ("Đã nhận:", 163, 1031),
    ],
    "tower": lambda town: [("Thưởng ngày", 660, 333), ("Thưởng tầng này", 356, 814), ("Khiêu Chiến", 360, 1070)],
    "tower_gift": lambda town: [("Thưởng ngày", 360, 250), ("Nhận", 360, 1000)],
    "ranks": lambda town: [("BXH lối chơi", 500, 1200), ("BXH thực lực", 640, 1200)],
    "rank": lambda town: [(f"Lượt thích hôm nay: {len(town.liked)}/3", 93, 145)],
    "report": lambda town: [("Thu lấy", 360, 828), ("Chiêu Tài", 660, 1000), CLOSE],
    "inn": lambda town: [("Mục tiêu kinh doanh", 100, 1100), ("Chiêu Tài", 660, 1000)],
    "coins": lambda town: [
        ("Chiêu Tài", 360, 300),
        ("Miễn phí" if town.free_coins else f"Số lần còn: {4 - town.coins}/4", 360, 920),
        ("Chiêu Tài", 360, 960),
    ],
    "reward": lambda town: [
        ("Hằng Ngày", 120, 1200),
        ("Thành tựu", 360, 1200),
        ("Chúc Mừng Nhận Được", 343, 468),
        ("Nhấn vào chỗ trống để đóng", 360, 900),
    ],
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
    "recruited": lambda town: [("Xác nhận", 200, 1050), ("Chiêu mộ", 520, 1050)],
    "mines": lambda town: [
        ("PB Ngày", 157, 1092),
        *((f"{i * 10} Tầng", 66, y - 88) for i, (_, y) in enumerate(town.mines(), 7)),
    ],
    "sweep": lambda town: [
        (MINES[0], 160, 197),
        (f"{town.mine} 80 Tầng", 300, 538),
        ("Càn quét", 128, 665),
        ("nhanh", 128, 683),
        ("20 (3/3 lần)" if town.mine in town.swept else "Càn quét (4/4 lần)", 360, 720),
        ("Càn quét tầng hiện tại", 360, 771),
        CLOSE,
    ],
    "costs": lambda town: [
        (f"Có tiêu {town.wanted} để mua không?", 360, 600),
        ("Hủy", 200, 800),
        ("Xác nhận", 520, 800),
    ],
    "arena": lambda town: [("Thách", 360, 1100)],
}
ACTIONS = {
    ("assistant", "Hoàn Thành Nhanh"): go("assistant_log"),
    ("assistant", "Dùng Thử Miễn Phí"): claim("paid"),
    ("assistant_log", "Dừng lại"): claim("stopped"),
    ("assistant_log", "Xác định"): go("assistant"),
    ("login", "Vào game"): go("city"),
    ("menu", "Nhiệm vụ"): go("list"),
    ("menu", "Thư"): go("mail"),
    ("menu", "Bạn"): go("friends"),
    ("menu", "Phúc lợi"): go("welfare"),
    ("welfare", "Điểm Danh"): go("sign"),
    ("sign", "Điểm danh"): claim("sign"),
    ("sign", "Nhận thêm 1 lần"): claim("paid"),
    ("mail", "Nhận nhanh"): claim("mail"),
    ("mail", "Xóa thư đã đọc"): claim("deleted"),
    ("hangup", "Nhận thu hoạch"): claim("idle"),
    ("hangup", "68.000 VNĐ kích hoạt"): claim("paid"),
    ("hangup", "Thu hoạch 2 tiếng"): go("quick"),
    ("voyage", "Nhận nhanh"): claim("voyage"),
    ("voyage", "Tăng tốc"): claim("paid"),
    **{("voyage", f"Phái{' ' * i}"): pick(i) for i in range(6)},
    ("voyage", "Làm mới miễn phí"): renew,
    ("voyage", "Làm mới"): renew,
    ("voyage", "Phái nhanh"): lambda town: setattr(town, "quick_on", not town.quick_on),
    ("coins_for_refresh", "Xác nhận"): agree,
    ("coins_for_refresh", "Hủy"): go("voyage"),
    ("guild", "Cúng tế"): go("donate"),
    ("pick", "Phái"): send,
    ("city", "BXH"): go("ranks"),
    ("city", "Quán"): go("report"),
    ("city", "Trọ"): go("report"),
    ("report", "Thu lấy"): claim("income", "inn"),
    ("city", "Thí"): go("towers"),
    ("city", "Luyện"): go("towers"),
    ("towers", "Tháp Thí Luyện"): go("tower"),
    ("city", "Lôi"): go("ring"),
    ("city", "Đài"): go("ring"),
    ("ring", "Đấu Trường Cao Cấp"): go("arena_report"),
    ("nightmare", "Thưởng ngày"): go("nightmare_gift"),
    ("nightmare_gift", "Nhận"): claim("nightmare"),
    ("battlefield_gift", "Nhận"): claim("battlefield"),
    ("training", "Rèn luyện"): train,
    ("realm", "Qua Ải Trảm Tướng"): go("raid"),
    ("realm", "PB Ngày"): go("mines"),
    ("trials", "PB Ngày"): go("mines"),
    ("realm", "Khúc Thủy Lưu Thương"): go("river"),
    ("realm", "Chuồng Ngựa Tiên Cung"): go("stable"),
    ("river", "Mở rương báu"): open_box,
    ("raid_chest", "Nhận thu hoạch"): claim("generals"),
    ("stable", "Nhận nhanh"): claim("horse"),
    ("shop", "Thẻ Tháng"): go("cards"),
    ("shop", "75000"): claim("paid"),
    ("cards", "Nhận"): claim("card"),
    ("cards", "Đi nạp"): claim("paid"),
    ("tower", "Thưởng ngày"): go("tower_gift"),
    ("tower_gift", "Nhận"): claim("tower"),
    ("inn", "Chiêu Tài"): go("coins"),
    ("coins", "Chiêu Tài"): call_coins,
    ("friends", "Nhận/Gửi nhanh"): lambda town: town.finish("friends"),
    ("donate", "Cúng tế"): go("ask"),
    ("ask", "Cúng tế"): donate,
    ("recruit", "Miễn phí"): recruit,
    ("recruited", "Xác nhận"): go("recruit"),
    ("recruited", "Chiêu mộ"): lambda town: setattr(town, "spent", town.spent + 1),
    ("recruit", "Một lần"): lambda town: setattr(town, "spent", town.spent + 1),
    ("sweep", "Càn quét"): sweep,
    ("costs", "Hủy"): lambda town: setattr(town, "page", town.behind),
    ("costs", "Xác nhận"): pay,
    ("quick", "Tác chiến nhanh"): fight_quickly,
    **{("quick", str(price)): fight_quickly for price in (50, 100, 200, 300)},
}


SENT = (("Thơ", 16), ("Trà", 8), ("Gạo", 8))
LISTED = ("friends", "donate", "recruit", "dungeon", "collect")
NEW = ("nightmare", "training", "battlefield", "river", "generals", "horse", "arena", "card")
WALKED = ("mail", "sign", "idle", "voyage", "quick", "tower", "likes", "inn", *NEW)


def play(town, chosen=LISTED):
    runner = daily.Runner(town, town.read, town.clock, town.clock.sleep, turns=town.turns, **town.choices)
    return runner.run(chosen, town.clock() + 1800)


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
    assert (outcome.done, outcome.points) == (["friends", "collect"], 10)
    assert {name for name, state in town.tasks.items() if state == "go"} == {"donate", "recruit", "dungeon", "arena"}


def test_a_task_the_account_does_not_have_is_skipped():
    outcome = play(Town(open_tasks=("friends",)))
    assert (sorted(outcome.done), outcome.skipped) == (["collect", "donate", "dungeon", "friends"], ["recruit"])


def test_tasks_below_the_fold_are_found():
    assert sorted(play(Town(visible=2)).done) == sorted(LISTED)


@pytest.mark.parametrize(
    ("text", "part", "expected"),
    [
        ("S ln còn: 4/4", "Số lần còn", True),
        ("Chúc Ming Nhan Dugc", "Chúc mừng nhận được", True),
        ("Phó Bàn Rèn", "Phó Bản Vàng", False),
        ("Cúng tế", "Cúng Tế Bang", False),
    ],
)
def test_words_with_dropped_letters_are_still_known(text, part, expected):
    assert daily.holds(text, part) is expected


@pytest.mark.parametrize(
    ("title", "expected"),
    [
        ("Pho Ban Vàng 80Tàng", "Phó Bản Vàng"),
        ("Pho Bân EXp 80Tàng ", "Phó Bản EXP"),
        ("Pho Bån Rèn 90Tàng", "Phó Bản Rèn"),
        ("Pho Bån Đå Ou 60Tâng", "Phó Bản Đá Quý"),
    ],
)
def test_the_open_dungeon_is_told_from_the_ones_behind_it(title, expected):
    words = [Word("Pho Ban EXPZ", (90, 120, 210, 150)), Word(title, (222, 520, 500, 557))]
    assert daily.dungeon_named(words, Word("Càn quét nhanh", (96, 652, 163, 696))) == expected


def test_used_up_free_turns_are_never_paid_for():
    town = Town(donated=2, free=False)
    outcome = play(town)
    assert (town.spent, town.donated, outcome.skipped) == (0, 2, ["recruit"])


def test_dungeons_without_free_sweeps_are_left_alone():
    town = Town()
    town.swept = set(MINES)
    assert play(town, ("dungeon",)).done == ["dungeon"]
    assert not [tap for tap in town.taps if tap == ("sweep", "Càn quét")]
    assert town.spent == 0


def test_a_question_about_spending_is_refused(monkeypatch):
    monkeypatch.setattr(daily, "sweeps_left", lambda words: True)
    town = Town()
    town.swept = set(MINES)
    outcome = play(town, ("dungeon",))
    assert (town.spent, outcome.spent) == (0, 0)
    assert town.taps.count(("costs", "Hủy")) == 4


def test_a_stuck_task_is_tried_twice_and_the_others_still_run():
    town = Town(no_effect=("recruit",))
    outcome = play(town)
    assert outcome.skipped == ["recruit"]
    assert town.taps.count(("recruit", "Miễn phí")) == 1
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
    assert set(town.claimed) == {"mail", "sign", "idle", "voyage", "quick", "tower", "inn", "income", *SENT, *NEW}


@pytest.mark.parametrize(("lowest", "sent"), [(6, 1), (5, 1), (4, 3), (3, 4), (2, 4)])
def test_voyages_are_sent_from_the_chosen_colour_up(lowest, sent):
    town = Town(voyage_from=lowest, energy=9)
    play(town, ("voyage",))
    assert [trip for trip in town.claimed if trip != "voyage"] == [*SENT, ("Củi", 6)][:sent]


def test_the_best_voyages_get_the_last_energy():
    town = Town(voyage_from=2, energy=1, trips=(("Củi", 6), ("Thơ", 16)))
    play(town, ("voyage",))
    assert town.claimed == ["voyage", ("Thơ", 16)]


def test_a_good_voyage_below_the_fold_is_sent_before_a_refresh():
    trips = (("Củi", 6), ("Trà", 6), ("Gạo", 4), ("Muối", 4), ("Thơ", 16))
    town = Town(voyage_from=4, trips=trips, fresh=[[("Củi", 4)]])
    play(town, ("voyage",))
    assert ("Thơ", 16) in town.claimed


def test_a_free_refresh_looks_for_better_voyages():
    town = Town(voyage_from=5, trips=(("Củi", 4),), fresh=[[("Trà", 8)], [("Thơ", 12), ("Củi", 4)]])
    play(town, ("voyage",))
    assert town.claimed == ["voyage", ("Thơ", 12)]


@pytest.mark.parametrize("name", ["nightmare", "battlefield"])
def test_a_gift_that_is_already_taken_counts_as_done(name):
    town = Town()
    town.claimed = [name]
    assert play(town, (name,)).done == [name]
    assert town.claimed == [name]


@pytest.mark.parametrize("tower", list(TOWERS))
def test_training_uses_the_tower_that_is_open_today(tower):
    town = Town(open_tower=tower)
    assert play(town, ("training", "river")).skipped == []
    assert (town.trainings, town.boxes, town.spent) == (0, 0, 0)


def test_the_games_assistant_does_its_chores_and_the_bot_does_the_rest():
    town = Town(assistant=True, fails=("river", "arena"))
    outcome = play(town, daily.NAMES)
    assert (outcome.skipped, town.spent) == ([], 0)
    assert not {"stopped", "paid", "nightmare", "battlefield", "generals", "horse", "tower"} & {*town.claimed}
    assert (town.boxes, "arena" in town.claimed, "card" in town.claimed) == (0, True, True)


def test_a_locked_assistant_is_left_alone():
    town = Town()
    assert play(town, ("card", "nightmare", "horse")).skipped == []
    assert "assistant" in [page for page, _ in town.taps]
    assert "paid" not in town.claimed


def test_without_a_monthly_card_nothing_is_bought():
    town = Town(card=False)
    assert play(town, ("card", "mail")).skipped == ["card"]
    assert town.claimed == ["mail"]


def test_chores_on_the_same_page_are_done_without_going_back_to_the_city():
    town = Town()
    names = ("tower", "nightmare", "training", "battlefield", "river", "generals", "horse", "dungeon")
    assert play(town, names).skipped == []
    visits = [tap for index, tap in enumerate(town.taps) if tap[0] == "city" and town.taps[index - 1][0] != "city"]
    assert len(visits) == 2


def test_river_chests_that_are_used_up_count_as_done():
    town = Town()
    town.boxes = 0
    assert play(town, ("river",)).done == ["river"]
    assert (town.boxes, town.spent) == (0, 0)


def test_progress_is_reported_after_each_chore():
    seen = []
    town = Town()
    runner = daily.Runner(
        town, town.read, town.clock, town.clock.sleep, report=lambda done: seen.append(list(done)), **town.choices
    )
    runner.run(("mail", "sign"), town.clock() + 1800)
    assert seen == [["mail"], ["mail", "sign"]]


@pytest.mark.parametrize(
    ("use_up", "tickets", "sent", "spent", "left"),
    [(False, 9, 0, 0, 9), (True, 9, 2, 0, 5), (True, 1, 2, 90, 0), (True, 0, 2, 120, 0)],
)
def test_energy_is_used_up_with_tickets_first_and_then_bao_ngoc(use_up, tickets, sent, spent, left):
    poor, good = [("Củi", 4)], [("Trà", 8)]
    town = Town(
        use_up_energy=use_up, energy=2, trips=poor, fresh=[poor, good, poor, good, good], refreshes=0, tickets=tickets
    )
    outcome = play(town, ("voyage",))
    assert (town.claimed.count(("Trà", 8)), town.spent, outcome.spent, town.tickets) == (sent, spent, spent, left)


def test_the_quick_sending_switch_is_turned_on_once():
    town = Town(voyage_from=4, energy=9, quick=True)
    play(town, ("voyage",))
    assert [trip for trip in town.claimed if trip != "voyage"] == list(SENT)
    assert (town.quick_on, town.panels) == (True, 1)


def test_voyages_stop_when_no_general_is_left():
    town = Town(heroes=1, energy=9)
    assert play(town, ("voyage", "mail")).skipped == []
    assert town.claimed.count("voyage") == 1 and len(town.trips) == 3


def test_the_inn_buys_nothing_when_the_chosen_turns_are_used():
    town = Town(free=False)
    play(town, ("inn",))
    assert (town.spent, town.coins) == (0, 0)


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


@pytest.mark.parametrize(("buy", "price", "bought"), [(False, 50, 0), (True, 50, 4), (True, 100, 4), (True, 77, 0)])
def test_all_dungeons_are_swept_and_more_is_bought_only_when_ticked(buy, price, bought):
    town = Town(buy_dungeons=buy)
    town.dungeon_price = price
    outcome = play(town, ("dungeon",))
    assert (town.swept, outcome.done) == (set(MINES), ["dungeon"])
    assert (len(town.bought), town.spent, outcome.spent) == (bought, bought * price, bought * price)


def test_the_guild_donation_goes_on_after_the_daily_task_is_done():
    town = Town(open_tasks=(), donated=2, turns={"donate": 3})
    assert play(town, ("donate",)).done == ["donate"]
    assert (town.donated, town.spent) == (3, 20)


def test_the_question_about_a_higher_floor_is_answered(monkeypatch):
    question = [("Hiện có ải cao hơn có thể khiêu chiến", 360, 600), ("Hủy", 200, 800), ("Xác nhận", 520, 800)]
    monkeypatch.setitem(PAGES, "higher", lambda town: question)
    monkeypatch.setitem(ACTIONS, ("sweep", "Càn quét"), go("higher"))
    monkeypatch.setitem(ACTIONS, ("higher", "Xác nhận"), lambda town: (sweep(town), go("sweep")(town)))
    town = Town(open_tasks=("dungeon",))
    assert play(town, ("dungeon",)).done == ["dungeon"]


def test_the_chosen_turns_are_kept_within_what_the_game_offers():
    Control().save(
        {
            "turns": {"donate": 99, "quick": 0, "inn": "x"},
            "voyage_from": 9,
            "buy_dungeons": "yes",
            "use_up_energy": "yes",
        }
    )
    assert (Settings.load().voyage_from, Settings.load().buy_dungeons, Settings.load().use_up_energy) == (
        4,
        False,
        False,
    )
    assert Settings.load().turns == {"quick": 1, "inn": 1, "donate": 5}


def test_every_chore_has_a_switch_and_a_default():
    assert Settings().errands == tuple(name for name in daily.NAMES if name not in daily.OFF_AT_FIRST)
    assert set(daily.NAMES) == set(daily.TITLES)


def test_the_choice_is_saved_and_daily_tasks_do_not_start_by_themselves():
    Control().save({"errands": ["recruit", "friends", "unknown"]})
    assert Settings.load().errands == ("friends", "recruit")
    with pytest.raises(ControlError, match="Unknown mode"):
        Control().set_auto("daily", True)
