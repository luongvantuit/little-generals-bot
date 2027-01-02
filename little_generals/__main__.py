import argparse
import sys
from datetime import datetime
from pathlib import Path

from little_generals import daily, host, season, worker
from little_generals.settings import Settings, home_dir


def set_schedule(mode: str, enabled: bool) -> int:
    from little_generals.control import Control

    try:
        Control().set_auto(mode, enabled)
    except host.HostError as error:
        print(error, file=sys.stderr)
        return 1
    print(f"{mode}: {'on' if enabled else 'off'}")
    return 0


def update_now(package: Path | None) -> int:
    from little_generals import update
    from little_generals.control import Control

    try:
        if host.installation() is None:
            raise host.HostError("problem.not_installed")
        ready = update.prepare(package) if package else Control().prepare_update()
        update.install(ready, reopen=False)
    except (host.HostError, OSError) as error:
        print(error, file=sys.stderr)
        return 1
    return 0


def selftest() -> int:
    import importlib

    import numpy as np
    from PIL import Image, ImageDraw, ImageFont

    from little_generals.layout import likeness
    from little_generals.reader import Reader

    problems = []
    try:
        image = Image.new("RGB", (720, 300), "white")
        ImageDraw.Draw(image).text((200, 120), "Vao game", "black", ImageFont.load_default(44))
        words = [word.text for word in Reader().read(np.asarray(image))]
        if not any(likeness(word, "vao game") > 0.8 for word in words):
            problems.append(f"text was not read: {words}")
        if sys.platform in ("darwin", "win32"):
            from little_generals.window import page

            importlib.import_module("webview.guilib").initialize()
            if not page().exists():
                problems.append("the window's page is missing")
        importlib.import_module("little_generals.mcp_server")
    except Exception as error:
        problems.append(repr(error))
    (home_dir() / "selftest.txt").write_text("\n".join(problems) or "ok", encoding="utf-8")
    return 1 if problems else 0


def main() -> int:
    parser = argparse.ArgumentParser(prog="little-generals-bot")
    commands = parser.add_subparsers(dest="command")
    commands.add_parser("calendar", help="print the next openings")
    run = commands.add_parser("run", help="fight now")
    run.add_argument("--fights", type=int, default=0)
    commands.add_parser("scheduled", help="wait for today's opening, then fight")
    schedule = commands.add_parser("schedule", help="let a mode start by itself")
    schedule.add_argument("state", choices=["on", "off"])
    run.add_argument("--mode", choices=["sea", "hero", "daily", "towers"], default="sea")
    run.add_argument("--only", nargs="+", choices=daily.NAMES, default=[], help="do only these daily chores")
    schedule.add_argument("--mode", choices=["sea", "hero"], default="sea")
    commands.add_parser("selftest", help="check that text reading and the window work on this computer")
    commands.add_parser("mcp", help="serve the bot's tools to an AI client over standard input and output")
    commands.add_parser("get-adb", help="download adb from Google into the data folder")
    newer = commands.add_parser("update", help="install the newest release over this app")
    newer.add_argument("--package", type=Path, help="install this downloaded package instead")
    for name, text in (
        ("clean", "stop the bot and remove its schedule; the uninstaller runs this"),
        ("uninstall", "remove the installed app"),
    ):
        command = commands.add_parser(name, help=text)
        command.add_argument("--data", action="store_true", help="also delete settings, learned buttons and logs")
    args = parser.parse_args()
    if args.command == "calendar":
        if sys.stdout:
            for opening, chapter in season.upcoming(datetime.now(), Settings.load().chapters, 6):
                print(f"{opening:%Y-%m-%d %H:%M} chapter {chapter}")
        return 0
    if args.command == "run":
        return worker.work(lambda: worker.run(args.mode, args.fights, tuple(args.only)))
    if args.command == "scheduled":
        return worker.work(worker.scheduled, worker.clear_way)
    if args.command == "get-adb":
        from little_generals import platform_tools

        print(platform_tools.install())
        return 0
    if args.command == "update":
        return update_now(args.package)
    if args.command == "mcp":
        from little_generals.mcp_server import serve

        serve()
        return 0
    if args.command == "selftest":
        return selftest()
    if args.command in ("clean", "uninstall"):
        from little_generals import uninstall

        if args.command == "uninstall":
            return uninstall.run(args.data)
        uninstall.clean(args.data)
        return 0
    if args.command == "schedule":
        return set_schedule(args.mode, args.state == "on")
    from little_generals.window import show

    show()
    return 0


if __name__ == "__main__":
    sys.exit(main())
