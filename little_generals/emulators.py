import re
import socket
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass

from little_generals import host
from little_generals.settings import Settings

GAME = "com.gameyk.mavn"
WIRELESS_PORT = 5555
WIFI_ADDRESS = re.compile(r"dev wlan\d+ .*?src (\d+\.\d+\.\d+\.\d+)")
PORTS = {
    **dict.fromkeys(range(5555, 5596, 10), "BlueStacks"),
    **dict.fromkeys((5557, 5559, 5561), "LDPlayer"),
    **dict.fromkeys((7555, 16384, 16416, 16448, 16480), "MuMu Player"),
    **dict.fromkeys((62001, 62025, 62026, 62027), "NoxPlayer"),
    **dict.fromkeys((21503, 21513, 21523), "MEmu"),
}


@dataclass(frozen=True)
class Emulator:
    serial: str
    name: str
    has_game: bool
    phone: bool = False
    allowed: bool = True


def _adb(program: str, *arguments: str, timeout: float = 5) -> str:
    try:
        done = subprocess.run([program, *arguments], capture_output=True, timeout=timeout, creationflags=host.NO_WINDOW)
    except (OSError, subprocess.TimeoutExpired):
        return ""
    return done.stdout.decode(errors="replace").strip()


def _open_port(port: int) -> bool:
    with socket.socket() as probe:
        probe.settimeout(0.3)
        return probe.connect_ex(("127.0.0.1", port)) == 0


def is_local(serial: str) -> bool:
    return serial.startswith(("127.0.0.1:", "localhost:", "emulator-"))


def _describe(program: str, serial: str) -> tuple[str, Emulator] | None:
    answer = _adb(
        program,
        "-s",
        serial,
        "shell",
        f"cat /proc/sys/kernel/random/boot_id; getprop ro.product.model; pm path {GAME}",
    ).splitlines()
    if len(answer) < 2 or len(answer[0]) != 36:
        return None
    port = serial.rpartition(":")[2]
    maker = "BlueStacks" if serial == host.bluestacks_serial() else PORTS.get(int(port) if port.isdigit() else 0, "")
    model = answer[1].strip()
    name = f"{maker} ({model})" if maker else model
    return answer[0], Emulator(
        serial, name, any(line.startswith("package:") for line in answer[2:]), phone=not is_local(serial)
    )


def detect() -> list[Emulator]:
    program = host.adb_path()
    with ThreadPoolExecutor(8) as pool:
        ports = sorted(PORTS | {int(host.bluestacks_serial().rpartition(":")[2]): ""})
        reachable = [port for port, is_open in zip(ports, pool.map(_open_port, ports), strict=True) if is_open]
        list(pool.map(lambda port: _adb(program, "connect", f"127.0.0.1:{port}"), reachable))
        listed = [line.split() for line in _adb(program, "devices").splitlines()[1:]]
        serials = [parts[0] for parts in listed if parts[1:] == ["device"]]
        waiting = [parts[0] for parts in listed if parts[1:] == ["unauthorized"] and not is_local(parts[0])]
        described = list(pool.map(lambda serial: _describe(program, serial), sorted(serials)))
    found = {}
    for item in described:
        if item:
            found.setdefault(*item)
    ready = sorted(found.values(), key=lambda emulator: (emulator.phone, not emulator.has_game))
    return ready + [Emulator(serial, serial, has_game=False, phone=True, allowed=False) for serial in waiting]


def go_wireless(serial: str) -> str:
    program = host.adb_path()
    address = WIFI_ADDRESS.search(_adb(program, "-s", serial, "shell", "ip route"))
    if not address:
        raise host.HostError("problem.phone_without_wifi")
    wireless = f"{address[1]}:{WIRELESS_PORT}"
    _adb(program, "-s", serial, "tcpip", str(WIRELESS_PORT))
    for _ in range(6):
        time.sleep(1)
        if "connected to" in _adb(program, "connect", wireless):
            return wireless
    raise host.HostError("problem.phone_wifi_failed", address=wireless)


def choose_serial() -> str:
    if chosen := Settings.load().serial:
        return chosen
    if host.is_bluestacks():
        return host.bluestacks_serial()
    playable = [emulator for emulator in detect() if emulator.has_game and not emulator.phone]
    if len(playable) > 1:
        raise host.HostError("problem.several_emulators", serials=[emulator.serial for emulator in playable])
    if not playable:
        raise host.HostError("problem.no_emulator")
    return playable[0].serial
