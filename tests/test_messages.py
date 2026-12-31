import ast
import re
from pathlib import Path

import pytest

from little_generals import host, messages, speech
from little_generals.daily import TITLES
from little_generals.messages import PLACE, Message, catalogue, message_of, read_entry
from little_generals.profile import BUTTONS, needed
from little_generals.settings import Settings
from little_generals.worker import ENDINGS

SOURCES = Path(messages.__file__).parent.glob("*.py")
ANY_PLACE = re.compile(r"\{(\w+)[,}]")
SPEAKERS = ("Message", "Problem", "HostError", "DeviceError", "ControlError")
WAITING = Message("log.profile_missing", {"name": "x", "buttons": [Message("button.next"), Message("button.stage")]})


@pytest.fixture(autouse=True)
def home(tmp_path, monkeypatch):
    monkeypatch.setenv("LITTLE_GENERALS_HOME", str(tmp_path / "home"))


def spoken():
    for source in SOURCES:
        for call in ast.walk(ast.parse(source.read_text(encoding="utf-8"))):
            if not isinstance(call, ast.Call) or not call.args or not isinstance(call.args[0], ast.Constant):
                continue
            name = getattr(call.func, "id", getattr(call.func, "attr", ""))
            if name == "Message":
                values = {key.value for key in call.args[1].keys} if call.args[1:] else set()
                yield call.args[0].value, values
            elif name in SPEAKERS:
                yield call.args[0].value, {keyword.arg for keyword in call.keywords}


def test_both_languages_say_the_same_things():
    english, vietnamese = catalogue("en"), catalogue("vi")
    assert english.keys() == vietnamese.keys()
    for code, text in english.items():
        assert set(ANY_PLACE.findall(text)) == set(ANY_PLACE.findall(vietnamese[code])), code


def test_everything_the_bot_says_is_in_the_catalogue():
    said = dict(spoken())
    assert len(said) > 40
    for code, values in said.items():
        assert set(PLACE.findall(catalogue("en")[code])) <= values, code
    assert {*BUTTONS.values(), *ENDINGS.values(), *TITLES.values()} <= catalogue("en").keys()
    assert {*needed("sea"), *needed("hero")} <= BUTTONS.keys()


def test_a_log_line_is_read_back_in_any_language():
    entry = read_entry(f"2027-01-05 08:00:01,250 {WAITING}")
    assert (entry.day, entry.time) == ("2027-01-05", "08:00:01")
    assert entry.message.say("en") == "Profile x: still to learn Next stage, Challenge"
    assert entry.message.say("vi") == "Hồ sơ x: còn phải học Ải sau, Thách"


@pytest.mark.parametrize("line", ["Traceback (most recent call last):", "2027-01-05 08:00:01,250 os.name {broken", ""])
def test_other_lines_stay_as_they_are(line):
    assert read_entry(line).message.code == "log.other"
    assert line.endswith(read_entry(line).message.values["text"])


def test_notifications_and_errors_follow_the_chosen_language():
    refused = host.HostError("problem.launchd_refused", reason=message_of(host.HostError("problem.adb_missing")))
    failure = Message("log.failed", {"reason": message_of(refused)})
    assert speech.title() == "Little Generals Bot"
    assert speech.say(failure).startswith("Stopped by a problem: macOS refused the daily start: Adb was not found")
    Settings(language="vi").save()
    assert speech.title() == "Bot Đội Tướng Nhí Nhố"
    assert speech.say(failure).startswith("Bot đã dừng vì lỗi: macOS không nhận lịch tự chạy: Không thấy adb")
