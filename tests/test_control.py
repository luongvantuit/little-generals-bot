import subprocess

import pytest

from little_generals import emulators, host, worker
from little_generals.control import Control, ControlError
from little_generals.settings import NAME, Settings, data_dir, home_dir, move_data


@pytest.fixture(autouse=True)
def home(tmp_path, monkeypatch):
    monkeypatch.setenv("LITTLE_GENERALS_HOME", str(tmp_path / "home"))
    monkeypatch.setattr(host, "is_scheduled", lambda: False)


def fill():
    Settings(chapters=(4,)).save()
    (data_dir() / "shots").mkdir()
    (data_dir() / "shots" / "a.png").write_bytes(b"photo")


def test_data_moves_to_another_drive_and_back(tmp_path):
    fill()
    drive = tmp_path / "drive"
    drive.mkdir()
    (drive / "mine.txt").write_text("keep")
    assert move_data(drive) == data_dir() == drive / NAME
    assert Settings.load().chapters == (4,)
    assert (data_dir() / "shots" / "a.png").read_bytes() == b"photo"
    assert not (home_dir() / "shots").exists()
    assert move_data(None) == data_dir() == home_dir()
    assert Settings.load().chapters == (4,)
    assert (drive / "mine.txt").read_text() == "keep"


def test_an_unplugged_drive_falls_back_to_the_default_folder_and_is_reported(tmp_path):
    drive = tmp_path / "drive"
    drive.mkdir()
    move_data(drive)
    drive.rename(tmp_path / "unplugged")
    assert data_dir() == home_dir()
    assert Control().status().data_folder_lost == str(drive / NAME)


def test_a_folder_that_cannot_be_used_moves_nothing(tmp_path):
    fill()
    with pytest.raises(ControlError, match="does not exist"):
        Control().move(str(tmp_path / "missing"))
    with pytest.raises(ControlError, match="outside"):
        Control().move(str(home_dir()))
    assert Settings.load().chapters == (4,)


def test_saving_keeps_the_other_settings():
    Settings(serial="127.0.0.1:7555").save()
    Control().save({"chapters": [4, 2, 9]})
    assert Settings.load() == Settings(chapters=(2, 4), serial="127.0.0.1:7555")


def test_every_chapter_has_its_next_opening_even_when_it_is_not_played():
    Settings(chapters=(4,)).save()
    assert [opening.chapter for opening in Control().status().openings] == [1, 2, 3, 4]


def test_the_daily_job_exists_only_while_a_mode_starts_by_itself(monkeypatch):
    jobs = []
    monkeypatch.setattr(host, "is_scheduled", lambda: bool(jobs))
    monkeypatch.setattr(host, "schedule", lambda starts: jobs.append(len(starts)))
    monkeypatch.setattr(host, "unschedule", jobs.clear)
    control = Control()
    assert control.automatic() == []
    control.set_auto("hero", True)
    assert (control.automatic(), jobs) == (["hero"], [2])
    control.set_auto("sea", True)
    assert (control.automatic(), jobs) == (["sea", "hero"], [2])
    control.set_auto("hero", False)
    control.set_auto("sea", False)
    assert (control.automatic(), jobs) == ([], [])


def test_the_bot_is_started_once(monkeypatch):
    monkeypatch.setattr(worker, "running_pid", lambda: 42)
    with pytest.raises(ControlError, match="already running"):
        Control().start("learn")


BOOT = "0b0d7c3e-54e5-4a36-9d4e-3b2f0f3a9f{}"


@pytest.fixture
def adb(monkeypatch):
    answers = {}

    def run(command, **options):
        if command[1] == "devices":
            listed = "".join(f"{serial}\tdevice\n" for serial in answers)
            return subprocess.CompletedProcess(command, 0, f"List of devices attached\n{listed}".encode())
        text = answers.get(command[2], "") if command[1] == "-s" else ""
        return subprocess.CompletedProcess(command, 0, text.encode())

    monkeypatch.setattr(host, "adb_path", lambda: "adb")
    monkeypatch.setattr(host, "_settings", lambda: "")
    monkeypatch.setattr(emulators, "_open_port", lambda port: False)
    monkeypatch.setattr(emulators.subprocess, "run", run)
    return answers


def test_the_only_emulator_with_the_game_is_chosen_and_phones_are_left_alone(adb):
    adb["R58N12ABCDE"] = f"{BOOT.format('01')}\nPhone\npackage:/data/app/base.apk"
    adb["127.0.0.1:16384"] = f"{BOOT.format('02')}\nV2241A\npackage:/data/app/base.apk"
    adb["127.0.0.1:62001"] = f"{BOOT.format('03')}\nNX1"
    assert emulators.choose_serial() == "127.0.0.1:16384"
    assert [(e.name, e.has_game) for e in emulators.detect()] == [
        ("MuMu Player (V2241A)", True),
        ("NoxPlayer (NX1)", False),
    ]


def test_one_emulator_with_two_addresses_is_listed_once(adb):
    for serial in ("127.0.0.1:5555", "emulator-5554"):
        adb[serial] = f"{BOOT.format('01')}\nLD\npackage:/data/app/base.apk"
    assert len(emulators.detect()) == 1


def test_two_emulators_with_the_game_need_a_choice(adb):
    for number in (1, 2):
        adb[f"127.0.0.1:{7554 + number}"] = f"{BOOT.format(f'0{number}')}\nM\npackage:/data/app/base.apk"
    with pytest.raises(host.HostError, match="choose one"):
        emulators.choose_serial()
    Settings(serial="127.0.0.1:7556").save()
    assert emulators.choose_serial() == "127.0.0.1:7556"
