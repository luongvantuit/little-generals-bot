import numpy as np
import pytest
from PIL import Image

from little_generals import device as devices
from little_generals.device import Device, DeviceError
from little_generals.frame import Frame
from little_generals.profile import Profile, starter_items
from little_generals.sight import Sight


@pytest.mark.parametrize(
    ("size", "left", "scale", "height"),
    [
        ((1440, 2560), 0, 2.0, 1280),
        ((1080, 2400), 0, 1.5, 1600),
        ((1200, 1600), 150, 1.25, 1280),
        ((1600, 900), 547, 0.7028, 1280),
    ],
)
def test_the_game_is_found_between_its_side_borders(size, left, scale, height):
    frame = Frame(Image.new("RGBX", size))
    assert (frame.screen, frame.left) == (size, left)
    assert frame.scale == pytest.approx(scale, abs=0.001)
    assert abs(frame.height - height) <= 2


@pytest.fixture
def device(monkeypatch):
    monkeypatch.setattr(devices.host, "adb_path", lambda: "adb")
    monkeypatch.setattr(devices.emulators, "choose_serial", lambda: "x")
    monkeypatch.setattr(devices.time, "sleep", lambda seconds: None)
    made = Device()
    made.sent, made.front = [], devices.GAME
    monkeypatch.setattr(made, "shell", lambda *a: made.sent.append(a) or made.front)
    return made


def screencap(width, height):
    return np.array([width, height, 1, 0], np.uint32).tobytes() + bytes(width * height * 4)


def test_taps_land_inside_the_game_when_the_screen_has_borders(device, monkeypatch):
    monkeypatch.setattr(device, "_adb", lambda *a, **k: screencap(1200, 1600))
    device.look()
    device.tap(360, 1209)
    assert device.sent[-1] == ("input", "tap", "600", "1511")


def test_a_sideways_screen_is_used_only_when_the_game_shows_on_it(device, monkeypatch):
    monkeypatch.setattr(device, "_adb", lambda *a, **k: screencap(1600, 900))
    device.front = "launcher"
    with pytest.raises(DeviceError):
        device.look()
    device.front = devices.GAME
    assert device.look().left == 547


@pytest.mark.parametrize(("height", "moved"), [(1280, 0), (1600, -10), (1600, 24)])
def test_a_built_in_button_is_used_at_first_sight_and_then_kept(tmp_path, height, moved):
    path = tmp_path / "profile.npz"
    item = starter_items(height)["next"]
    left, top, right, bottom = (value // 2 for value in item.box)
    pixels = np.zeros((height // 2, 360, 4), np.uint8)
    top, bottom = top + moved // 2, bottom + moved // 2
    pixels[top:bottom, left:right, :3] = item.patch.round()
    frame = Frame(Image.fromarray(pixels, "RGBX").resize((720, height), Image.Resampling.NEAREST))
    profile = Profile(path, height)
    assert "next" in profile.missing()
    assert Sight(profile, reader=object()).screen(frame) == "next"
    stored = Profile(path, height)
    assert stored.trusted("next")
    assert stored.learned["next"].box[1] == item.box[1] // 2 * 2 + moved
    assert not stored.trusted("loss")
