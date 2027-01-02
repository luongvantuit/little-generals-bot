import unicodedata
from dataclasses import dataclass
from difflib import SequenceMatcher

import numpy as np

from little_generals.frame import HEIGHT, Frame

Box = tuple[int, int, int, int]
REACH_X = 70
REACH_Y = 60
LEAST_SHARE = 0.25


@dataclass(frozen=True)
class Word:
    text: str
    box: Box


@dataclass(frozen=True)
class Element:
    name: str
    text: str
    home: tuple[int, int]
    colour: str = ""
    anywhere: bool = False
    icon: Box | None = None
    likeness: float = 0.7
    signs: tuple[str, ...] = ()
    mode: str = ""


ELEMENTS = (
    Element("battle", "luot hien tai", (360, 180), icon=(626, 1034, 672, 1080), likeness=0.6),
    Element("next", "ai sau", (531, 1090), "green", likeness=0.6, mode="sea"),
    Element("lineup", "vao tran chien", (531, 1084), "green", likeness=0.6),
    Element("loss", "xac nhan", (354, 1092), "orange", likeness=0.6, mode="sea"),
    Element("stage", "thach", (360, 1209), "orange", mode="sea"),
    Element("done", "da vuot ai", (360, 1210), "grey", likeness=0.6, mode="sea"),
    Element("hero", "khieu chien", (359, 1165), "green", mode="hero"),
    Element("confirm", "xac nhan", (347, 1189), "green", likeness=0.6, mode="hero"),
    Element("login", "vao game", (360, 924), "orange"),
    Element("realm", "bi canh", (554, 1075), "orange", likeness=0.6),
    Element("adventure", "bi canh", (554, 1075), "brown", likeness=0.6),
    Element("city", "xuat", (56, 1240), "bright", icon=(22, 1198, 80, 1252), signs=("chieu mo", "dieu phoi", "xuat")),
    Element("entry", "tu hai phuc ma", (180, 640), anywhere=True, likeness=0.75, mode="sea"),
    Element("hero_entry", "thu thach tuong", (172, 640), anywhere=True, likeness=0.75, mode="hero"),
)
BY_NAME = {element.name: element for element in ELEMENTS}
SCREENS = tuple(element for element in ELEMENTS if not element.anywhere)
ADVENTURE_ICON = (517, 1215)
BLANK = (360, 1270)
BACK = (61, 1215)
SAFE = (649, 1030)
ABOVE_MENU = (350, 1157)
ENTRY_ROWS = (110, 1010)


def without_accents(text: str) -> str:
    split = unicodedata.normalize("NFD", text.replace("đ", "d").replace("Đ", "D"))
    return "".join(c for c in split.lower() if c.isascii())


def plain(text: str) -> str:
    return "".join(c for c in without_accents(text) if c.isalnum())


def likeness(read: str, wanted: str) -> float:
    return SequenceMatcher(None, plain(read), plain(wanted), autojunk=False).ratio()


def colour_share(pixels: np.ndarray, colour: str) -> float:
    r, g, b = (pixels[..., i].astype(np.int16) for i in range(3))
    if colour == "green":
        hits = (g > 140) & (g - r > 45) & (g - b > 30)
    elif colour == "orange":
        hits = (r > 225) & (g > 130) & (g < 225) & (b < 140)
    elif colour == "brown":
        hits = (r > 130) & (r < 215) & (r - b > 15) & (r - b < 80)
    elif colour == "grey":
        hits = (r > 130) & (r < 215) & (abs(r - b) < 25)
    elif colour == "bright":
        hits = r > 200
    else:
        return 1.0
    return float(hits.mean())


def near_home(element: Element, box: Box, height: int) -> bool:
    x, y = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
    if element.anywhere:
        return ENTRY_ROWS[0] < y < ENTRY_ROWS[1] + height - HEIGHT
    home_x, home_y = element.home
    rows = (home_y, home_y * height / HEIGHT, home_y + height - HEIGHT, home_y + (height - HEIGHT) / 2)
    return abs(x - home_x) < REACH_X and min(abs(y - row) for row in rows) < REACH_Y


def from_bottom(point: tuple[int, int], height: int) -> tuple[int, int]:
    return point[0], point[1] + height - HEIGHT


def icon_box(element: Element, frame: Frame) -> Box:
    left, top, right, bottom = element.icon
    shift = frame.height - HEIGHT
    return left, top + shift, right, bottom + shift


def crop(frame: Frame, box: Box) -> np.ndarray:
    left, top, right, bottom = box
    return frame.large[max(0, top) : bottom, max(0, left) : right]


def signs_seen(element: Element, words: list[Word], frame: Frame) -> bool:
    if colour_share(crop(frame, icon_box(element, frame)), element.colour) < LEAST_SHARE:
        return False
    return any(likeness(word.text, sign) >= element.likeness for word in words for sign in element.signs)


def find(element: Element, words: list[Word], frame: Frame) -> Word | None:
    best, best_score = None, element.likeness
    for word in words:
        score = likeness(word.text, element.text)
        if score < best_score or not near_home(element, word.box, frame.height):
            continue
        if colour_share(crop(frame, word.box), element.colour) < LEAST_SHARE:
            continue
        best, best_score = word, score
    return best
