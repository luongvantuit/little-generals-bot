import pytest

from little_generals import host, speech
from little_generals.settings import Settings


@pytest.fixture(autouse=True)
def home(tmp_path, monkeypatch):
    monkeypatch.setenv("LITTLE_GENERALS_HOME", str(tmp_path / "home"))


def test_notifications_follow_the_chosen_language():
    assert speech.title() == "Little Generals Bot"
    assert speech.problem(host.HostError("adb was not found")) == "adb was not found"
    Settings(language="vi").save()
    assert speech.title() == "Bot Đội Tướng Nhí Nhố"
    assert speech.result("finished", 9, 2, 61.4, speech.language()) == "Xong: 9 trận, thua 2, 61 giây"
    assert "nhật ký" in speech.problem(host.HostError("adb was not found"))
