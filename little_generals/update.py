import contextlib
import hashlib
import http.client
import json
import os
import plistlib
import re
import shutil
import ssl
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass, replace
from pathlib import Path

import certifi

from little_generals import host
from little_generals.settings import home_dir

RELEASES = "https://api.github.com/repos/luongvantuit/little-generals-bot/releases?per_page=20"
PACKAGES = {
    "darwin": "little-generals-bot-macos-arm64.dmg",
    "win32": "little-generals-bot-windows-x64-setup.exe",
}
TAG = re.compile(r"v(\d+)\.(\d+)\.(\d+)")
PATIENCE = 30
CHUNK = 1 << 18
CHECK_EVERY = 6 * 3600
RETRY_EVERY = 15 * 60
OFFLINE = (OSError, http.client.HTTPException)
SWAP_AFTER_EXIT = """
while kill -0 "$0" 2>/dev/null; do sleep 0.2; done
rm -rf "$3"
if mv "$1" "$3"; then
  if mv "$2" "$1"; then rm -rf "$3"; else rm -rf "$1"; mv "$3" "$1"; fi
fi
if [ -n "$4" ]; then open "$1"; fi
"""


class UpdateError(host.HostError):
    pass


@dataclass(frozen=True)
class Release:
    version: str
    page: str
    address: str
    size: int
    digest: str


@dataclass(frozen=True)
class Update:
    version: str = ""
    page: str = ""
    phase: str = ""
    share: int = 0


def numbers(version: str) -> tuple[int, ...]:
    return tuple(int(part) for part in version.split("."))


def folder() -> Path:
    return home_dir() / "update"


def _open(address: str):
    asked = urllib.request.Request(address, headers={"User-Agent": "little-generals-bot"})
    return urllib.request.urlopen(asked, timeout=PATIENCE, context=ssl.create_default_context(cafile=certifi.where()))


def newest(current: str) -> Release | None:
    with _open(RELEASES) as answer:
        listed = json.load(answer)
    found = []
    for release in listed:
        tag = TAG.fullmatch(release["tag_name"])
        if release["draft"] or not tag:
            continue
        for asset in release["assets"]:
            kind, _, digest = (asset.get("digest") or "").partition(":")
            if asset["name"] == PACKAGES.get(sys.platform) and kind == "sha256" and digest:
                version = ".".join(tag.groups())
                address = asset["browser_download_url"]
                found.append(Release(version, release["html_url"], address, asset["size"], digest))
    best = max(found, key=lambda release: numbers(release.version), default=None)
    return best if best and numbers(best.version) > numbers(current) else None


def digest_of(path: Path) -> str:
    with open(path, "rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def download(release: Release, report: Callable[[int], None]) -> Path:
    target = folder() / release.version / PACKAGES[sys.platform]
    if target.exists() and digest_of(target) == release.digest:
        return target
    target.parent.mkdir(parents=True, exist_ok=True)
    partial = target.with_name(f"{target.name}.part")
    seen, got = hashlib.sha256(), 0
    try:
        with _open(release.address) as answer, open(partial, "wb") as file:
            while chunk := answer.read(CHUNK):
                file.write(chunk)
                seen.update(chunk)
                got += len(chunk)
                report(min(99, got * 100 // release.size))
        if seen.hexdigest() != release.digest:
            raise UpdateError("problem.update_damaged")
        partial.replace(target)
    finally:
        partial.unlink(missing_ok=True)
    return target


def _run(*words: str) -> None:
    subprocess.run(words, check=True, capture_output=True)


def unpack(package: Path) -> Path:
    if host.WINDOWS:
        return package
    target = package.parent / "Little Generals Bot.app"
    shutil.rmtree(target, ignore_errors=True)
    with tempfile.TemporaryDirectory() as volume:
        _run("hdiutil", "attach", "-nobrowse", "-readonly", "-mountpoint", volume, str(package))
        try:
            _run("ditto", str(Path(volume) / target.name), str(target))
        finally:
            _run("hdiutil", "detach", "-force", volume)
    _run("codesign", "--verify", "--deep", "--strict", str(target))
    return target


def version_of(app: Path) -> str:
    return plistlib.loads((app / "Contents" / "Info.plist").read_bytes())["CFBundleShortVersionString"]


def prepare(package: Path, version: str = "") -> Path:
    try:
        ready = unpack(package)
        if version and host.MACOS and version_of(ready) != version:
            raise UpdateError("problem.update_damaged")
    except (OSError, KeyError, ValueError, subprocess.CalledProcessError) as error:
        raise UpdateError("problem.update_damaged") from error
    return ready


def install(ready: Path, reopen: bool) -> None:
    program = host.installation()
    if program is None:
        raise UpdateError("problem.not_installed")
    if host.WINDOWS:
        arguments = [str(ready), "/SILENT", "/SUPPRESSMSGBOXES", "/NORESTART", *(["/REOPEN"] if reopen else [])]
        subprocess.Popen(
            arguments,
            cwd=tempfile.gettempdir(),
            env={**os.environ, "PYINSTALLER_RESET_ENVIRONMENT": "1"},
            creationflags=host.NO_WINDOW,
        )
        return
    old = program.with_name(f".{program.stem} old")
    subprocess.Popen(
        ["/bin/sh", "-c", SWAP_AFTER_EXIT, str(os.getpid()), str(program), str(ready), str(old), "1" if reopen else ""],
        cwd="/",
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        start_new_session=True,
    )


class Updater:
    def __init__(self, current: str) -> None:
        self._current = current
        self._release: Release | None = None
        self._turn = threading.Lock()
        self.state = Update()

    def clear_old(self) -> bool:
        updated = (folder() / self._current).is_dir()
        for item in folder().glob("*"):
            with contextlib.suppress(ValueError):
                if numbers(item.name) <= numbers(self._current):
                    shutil.rmtree(item, ignore_errors=True)
        return updated

    def check(self) -> str:
        with self._turn:
            return self._check()

    def _check(self) -> str:
        try:
            release = newest(self._current)
        except (*OFFLINE, ValueError, KeyError, TypeError) as error:
            raise UpdateError("problem.update_not_checked", reason=str(error)) from error
        self._release = release
        self.state = Update(release.version, release.page, "available") if release else Update()
        return release.version if release else ""

    def fetch(self) -> Path:
        with self._turn:
            if not self._check():
                raise UpdateError("problem.update_none")
            found = self.state
            self.state = replace(found, phase="downloading")
            try:
                return prepare(download(self._release, self._report), self._release.version)
            except OFFLINE as error:
                raise UpdateError("problem.update_not_downloaded", reason=str(error)) from error
            finally:
                self.state = found

    def _report(self, share: int) -> None:
        self.state = replace(self.state, share=share)

    def watch(self) -> None:
        threading.Thread(target=self._watch, daemon=True).start()

    def _watch(self) -> None:
        while True:
            try:
                self.check()
                time.sleep(CHECK_EVERY)
            except host.HostError:
                time.sleep(RETRY_EVERY)
