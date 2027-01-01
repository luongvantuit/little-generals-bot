# For maintainers and agents

`README.md` says what the bot does and how to build it. This file holds what the code does not show.

## Rules

- No comments or docstrings. Code and docs are in English. Text for the player lives in `ui/messages`, in
  English and Vietnamese.
- The code runs on Windows, macOS and Linux.
- The bot only taps. Do not add code that changes the game, reads its memory or touches its network traffic. It must
  not buy, press reset or change the line-up.
- Files in `ui/src/components/ui` come from the shadcn command line. Wrap them, do not edit them.

## Speed

- `little_generals/pace.py` holds the slowdown. It applies to the fights only and must stay at 5% or more here. A test
  measures it. The first run on an emulator, while fight buttons are still missing from its profile, is not slowed down.
- Logging in and walking to the stage page run at full speed.
- Do not add anything to this repository that makes the fights faster than the slowdown allows.

## Messages

`ui/messages/en.json` and `vi.json` hold every sentence, for the window and for Python. The bot logs
`Message(code, values)` and raises `Problem(code, **values)`; the log file keeps the code, and whoever shows it picks the
language. Add a sentence to both files. `tests/test_messages.py` compares the two files and the codes in the source.
`log.play` is the line the window counts fights from, so an engine must log it too:
`Message("log.play", {"screen": ..., "fights": ..., "losses": ...})`.

## Daily chores

`little_generals/daily.py` finds buttons by reading text; it uses no learned pictures. There are two kinds of switch:

- A `Chore` is a path of `Tap`s from the menu or the city. A `Tap` names the text to press, or a point measured from the
  `top` or `bottom` of a 720-wide frame for a button without text. `when` is text that must be on the screen first.
- An `Errand` is a row of the daily page: the words of the row and the buttons to press.

`little_generals/turns.py` holds the price of each turn for the switches with a count. An entry in `OFFERS` reads the turn,
the turns left and the button from the screen. Return no offer when the price read differs from the table, and never press
again before the turns left went down: some buttons spend without asking.

A voyage has no text for its colour. The hours do say it: `VOYAGES` maps 4, 6, 8, 12 and 16 hours to green, blue, purple,
orange and red. Never press the voyage button "Tang toc", which spends.

The reader drops accented letters ("Xac nhn"), so compare with `matching` and `holds`, never with `==`. A new
switch also needs its texts in `ui/messages`, its name in `ERRANDS` of `ui/src/lib/bridge.ts` and in the default of
`Settings.errands`.

## Engines

`little_generals/engine.py` looks for an installed Python package with an entry point in the group
`little_generals.engine`. The entry point is called with the `Climber` and returns an object with the same `device`,
`sight`, `log_in()` and `climb(until, fight, max_fights, mode)`. Without such a package, or when it fails to start, the
built-in `Climber` plays. Changing those four names, `Result` or its `ended` values breaks the engines.

| `ended` | Meaning |
| --- | --- |
| `finished` | nothing is left to fight |
| `locked` | the stage page is there but the fight does not start |
| `ready` | the stage page is there and `fight` was false |
| `limit` | `max_fights` was reached |
| `time is up` | `until` passed |
| `lost` | the screen stayed unknown; the worker restarts the game |

Packaged builds find no engines, so the files on the Releases page always use the built-in one.

## Uninstalling

`little_generals/uninstall.py` deletes files by name. A new file in the data folder must be added to `MOVED` in
`settings.py` or `DATA` in `uninstall.py`, or it stays behind. The Windows uninstaller calls the `clean` command. A daily
start that belongs to a source copy is left alone.

`packaging/Vietnamese.isl` is Inno Setup's own unofficial translation; do not edit it. The version is in
`pyproject.toml` and `control.py`.

## Checks

Run the commands under "Work on it" in `README.md`. A push to `main` runs the same checks in CI. A commit that gets a
release tag must not have `[skip ci]` in its message.
