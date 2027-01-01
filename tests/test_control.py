import io
import subprocess
import zipfile

import pytest

from little_generals import device as device_module
from little_generals import emulators, host, platform_tools, worker
from little_generals.control import Control, ControlError
from little_generals.device import Device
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
    assert [entry.message.code for entry in control.log()] == ["log.auto_on"] * 2 + ["log.auto_off"] * 2


def test_the_bot_is_started_once(monkeypatch):
    monkeypatch.setattr(worker, "running_pid", lambda: 42)
    with pytest.raises(ControlError, match="already running"):
        Control().start("sea")


BOOT = "0b0d7c3e-54e5-4a36-9d4e-3b2f0f3a9f{}"


@pytest.fixture
def adb(monkeypatch):
    answers = {}

    def run(command, **options):
        if command[1] == "devices":
            listed = "".join(f"{serial}\tdevice\n" for serial in answers)
            return subprocess.CompletedProcess(command, 0, f"List of devices attached\n{listed}".encode())
        text = answers.get(command[2 if command[1] == "-s" else 1], "")
        return subprocess.CompletedProcess(command, 0, text.encode())

    monkeypatch.setattr(host, "adb_path", lambda: "adb")
    monkeypatch.setattr(host, "_settings", lambda: "")
    monkeypatch.setattr(emulators, "_open_port", lambda port: False)
    monkeypatch.setattr(emulators.subprocess, "run", run)
    return answers


def test_a_phone_is_listed_but_only_used_when_chosen(adb):
    adb["R58N12ABCDE"] = f"{BOOT.format('01')}\nPhone\npackage:/data/app/base.apk"
    adb["127.0.0.1:16384"] = f"{BOOT.format('02')}\nV2241A\npackage:/data/app/base.apk"
    adb["127.0.0.1:62001"] = f"{BOOT.format('03')}\nNX1"
    assert emulators.choose_serial() == "127.0.0.1:16384"
    assert [(e.name, e.has_game) for e in emulators.detect()] == [
        ("MuMu Player (V2241A)", True),
        ("NoxPlayer (NX1)", False),
        ("Phone", True),
    ]
    Settings(serial="R58N12ABCDE").save()
    assert emulators.choose_serial() == "R58N12ABCDE"
    assert Device().phone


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


def test_a_phone_leaves_the_cable_when_it_is_on_wifi(adb, monkeypatch):
    monkeypatch.setattr(emulators.time, "sleep", lambda seconds: None)
    adb["R58N12ABCDE"] = "10.0.0.0/8 dev rmnet0 src 10.1.1.1"
    with pytest.raises(host.HostError, match="not on Wi-Fi"):
        emulators.go_wireless("R58N12ABCDE")
    adb["R58N12ABCDE"] = "192.168.1.0/24 dev wlan0 proto kernel scope link src 192.168.1.23"
    with pytest.raises(host.HostError, match="192.168.1.23:5555"):
        emulators.go_wireless("R58N12ABCDE")
    adb["connect"] = "connected to 192.168.1.23:5555"
    Settings(serial="R58N12ABCDE").save()
    assert Control().go_wireless() == Settings.load().serial == "192.168.1.23:5555"


def test_a_phone_stays_awake_while_the_bot_plays_and_gets_its_setting_back(adb, monkeypatch):
    Settings(serial="R58N12ABCDE").save()
    device, sent = Device(), []
    answers = {"settings get global stay_on_while_plugged_in": "2"}
    monkeypatch.setattr(device_module.time, "sleep", lambda seconds: None)
    monkeypatch.setattr(device, "shell", lambda *words: sent.append(" ".join(words)) or answers.get(sent[-1], ""))
    device.wake()
    device.release()
    assert "svc power stayon true" in sent[1]
    assert sent[-1] == "settings put global stay_on_while_plugged_in 2"
    answers[device_module.LOCKED] = "isKeyguardShowing=true"
    with pytest.raises(device_module.DeviceError, match="locked"):
        device.wake()


def archive(name):
    packed = io.BytesIO()
    with zipfile.ZipFile(packed, "w") as files:
        files.writestr(f"platform-tools/{name}", "adb")
    return io.BytesIO(packed.getvalue())


def test_adb_is_downloaded_when_the_player_asks(monkeypatch):
    monkeypatch.setattr(host, "known_adbs", list)
    monkeypatch.setattr(host.shutil, "which", lambda name: None)
    monkeypatch.setattr(platform_tools.urllib.request, "urlopen", lambda *a, **k: archive(host.own_adb().name))
    control = Control()
    assert not control.status().has_adb
    assert control.install_adb() == host.adb_path() == str(host.own_adb())
    assert control.status().has_adb
    control.install_adb()


def test_a_failed_download_keeps_the_old_adb(monkeypatch):
    host.own_adb().parent.mkdir()
    host.own_adb().write_text("old")
    monkeypatch.setattr(platform_tools.urllib.request, "urlopen", lambda *a, **k: io.BytesIO(b"not a zip"))
    with pytest.raises(host.HostError, match="was not installed"):
        Control().install_adb()
    assert host.own_adb().read_text() == "old"
