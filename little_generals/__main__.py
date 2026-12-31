import argparse
import sys
from datetime import datetime

from little_generals import host, season, worker
from little_generals.settings import Settings, home_dir


def set_schedule(enable: bool) -> int:
    start = datetime.combine(datetime.now().date(), season.OPENS_AT) - worker.LEAD
    try:
        print("schedule:", host.schedule(start) if enable else host.unschedule())
    except host.HostError as error:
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
    commands.add_parser("learn", help="walk to the stage page and learn the buttons without fighting")
    commands.add_parser("run", help="fight now").add_argument("--fights", type=int, default=0)
    commands.add_parser("scheduled", help="wait for today's opening, then fight")
    commands.add_parser("schedule", help="turn the daily job on or off").add_argument("state", choices=["on", "off"])
    commands.add_parser("selftest", help="check that text reading and the window work on this computer")
    commands.add_parser("mcp", help="serve the bot's tools to an AI client over standard input and output")
    args = parser.parse_args()
    if args.command == "calendar":
        if sys.stdout:
            for opening, chapter in season.upcoming(datetime.now(), Settings.load().chapters, 6):
                print(f"{opening:%Y-%m-%d %H:%M} chapter {chapter}")
        return 0
    if args.command == "learn":
        return worker.work(worker.learn)
    if args.command == "run":
        return worker.work(lambda: worker.run(args.fights))
    if args.command == "scheduled":
        return worker.work(worker.scheduled)
    if args.command == "mcp":
        from little_generals.mcp_server import serve

        serve()
        return 0
    if args.command == "selftest":
        return selftest()
    if args.command == "schedule":
        return set_schedule(args.state == "on")
    from little_generals.window import show

    show()
    return 0


if __name__ == "__main__":
    sys.exit(main())
