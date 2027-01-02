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

- `little_generals/pace.py` holds the slowdown. It applies to the sea fights only and must stay at 5% or more here. A test
  measures it. It counts on the first run too: otherwise deleting one learned button would switch it off.
- Logging in, walking to the stage page, the hero challenge, the towers and the daily chores run at full speed.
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

What the real pages do:

- "Nhan vao cho trong de dong" is on every open panel, not only on rewards. Press the wanted button first, and close only
  when `rewarded` is true or nothing wanted is on the page.
- Names under buildings and side icons do not take a tap. Set `lift=ICON` to press the picture above the name.
- The city also shows "Phuc loi" and "Nhiem vu", and its bottom left button sits where the back button is on other pages.
  Start a path with `_open_city`, never with a blind press on the back button.
- The quick sweep icon costs once the count no longer reads "Can quet (n/m lan)". `sweeps_left` guards it.
- The recruit result closes only with "Xac nhan"; the button beside it recruits again for a price.

- "Nhan" and "Da nhan" are 80% alike. Use `unless` where the taken gift proves the chore is done, and `never` where the
  words "Da nhan" also label something else.
- A list still glides after a swipe. With `scroll=True` a tap waits until the name rests in the same place twice.
- Only some Faction Towers are open on a weekday. `_open_training` tries each one.
- Chores with the same `via` share a page. The bot goes back to that page instead of the city, so keep them side by side in
  `CHORES`. The page is known by a whole label: "Thuong ngay" contains something close to "PB Ngay".
- A chore with `uses` presses a button while the line beside it still counts free turns. River chests cost 50 after that.

The worker writes `daily.json` after each chore. When a scheduled race finds the lock held by the daily chores,
`clear_way` stops them, and `resume_daily` goes on with what was left. Every chore must therefore be safe to start again.

`little_generals/turns.py` holds the price of each turn for the switches with a count. An entry in `OFFERS` reads the turn,
the turns left and the button from the screen. Return no offer when the price read differs from the table, and never press
again before the turns left went down: some buttons spend without asking.

A voyage has no text for its colour. The hours do say it: `VOYAGES` maps 4, 6, 8, 12 and 16 hours to green, blue, purple,
orange and red. Never press the voyage button "Tang toc", which spends.
The refresh button takes a free turn, then a ticket, then 30 Bao Ngoc. The game asks about the Bao Ngoc only once per login,
so `_refresh_button` reads the ticket count at the top and the price beside the button. After a refresh the list is sorted
best first.

The reader drops accented letters ("Xac nhn"), so compare with `matching` and `holds`, never with `==`. A new
switch also needs its texts in `ui/messages`, its name in `ERRANDS` of `ui/src/lib/bridge.ts` and in the default of
`Settings.errands`.

## Towers

`little_generals/towers.py` climbs with the walking code of `daily.Runner`. It reads the lower part of the screen first, where
the next-stage and line-up buttons are, because that takes a third of the time of the whole screen.

- A floor is only known to be the last one because the challenge button does nothing: `REFUSED` presses end the place.
- "Nhan thuong" on the win page and "Nang Tuong" on the loss page are 80% alike. Keep `LOSS` to words that the win page lacks.
- After a loss the main stages end in the city, the towers on their own page. `_visit` walks back to both.
- The progress file is written after every fight, so that a race can still stop a climb that began the day before.

`Runner._checked` stops with `problem.logged_in_elsewhere` once the bot is in the game. Do not log in again there: it would
throw the player out.

## Hero challenge

The menu bar stays on the screen during a hero fight. A tap below y 1165 of the 720-wide frame leaves the fight, so
`climb.py` presses `ABOVE_MENU` and `SAFE`, and waits `GATE_HOLD` after the line-up because the challenge button flashes
once more before the fight starts.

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

## Updating

`little_generals/update.py` reads the GitHub releases, pre-releases included, and picks the highest `vX.Y.Z` that has the
package for this system. The player decides: never download or install without a press on Update. A package is installed
only when its SHA-256 equals the `digest` GitHub lists. The file names in `PACKAGES` are the ones CI uploads; renaming them
cuts installed apps off from updates. `/REOPEN` is this project's own installer switch, read in `installer.iss`.
A source copy never looks for updates.

## Uninstalling

`little_generals/uninstall.py` deletes files by name. A new file in the data folder must be added to `MOVED` in
`settings.py` or `DATA` in `uninstall.py`, or it stays behind. The Windows uninstaller calls the `clean` command. A daily
start that belongs to a source copy is left alone.

`packaging/Vietnamese.isl` is Inno Setup's own unofficial translation; do not edit it. The version is in
`pyproject.toml` and `control.py`.

## Checks

Run the commands under "Work on it" in `README.md`. A push to `main` runs the same checks in CI. A commit that gets a
release tag must not have `[skip ci]` in its message.
