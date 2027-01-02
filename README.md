# Little Generals Bot

A desktop app that plays two modes of the Vietnamese mobile game "Doi Tuong Nhi Nho" (`com.gameyk.mavn`) in an Android
emulator. The window is in English and Vietnamese, where the app is called "Bot Doi Tuong Nhi Nho".

| Mode | What the bot does |
| --- | --- |
| Sea climb (Tu Hai Phuc Ma) | logs in at 08:00 when a chapter opens, climbs, and tries again after a loss |
| Hero challenge (Thu Thach Tuong) | waits on the page, presses from 25 seconds before 10:00 every day, 20 fights at most |

The bot looks at the screen and taps it, as a player does. It does not change the game, read its memory or touch its
network traffic. It never buys anything and never changes your line-up.

This is a hobby project. It is not made or supported by the publisher of the game.

## Before you use it

- A game can forbid bots and close accounts that use them. Read its terms first. You carry that risk.
- **The speed of the sea fights is limited.** There this build waits about 5% longer, on purpose. Logging in, walking to
  the stage page, the hero challenge, the towers and the daily chores are not slowed down.
- Opening dates start as a calculation from one server. After the first sea run in a season the bot reads the season
  countdown on the stage page and corrects them. Run it once by hand if your server may differ. The next season is
  expected 3 days after this one ends.

## Install

Take the file for your system from the Releases page.

- **Windows:** run `little-generals-bot-windows-x64-setup.exe`. It installs for your user only, needs no administrator
  and adds the app to the Start menu. A newer version installs over the old one and keeps your data.
- **macOS:** open `little-generals-bot-macos-arm64.dmg` and drag the app onto Applications. Open it from there: the
  daily start does not work from the disk image.

| System | State |
| --- | --- |
| macOS on Apple silicon with BlueStacks | the author's machine |
| Windows with BlueStacks | built and started by CI, not yet played on a real machine |
| LDPlayer, MuMu Player, NoxPlayer, MEmu | searched for by their usual ports, not yet tried |
| Android phone over USB or Wi-Fi | not yet tried on a real phone |
| Linux | from source only, with an emulator you open yourself |

The app is not signed. On macOS, open it once, then choose Open Anyway in System Settings > Privacy & Security. On
Windows, choose More info, then Run
anyway. Windows also needs the Microsoft Edge WebView2 Runtime, which Windows 11 already has.

## Update

The app looks for a new version when it opens and every six hours after that. It shows a notice and installs nothing by
itself. Press **Update** and the app downloads the new version, closes, installs it and opens again, with your data kept.
**Check now** in Settings looks at once. Update waits while the bot runs and, with Auto start on, around race time.

Version 0.3.1 and older cannot do this. Install the next version by hand once.

## Uninstall

Open Settings in the app and press **Uninstall**. On Windows, Settings > Apps does the same. It stops the bot, removes
the daily start and the app, and asks whether to delete your settings, learned buttons and logs too. Dragging the
macOS app to the Trash leaves the daily start and the data behind.

If you used the 0.1.0 zip, turn Auto start off and on again in the new app, then delete the old folder.

## Use

1. Install the game in the emulator and log in once by hand, so that the login page shows your server.
2. Set your line-up in the game.
3. Press **Fight now**, or turn on **Auto start** for the mode. On an emulator it does not know yet, the bot reads the
   screen while it plays; do this once before a race.

The bot looks for a running emulator by itself. Press **Find devices** to see the list and choose one when several have the
game. BlueStacks is opened by the bot; open any other emulator yourself. Closing the window does not stop the bot.

If the computer has no adb, the window offers to download it from Google. Emulators usually bring their own.

The computer has to be on, awake and logged in at 07:50 on an opening day, and at 09:55 for the hero
challenge. Do not log in on another device while it plays.

## Climb towers

**Only tried in a simulated game so far.** Choose **Climb towers**, switch on the places and press **Climb now**. The bot fights
the next stage with the line-up you saved, and tries again after a loss.

| Place | Notes |
| --- | --- |
| Main stages | the Xuat Chinh page |
| Trial Tower, Nightmare Tower | every team of a Nightmare floor is skipped through |
| Soul Towers | Qin, Han, Tang and Song, those open that day |

For each place choose how many losses in a row end the climb, or **Try without limit**. A win starts the count again. Places
without limit come last; when there are several, the bot changes place after 10 losses in a row. They go on until nothing is
left to fight or you press Stop. These fights are not slowed down. A sea or hero race that is due goes first.

When the account is logged in on another device, the bot stops and does not log in again by itself.

## Daily chores

**Tried in the real game on one account** (level 156, BlueStacks on macOS), free turns only. Buying more turns, orange and
red voyages, the monthly card reward, and accounts that have not opened every page yet are only tested against a simulated game.

Choose **Daily chores**, switch on what the bot may do, and press **Do them now**. **Only this group** does just the stage
and idle rewards, or just the daily tasks. The bot opens the page of each chore,
does it when the account can, and otherwise goes on to the next one. The log ends with what was done and skipped.

The game runs one thing at a time, so a race goes first. When automatic start is on and a sea or hero race is due, the
chores stop, the race is fought, and the chores that were left go on after it.

| Where | Chores |
| --- | --- |
| Menu | mail, daily sign-in, friend gifts |
| City and battle page | idle income, voyages, quick battle, three likes on the ranking, Chieu Tai at the inn, guild donation, dungeon sweeps |
| Towers | Trial Tower and Nightmare Tower daily rewards, free training in the Faction Tower |
| Adventure page | Ancient Battlefield daily reward, free river chests, idle income of Pass Raid and the stable |
| Arena | idle income of the High Arena |
| Shop page | monthly card daily reward, off at first; switch it on only with an active card |
| Daily page | free recruit, task rewards and the 100-point chest |

With **Monthly card daily reward** on, the bot first lets the game's own assistant collect everything on its daily tab, which
is free, including gifts you switched off here. It then does by itself what the assistant did not mark as finished. This has
only been tried in a simulated game.

Three chores let you choose how many turns to take. Free turns go first, and the window shows what the rest costs:

| Chore | Bao Ngoc for each turn |
| --- | --- |
| Guild donation | 0, 0, 20, 40, 60 |
| Quick battle | 0, 50, 100, 200, 300 |
| Chieu Tai at the inn | 0, 50, 100, 150, 200 |

**Voyages** go out from the colour you choose upwards, best colour first. When none is good enough, the bot uses the free
refreshes and looks again. Tick **Use up energy** to go on until the energy is gone: the bot then refreshes with tickets, and
with Bao Ngoc when there are no tickets left, 30 each and at most 20 times a run. Where the account has the **Phai nhanh**
switch, the bot turns it on.

**Dungeon sweeps** use the free turns of all four dungeons. Tick **Buy more** to buy the extra turns too. The game sells
them all at once, 20 to 200 Bao Ngoc a turn, and how many there are depends on the account.

Nothing is spent unless you choose it. The bot reads the price on the screen first and does not pay one that the game's own
price list does not have. It works in the Vietnamese version of the game, and does not start by itself yet.

## Use a real phone

The bot controls a phone the same way as an emulator: it looks at the screen and taps.

1. On the phone, tap Settings > About phone > Build number 7 times, then turn on USB debugging in Developer options.
   Xiaomi phones also need USB debugging (Security settings).
2. Plug in the cable and tap Allow on the phone. Some brands need their USB driver on Windows.
3. Press **Find devices** and choose the phone. A phone is never used until you choose it.
4. To drop the cable, press **Switch to Wi-Fi**. It lasts until the phone restarts. Use it on your own network only:
   the phone then listens for debugging there, and asks before it trusts a new computer.

The bot cannot open a screen lock. Remove the PIN or leave the phone unlocked, and keep it charging: the bot keeps the
screen on while it plays and restores the setting afterwards. It uses the phone's screen, so nobody else can use the
phone meanwhile.

## How it learns an emulator

1. The bot comes with pictures of the buttons. The game always plays upright: a wide or sideways screen shows it in the
   middle between two borders, and a taller one moves the buttons down. The bot cuts the borders off, scales what is
   left to one size and looks for each button near its usual place. One match is enough to keep it.
2. A button that does not match is found by reading the text on the screen: its words, colour and rough position. It is
   trusted after it was seen three times in the same place, and stored in a profile on your computer.
3. A trusted button is found by its picture alone. When all of them are trusted, text reading is off.
4. A button that no longer reacts, or a screen that stays unknown, is read and learned again.

The first run can therefore be slower. The buttons of a battle are learned during the first fights.

Profiles are files named `<model>-<width>x<height>.npz` in the `profiles` folder of the data folder. You can give yours
to someone with the same emulator and display size.

| System | Data folder |
| --- | --- |
| macOS | `~/Library/Application Support/little-generals-bot` |
| Windows | `%LOCALAPPDATA%\little-generals-bot` |
| Linux | `~/.local/share/little-generals-bot` |

Settings can move all of it to another folder or drive. If that drive is not connected, the bot uses the default folder
and says so. Only `location.json` and the schedule's own log always stay in the default folder.

## Use it from an AI client (MCP)

The bot has an MCP server over standard input and output. Its tools read the status and the log, find emulators, take a
screenshot, start and stop the bot, and set which modes start by themselves.

```json
{
  "mcpServers": {
    "little-generals-bot": {
      "command": "/Applications/Little Generals Bot.app/Contents/MacOS/little-generals-bot-cli",
      "args": ["mcp"]
    }
  }
}
```

On Windows the command is the full path of `little-generals-bot-cli.exe`. The bot itself never needs an AI client.

## Work on it

```sh
pnpm --dir ui install
pnpm --dir ui build
uv sync
uv run python -m little_generals
uv run pytest
uv run ruff check .
uv run pyinstaller --noconfirm packaging/little-generals-bot.spec
uv run python packaging/pack.py macos-arm64
uv run python packaging/try_install.py macos-arm64
```

`pack.py` makes the disk image on macOS and the installer on Windows, where it needs Inno Setup 6. `try_install.py`
installs, updates and removes the result. It also clears the app's web cache on your computer.

On Linux the window also needs `uv pip install "pywebview[qt]"`.

Commands without a window: `run`, `calendar`, `schedule on`, `schedule off`, `get-adb`, `mcp`, `selftest`,
`update`, `uninstall`. `run` and `schedule` take `--mode sea` or `--mode hero`, and `run` also `--mode daily` or
`--mode towers`.

The icon is the game's own and belongs to its publisher.

A tag such as `v0.1.0` builds the Windows and macOS files and puts them on the Releases page.
