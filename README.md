# Little Generals Bot

A desktop app that plays the "Tu Hai Phuc Ma" climb of the Vietnamese mobile game "Doi Tuong Nhi Nho"
(`com.gameyk.mavn`) in an Android emulator. It logs in when a chapter opens, fights, skips the battle, goes to the
next stage and tries again after a loss.

The bot looks at the screen and taps it, as a player does. It does not change the game, read its memory or touch its
network traffic. It never buys anything and never changes your line-up.

This is a hobby project. It is not made or supported by the publisher of the game.

## Before you use it

- A game can forbid bots and close accounts that use them. Read its terms first. You carry that risk.
- **The speed is limited.** This build waits an extra 10% of the time every step took. It is slower than the author's
  own bot, on purpose.
- Opening dates are computed from one group of servers. Check that the first line of the window matches your game.

## Install

Take the file for your system from the Releases page, unpack it and open it.

| System | State |
| --- | --- |
| macOS on Apple silicon with BlueStacks | the author's machine |
| Windows with BlueStacks | built and started by CI, not yet played on a real machine |
| Another emulator | open it yourself, turn adb on and enter its adb address |
| Linux | from source only, with an emulator you open yourself |

The app is not signed. On macOS, right-click it and choose Open. On Windows, choose More info, then Run anyway.

## Use

1. Install the game in the emulator and log in once by hand, so that the login page shows your server.
2. Set your line-up in the game.
3. Press **Learn buttons**. The bot logs in, walks to the stage page and stops there without fighting.
4. Press **Turn schedule on**, or **Fight now** when a chapter is open.

The computer has to be on, awake and logged in at 07:50 on an opening day. The bot opens BlueStacks itself.
Do not log in on another device while it plays.

## How it learns an emulator

1. On an unknown emulator the bot reads the text on the screen and finds each button by its words, colour and rough
   position.
2. A button is trusted after it was seen three times in the same place. Its position and a small picture of it are
   stored in a profile on your computer.
3. A trusted button is found by its picture alone. When all of them are trusted, text reading is off.
4. A button that no longer reacts, or a screen that stays unknown, is read and learned again.

The first run is therefore slower. The buttons of a battle are learned during the first fights.

Profiles are files named `<model>-<width>x<height>.npz` in the `profiles` folder of the data folder. You can give yours
to someone with the same emulator and display size.

| System | Data folder |
| --- | --- |
| macOS | `~/Library/Application Support/little-generals-bot` |
| Windows | `%LOCALAPPDATA%\little-generals-bot` |
| Linux | `~/.local/share/little-generals-bot` |

## Work on it

```sh
uv sync
uv run python -m little_generals
uv run pytest
uv run ruff check .
uv run pyinstaller --noconfirm packaging/little-generals-bot.spec
```

Commands without a window: `learn`, `run`, `run --fights 5`, `calendar`, `schedule on`, `schedule off`, `selftest`.

A tag such as `v0.1.0` builds the Windows and macOS files and puts them on the Releases page.

## Planned

- The hero challenge
- Daily tasks
