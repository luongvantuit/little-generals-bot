import plistlib
import subprocess
import sys
import time
from datetime import date, datetime, timedelta
from pathlib import Path
from types import SimpleNamespace
from xml.etree import ElementTree

import pytest

from little_generals import engine, host, season, worker
from little_generals.climb import Result
from little_generals.settings import Settings


@pytest.fixture(autouse=True)
def home(tmp_path, monkeypatch):
    monkeypatch.setenv("LITTLE_GENERALS_HOME", str(tmp_path / "home"))


class FakeClimber:
    def __init__(self, parts):
        self.parts, self.restarts, self.device = list(parts), 0, self

    def climb(self, until, fight=True, max_fights=0, mode="sea"):
        return Result(*self.parts.pop(0))

    def restart_game(self):
        self.restarts += 1


def test_openings_follow_the_season_cycle():
    now = datetime(2027, 1, 5, 7, 59)
    assert season.upcoming(now, (2, 3, 4), 4) == [
        (datetime(2027, 1, 5, 8), 2),
        (datetime(2027, 1, 12, 8), 3),
        (datetime(2027, 1, 19, 8), 4),
        (datetime(2027, 2, 5, 8), 2),
    ]
    assert season.upcoming(now, (), 1) == []
    assert season.chapter_opening(date(2027, 1, 6)) is None


@pytest.mark.parametrize(
    ("parts", "minutes_open", "expected", "restarts"),
    [
        ([("locked", 40, 2)], 1, ("locked", 40), 0),
        ([("locked", 0, 0), ("locked", 40, 0)], 1, ("locked", 40), 1),
        ([("time is up", 0, 0)], -1, ("time is up", 0), 0),
        ([("locked", 0, 0)], 20, ("locked", 0), 0),
        ([("lost", 10, 0), ("finished", 30, 0)], 1, ("finished", 40), 1),
        ([("time is up", 7, 0)], 0, ("time is up", 7), 0),
    ],
)
def test_the_bot_logs_in_again_only_when_it_has_to(parts, minutes_open, expected, restarts):
    climber = FakeClimber(parts)
    now = datetime.now()
    result = worker.fight(climber, now - timedelta(minutes=minutes_open), now + timedelta(hours=1))
    assert ((result.ended, result.fights), climber.restarts) == (expected, restarts)


class RushClimber(FakeClimber):
    def __init__(self, opening):
        super().__init__([])
        self.opening, self.early, self.calls = opening, 0, []

    def climb(self, until, fight=True, max_fights=0, mode="sea"):
        self.calls.append((fight, mode))
        time.sleep(0.05)
        if not fight:
            return Result("ready")
        if datetime.now() < self.opening:
            self.early += 1
            return Result("finished" if self.early == 1 else "locked", self.early % 2)
        return Result("finished", 5)

    def ensure_game(self):
        pass


def test_the_hero_button_is_pressed_before_the_opening(monkeypatch):
    opening, seen = datetime.now() + timedelta(seconds=0.4), []
    monkeypatch.setattr(worker, "RUSH_BEFORE", timedelta(seconds=0.3))
    monkeypatch.setattr(worker, "RUSH_AFTER", timedelta(0))
    monkeypatch.setattr(worker, "report", lambda climber, result, began: seen.append(result.fights))
    climber = RushClimber(opening)
    worker.rush_hero(climber, opening, 20)
    assert climber.calls[0] == (False, "hero")
    assert climber.early >= 2
    assert (seen, climber.restarts) == ([5], 0)


@pytest.mark.parametrize("hour", [7, 9])
def test_a_mode_that_is_off_does_not_touch_the_emulator(monkeypatch, hour):
    monkeypatch.setattr(worker, "HERO_FROM", (datetime.now() + timedelta(minutes=8 - hour)).time())
    monkeypatch.setattr(worker.season, "chapter_opening", lambda day: 1)
    monkeypatch.setattr(worker, "Device", lambda: pytest.fail("the emulator was used"))
    worker.scheduled()


def test_settings_survive_a_restart_and_unknown_keys():
    Settings(chapters=(4,), serial="127.0.0.1:7555").save()
    assert Settings.load() == Settings(chapters=(4,), serial="127.0.0.1:7555")
    (worker.data_dir() / "settings.json").write_text('{"serial": "x", "removed": 1}')
    assert Settings.load().serial == "x"


def test_a_second_bot_is_refused_and_the_first_one_is_known():
    assert worker.running_pid() == 0
    seen = []
    assert worker.work(lambda: seen.append((worker.running_pid(), worker.work(lambda: seen.append("second"))))) == 0
    assert seen == [(worker.os.getpid(), 1)]
    assert worker.running_pid() == 0


CONFIG = 'bst.instance.Rvc64.adb_port="5555"\nbst.instance.Rvc64.status.adb_port="5565"\n'


def test_the_only_instance_is_used_with_its_current_port(monkeypatch):
    monkeypatch.setattr(host, "_settings", lambda: CONFIG)
    assert (host.instance(), host.bluestacks_serial()) == ("Rvc64", "127.0.0.1:5565")


def test_the_player_chooses_between_several_instances(monkeypatch):
    monkeypatch.setattr(host, "_settings", lambda: CONFIG + 'bst.instance.Pie64.adb_port="5575"\n')
    with pytest.raises(host.HostError, match="Pie64, Rvc64"):
        host.instance()
    Settings(instance="Rvc64").save()
    assert host.instance() == "Rvc64"


def test_the_windows_task_keeps_paths_with_spaces_and_ampersands_whole():
    text = host.windows_task(
        worker.starts(date(2027, 1, 5)), [r"C:\My & Bot\bot.exe", "scheduled"], Path(r"C:\My & Bot")
    )
    task = ElementTree.fromstring(text.encode("utf-16"))
    space = "{http://schemas.microsoft.com/windows/2004/02/mit/task}"
    starts = [start.text for start in task.iter(f"{space}StartBoundary")]
    assert starts == ["2027-01-05T07:50:00", "2027-01-05T09:55:00"]
    assert task.find(f".//{space}Command").text == r"C:\My & Bot\bot.exe"
    assert task.find(f".//{space}Arguments").text == "scheduled"


def test_the_launch_agent_keeps_the_mac_awake():
    path, content = host.launch_agent(worker.starts(date(2027, 1, 5)), ["bot", "scheduled"], Path("/tmp"))
    assert path.name == "local.little-generals-bot.plist"
    assert plistlib.loads(plistlib.dumps(content))["StartCalendarInterval"] == [
        {"Hour": 7, "Minute": 50},
        {"Hour": 9, "Minute": 55},
    ]
    assert content["ProgramArguments"][-2:] == ["bot", "scheduled"]


class FakePoint:
    name = "special"

    def __init__(self, load):
        self.load = load


def test_an_installed_engine_takes_over_and_a_broken_one_does_not(monkeypatch):
    points = [FakePoint(lambda: lambda climber: ("special", climber))]
    monkeypatch.setattr(engine, "entry_points", lambda group: points)
    assert engine.installed() == "special"
    assert engine.choose("built in") == ("special", "built in")
    points[:] = [FakePoint(lambda: 1 / 0)]
    assert engine.choose("built in") == "built in"
    points.clear()
    assert (engine.installed(), engine.choose("built in")) == ("", "built in")


HOLDER = """
import sys, time
from little_generals import worker
def task():
    worker.keep_progress(pid=worker.os.getpid(), left=["river", "mail"], resume=False)
    print("ready", flush=True)
    time.sleep(60)
worker.work(task)
"""


def hold_the_lock(source=HOLDER):
    holder = subprocess.Popen([sys.executable, "-c", source], stdout=subprocess.PIPE, text=True)
    while holder.stdout.readline().strip() != "ready":
        assert holder.poll() is None
    return holder


def test_a_race_pauses_the_daily_chores_and_resumes_what_was_left(monkeypatch):
    holder, seen = hold_the_lock(), []
    monkeypatch.setattr(worker, "due_mode", lambda: "hero")
    monkeypatch.setattr(worker, "Device", lambda: SimpleNamespace(release=lambda: None, close_emulator=lambda: None))
    monkeypatch.setattr(worker, "open_climber", lambda device, mode: "climber")
    monkeypatch.setattr(worker, "scheduled_hero", lambda climber: seen.append("race"))
    monkeypatch.setattr(worker, "run_daily", lambda climber, chosen: seen.append(chosen))
    began = time.monotonic()
    assert worker.work(worker.scheduled, worker.clear_way) == 0
    assert seen == ["race", ("mail", "river")]
    assert (holder.wait(5) is not None, time.monotonic() - began < 5) == (True, True)


@pytest.mark.parametrize("due", ["", "hero"])
def test_only_a_race_that_is_due_stops_only_the_daily_chores(monkeypatch, due):
    source = HOLDER.replace('"river", "mail"], resume=False', '"mail"], resume=False')
    holder = hold_the_lock(source if not due else source.replace("pid=worker.os.getpid()", "pid=1"))
    monkeypatch.setattr(worker, "due_mode", lambda: due)
    try:
        assert worker.work(lambda: pytest.fail("it ran"), worker.clear_way) == 1
        assert holder.poll() is None
    finally:
        holder.kill()
        holder.wait()


def test_chores_the_player_stopped_are_not_resumed(monkeypatch):
    worker.keep_progress(pid=1, left=["mail"], resume=False)
    monkeypatch.setattr(worker, "run_daily", lambda *chosen: pytest.fail("it ran"))
    worker.resume_daily("climber")
    worker.keep_progress(day="2020-01-01", resume=True)
    worker.resume_daily("climber")
