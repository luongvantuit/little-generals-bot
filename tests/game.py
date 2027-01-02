import numpy as np
from PIL import Image, ImageDraw

from little_generals.frame import Frame
from little_generals.layout import BACK, BLANK, SAFE, Word

GREEN, ORANGE, GREY, BROWN = (90, 200, 90), (250, 175, 50), (165, 160, 160), (165, 140, 115)
BUTTONS = {
    "login": [("Vào game", (281, 896, 446, 956), ORANGE)],
    "city": [("Xuất", (32, 1224, 90, 1253), ORANGE), ("Mạo Hiểm", (480, 1224, 550, 1250), GREY)],
    "adventure": [("Bí Cảnh", (498, 1053, 609, 1090), BROWN)],
    "realm": [("Bí Cảnh", (498, 1053, 609, 1090), ORANGE)],
    "stage": [("Thách", (313, 1187, 406, 1230), ORANGE)],
    "locked": [("Thách", (313, 1187, 406, 1230), ORANGE)],
    "done": [("Đã vượt ải", (277, 1187, 439, 1234), GREY)],
    "lineup": [("Vào trận chiến", (424, 1059, 637, 1108), GREEN)],
    "battle": [("Lượt hiện tại: 1/15", (259, 166, 463, 197), GREY)],
    "next": [("Xác nhận", (100, 1062, 250, 1120), ORANGE), ("Ải sau", (465, 1058, 574, 1116), GREEN)],
    "loss": [("Xác nhận", (271, 1063, 420, 1121), ORANGE)],
    "hero": [("Khiêu chiến", (272, 1143, 446, 1188), GREEN)],
    "perfect": [("Khiêu chiến", (272, 1143, 446, 1188), GREEN)],
    "confirm": [("Xác nhận", (273, 1163, 420, 1215), GREEN)],
    "flash": [("Khiêu chiến", (272, 1143, 446, 1188), GREEN)],
    "vault": [],
    "loading": [],
}
MENU_TOP = 1165
SKIP = (610, 1020, 688, 1094)
ENTRIES = {"Tứ Hải Phục Ma": (1500, 80, 305), "Thử Thách Tướng": (2100, 70, 274)}


class Clock:
    def __init__(self):
        self.now = 1000.0

    def __call__(self):
        return self.now

    def sleep(self, seconds):
        self.now += seconds


class Game:
    def __init__(self, clock, fights, size=(720, 1280)):
        self.clock, self.fights, self.size = clock, list(fights), size
        self.shift = max(0, round(size[1] * 720 / size[0]) - 1280)
        self.scroll = 0
        self.screen, self.after, self.ready = "login", None, 0.0
        self.taps, self.stray, self.latency = [], [], 0.1
        self.stage_at = 0.0
        self.partial = 0
        self.hero = False
        self.lost_ways = 0

    def buttons(self):
        shown = [(text, self.lower(box), colour) for text, box, colour in BUTTONS[self.screen]]
        if self.screen == "battle":
            shown = list(BUTTONS["battle"])
        for text, (at, left, right) in ENTRIES.items():
            row = at - self.scroll
            if self.screen == "realm" and 0 < row < 1000:
                shown.append((text, (left, row, right, row + 48), GREY))
        return shown

    def lower(self, box):
        return (box[0], box[1] + self.shift, box[2], box[3] + self.shift)

    def look(self, top=0):
        self.clock.sleep(self.latency)
        if self.after and self.clock() >= self.ready:
            self.screen, self.after = self.after, None
        image = Image.new("RGBX", (720, 1280 + self.shift), (60, 60, 90, 255))
        draw = ImageDraw.Draw(image)
        shown = [(box, colour, text) for text, box, colour in self.buttons()]
        if self.screen == "battle":
            shown.append((self.lower(SKIP), (120, 95, 80), "||"))
        for box, colour, text in shown:
            draw.rectangle((box[0] - 20, box[1] - 10, box[2] + 20, box[3] + 10), fill=(*colour, 255))
            for i, letter in enumerate(text):
                height = 6 + ord(letter) % 23
                x = box[0] + i * 10 + (30 if text == "||" else 0)
                draw.rectangle((x, box[1] + 5, x + 5, box[1] + 5 + height), fill=(255, 250, 240, 255))
        width = min(self.size[0], round(self.size[1] * 720 / 1280))
        screen = Image.new("RGBX", self.size, (20, 40, 45, 255))
        screen.paste(image.resize((width, self.size[1]), Image.Resampling.BILINEAR), ((self.size[0] - width) // 2, 0))
        image = screen
        if not top:
            return Frame(image)
        self.partial += 1
        first = int(self.size[1] * top)
        return Frame.from_lower_rows(np.asarray(image)[first:].tobytes(), self.size, first)

    def go(self, screen, seconds):
        self.after, self.ready = screen, self.clock() + seconds

    def tap(self, x, y):
        self.taps.append((self.screen, x, y))
        if self.screen == "stage" and not self.stage_at:
            self.stage_at = self.clock()
        if self.screen == "vault":
            if self.near(BACK, x, y):
                self.go("city", 0.3)
            return
        behind = self.screen in ("flash", "battle") or (self.screen == "confirm" and self.after)
        if self.hero and behind and y > MENU_TOP + self.shift:
            self.screen, self.after = "vault", None
            self.lost_ways += 1
            return
        if self.after:
            return
        if self.on_blank(x, y) or (self.near(SAFE, x, y) and self.screen != "battle"):
            return
        for text, (left, top, right, bottom), _ in self.buttons():
            if left <= x <= right and top - 40 <= y <= bottom:
                self.press(text)
                return
        left, top, right, bottom = self.lower(SKIP)
        if self.screen == "battle" and left <= x <= right and top <= y <= bottom:
            self.go(self.fights.pop(0), 0.4)
        elif self.screen != "loading":
            self.stray.append((self.screen, x, y))

    def on_blank(self, x, y):
        return self.near(BLANK, x, y)

    def near(self, point, x, y):
        return abs(x - point[0]) <= 2 and abs(y - point[1] - self.shift) <= 2

    def press(self, text):
        steps = {
            "Vào game": ("city", 5.0),
            "Mạo Hiểm": ("adventure", 0.5),
            "Bí Cảnh": ("realm", 0.5),
            "Tứ Hải Phục Ma": ("stage" if self.fights else "locked", 0.5),
            "Thách": ("lineup", 0.4),
            "Thử Thách Tướng": ("hero", 0.5),
            "Khiêu chiến": ("lineup", 0.4),
            "Ải sau": ("lineup" if self.fights else "locked", 0.4),
            "Vào trận chiến": ("battle", 0.5),
            "Xác nhận": ("stage" if self.screen != "confirm" else "hero" if self.fights else "perfect", 0.4),
        }
        if self.screen in ("locked", "perfect"):
            return
        self.go(*steps[text])
        if text == "Vào game":
            self.screen = "loading"
        elif text == "Thử Thách Tướng":
            self.hero = True
        elif text == "Vào trận chiến" and self.hero:
            self.screen = "flash"

    def swipe(self, height, up):
        self.scroll = max(0, min(1300, self.scroll + (400 if up else -400)))


class FakeReader:
    def __init__(self, clock, cost=0.4):
        self.clock, self.cost, self.game, self.calls = clock, cost, None, 0

    def read(self, pixels: np.ndarray, top: int = 0):
        self.calls += 1
        self.clock.sleep(self.cost)
        bottom = pixels.shape[0]
        words = [Word(text, box) for text, box, _ in self.game.buttons()]
        return [word for word in words if top <= word.box[1] and word.box[3] <= bottom]
