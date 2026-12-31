import io
import shutil
import ssl
import sys
import tempfile
import urllib.request
import zipfile
from pathlib import Path

import certifi

from little_generals import host
from little_generals.settings import home_dir

SYSTEMS = {"darwin": "darwin", "win32": "windows"}
ADDRESS = "https://dl.google.com/android/repository/platform-tools-latest-{}.zip"
PATIENCE = 60


def install() -> str:
    address = ADDRESS.format(SYSTEMS.get(sys.platform, "linux"))
    trusted = ssl.create_default_context(cafile=certifi.where())
    target = host.own_adb().parent
    try:
        with urllib.request.urlopen(address, timeout=PATIENCE, context=trusted) as answer:
            archive = zipfile.ZipFile(io.BytesIO(answer.read()))
        with tempfile.TemporaryDirectory(dir=home_dir()) as folder:
            archive.extractall(folder)
            unpacked = Path(folder) / target.name
            (unpacked / host.own_adb().name).chmod(0o755)
            if target.exists():
                shutil.rmtree(target)
            shutil.move(unpacked, target)
    except (OSError, zipfile.BadZipFile) as error:
        raise host.HostError("problem.adb_not_installed", reason=str(error)) from error
    return str(host.own_adb())
