import hashlib
import io
import json
import subprocess
import sys
import time
from datetime import datetime

import pytest

from little_generals import control as control_module
from little_generals import host, update, worker
from little_generals.control import Control, ControlError, near_race

PACKAGE = b"the new app" * 100_000
NAME = update.PACKAGES["darwin"]


def release(version, name=NAME, digest=None, **changes):
    asset = {
        "name": name,
        "size": len(PACKAGE),
        "digest": digest or f"sha256:{hashlib.sha256(PACKAGE).hexdigest()}",
        "browser_download_url": f"https://example.test/{version}",
    }
    return {"tag_name": f"v{version}", "draft": False, "html_url": f"page/{version}", "assets": [asset], **changes}


@pytest.fixture(autouse=True)
def site(tmp_path, monkeypatch):
    monkeypatch.setenv("LITTLE_GENERALS_HOME", str(tmp_path / "home"))
    monkeypatch.setattr(sys, "platform", "darwin")
    monkeypatch.setattr(host, "is_scheduled", lambda: False)
    monkeypatch.setattr(update, "prepare", lambda package, version="": package)
    listed = []

    def answer(address):
        return io.BytesIO(json.dumps(listed).encode() if address == update.RELEASES else PACKAGE)

    monkeypatch.setattr(update, "_open", answer)
    return listed


def test_the_highest_release_for_this_computer_is_offered(site):
    site += [
        release("0.9.0"),
        release("0.10.0"),
        release("0.11.0", draft=True),
        release("0.12.0", name="other.zip"),
        release("0.13.0", digest="md5:1"),
        release("0.14.0", tag_name="nightly"),
    ]
    assert update.newest("0.3.1").version == "0.10.0"
    assert update.newest("0.10.0") is None


def test_an_update_is_downloaded_once_and_old_ones_are_cleared(site, monkeypatch):
    site.append(release("0.4.0"))
    updater = update.Updater("0.3.1")
    assert updater.check() == "0.4.0"
    assert updater.state.phase == "available"
    package = updater.fetch()
    assert package.read_bytes() == PACKAGE
    assert (updater.state.phase, updater.state.version) == ("available", "0.4.0")
    again = update.Updater("0.3.1")

    def no_download(address):
        assert address == update.RELEASES
        return io.BytesIO(json.dumps(site).encode())

    monkeypatch.setattr(update, "_open", no_download)
    assert again.fetch() == package
    assert not again.clear_old()
    assert package.exists()
    assert update.Updater("0.4.0").clear_old()
    assert not package.exists()


def test_a_damaged_download_is_refused(site):
    site.append(release("0.4.0", digest=f"sha256:{'0' * 64}"))
    updater = update.Updater("0.3.1")
    with pytest.raises(host.HostError, match="damaged"):
        updater.fetch()
    assert updater.state.phase == "available"
    assert list((update.folder() / "0.4.0").iterdir()) == []


def test_no_connection_is_told_to_the_player(monkeypatch):
    def refuse(address):
        raise OSError("offline")

    monkeypatch.setattr(update, "_open", refuse)
    with pytest.raises(host.HostError, match="offline"):
        Control().check_update()


@pytest.mark.parametrize(
    ("clock", "near"), [("07:10", False), ("07:25", True), ("08:20", True), ("09:30", True), ("12:00", False)]
)
def test_race_time_is_kept_free(clock, near):
    assert near_race(datetime.fromisoformat(f"2027-01-05T{clock}:00")) is near


def test_an_update_waits_for_the_bot_and_the_race(site, monkeypatch):
    site.append(release("99.0.0"))
    monkeypatch.setattr(control_module, "near_race", lambda now: False)
    control = Control()
    assert control.check_update() == control.status().update.version == "99.0.0"
    assert not update.folder().exists()
    monkeypatch.setattr(worker, "running_pid", lambda: 42)
    with pytest.raises(ControlError, match="running"):
        control.prepare_update()
    monkeypatch.setattr(worker, "running_pid", lambda: 0)
    monkeypatch.setattr(control_module, "near_race", lambda now: True)
    monkeypatch.setattr(control, "automatic", lambda: ["sea"])
    with pytest.raises(ControlError, match="race"):
        control.prepare_update()
    monkeypatch.setattr(control, "automatic", list)
    assert control.prepare_update().read_bytes() == PACKAGE


@pytest.mark.skipif(host.WINDOWS, reason="Windows runs the installer")
@pytest.mark.parametrize("arrives", [True, False])
def test_the_app_is_swapped_after_it_closed_or_kept(tmp_path, arrives):
    app, new, old = tmp_path / "My App.app", tmp_path / "new.app", tmp_path / ".old"
    app.mkdir()
    (app / "version").write_text("old")
    if arrives:
        new.mkdir()
        (new / "version").write_text("new")
    closing = subprocess.Popen(["cat"], stdin=subprocess.PIPE)
    swap = subprocess.Popen(
        ["/bin/sh", "-c", update.SWAP_AFTER_EXIT, str(closing.pid), str(app), str(new), str(old), ""],
        stderr=subprocess.DEVNULL,
    )
    time.sleep(0.1)
    assert (app / "version").read_text() == "old"
    closing.communicate()
    swap.wait(timeout=60)
    assert (app / "version").read_text() == ("new" if arrives else "old")
    assert not old.exists()
