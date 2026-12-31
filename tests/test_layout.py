import struct

import numpy as np
import pytest
from PIL import Image

from little_generals.frame import Frame
from little_generals.layout import BY_NAME, Word, find, likeness


@pytest.mark.parametrize(
    ("read", "wanted"),
    [
        ("Vào trn chin", "lineup"),
        ("X nhân", "loss"),
        ("Đã vut ài", "done"),
        ("lugt hiên tai: 1/15", "battle"),
        ("Tit Hai Phue Ma", "entry"),
        ("Ài sau", "next"),
        ("Xwat", "city"),
    ],
)
def test_text_read_without_its_accents_is_still_known(read, wanted):
    assert likeness(read, BY_NAME[wanted].text) >= BY_NAME[wanted].likeness


def painted(box, colour):
    pixels = np.zeros((1280, 720, 4), np.uint8)
    pixels[box[1] : box[3], box[0] : box[2], :3] = colour
    return Frame(Image.fromarray(pixels, "RGBX"))


def test_the_same_word_on_a_dark_button_or_in_another_place_is_not_the_button():
    box = (313, 1187, 406, 1230)
    stage, words = BY_NAME["stage"], [Word("Thách", box)]
    assert find(stage, words, painted(box, (250, 175, 50)))
    assert find(stage, words, painted(box, (87, 61, 17))) is None
    away = (313, 600, 406, 640)
    assert find(stage, [Word("Thách", away)], painted(away, (250, 175, 50))) is None


def test_a_cut_screenshot_is_refused():
    with pytest.raises(ValueError, match="incomplete"):
        Frame.from_screencap(struct.pack("<IIII", 720, 1280, 1, 0) + b"\0" * 100)
    with pytest.raises(ValueError, match="empty"):
        Frame.from_screencap(b"")
