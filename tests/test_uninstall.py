import plistlib

import pytest

from little_generals import host, uninstall
from little_generals.settings import NAME, Settings, data_dir, home_dir, move_data


@pytest.fixture(autouse=True)
def home(tmp_path, monkeypatch):
    monkeypatch.setenv("LITTLE_GENERALS_HOME", str(tmp_path / "home"))
    monkeypatch.setattr(host, "is_scheduled", lambda: False)


def test_data_stays_unless_asked():
    Settings(chapters=(4,)).save()
    uninstall.clean(data=False)
    assert Settings.load().chapters == (4,)


def test_data_on_another_drive_is_deleted_and_the_players_files_stay(tmp_path):
    drive = tmp_path / "drive"
    drive.mkdir()
    move_data(drive)
    Settings().save()
    (data_dir() / "profiles").mkdir()
    (home_dir() / "mine.txt").write_text("keep")
    uninstall.clean(data=True)
    assert list(drive.iterdir()) == []
    assert [path.name for path in home_dir().iterdir()] == ["mine.txt"]


@pytest.mark.parametrize("packaged", [True, False])
def test_only_the_packaged_apps_schedule_is_removed(monkeypatch, packaged):
    removed = []
    monkeypatch.setattr(host, "is_scheduled", lambda: True)
    monkeypatch.setattr(host, "schedule_is_packaged", lambda: packaged)
    monkeypatch.setattr(host, "unschedule", lambda: removed.append(True))
    uninstall.clean(data=False)
    assert bool(removed) is packaged


@pytest.mark.parametrize(
    ("program", "packaged"),
    [
        (["/Applications/Little Generals Bot.app/Contents/MacOS/little-generals-bot"], True),
        (["/x/python", "-m"], False),
    ],
)
def test_the_schedule_tells_a_packaged_app_from_a_source_copy(tmp_path, monkeypatch, program, packaged):
    monkeypatch.setattr(host, "MACOS", True)
    monkeypatch.setattr(host, "LAUNCH_AGENTS", tmp_path)
    job = {"ProgramArguments": ["/usr/bin/caffeinate", "-dims", *program, "scheduled"]}
    (tmp_path / f"local.{NAME}.plist").write_bytes(plistlib.dumps(job))
    assert host.schedule_is_packaged() is packaged


def test_a_source_copy_cannot_uninstall_itself(capsys):
    assert uninstall.run(data=True) == 1
    assert "not installed" in capsys.readouterr().err
