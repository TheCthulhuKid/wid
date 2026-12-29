# Developing wid

Installing from source, running the tests, the rules for a change, building releases, and the
files the program writes. For using the program, see [HOWTO.md](HOWTO.md).

## Install from source

Requires Python 3.13+ and [uv](https://docs.astral.sh/uv/). From this directory:

```sh
uv tool install .
wid
```

`wid --version` shows the installed version. It comes from the latest git tag: `v0.2.0`
gives `0.2.0`, and commits after a tag give a dev version such as `0.2.1.dev3+gabc1234`
(with a date added while there are uncommitted changes). Nobody edits a version by hand.
If your shell cannot find `wid`, run `uv tool update-shell` and restart it. The installed
command is a separate copy of the checkout: after updating, rebuild it with
`uv tool install --force --reinstall .` (`--reinstall` avoids a cached build; add `--offline`
when everything is cached).

## Develop

```sh
uv sync --locked --group dev
uv run wid                 # the browser version: 127.0.0.1:8765 or a free port
uv run wid --no-web        # the terminal version; or .venv/bin/python -m wid --no-web
uv run pytest              # a worker per core: about 20 s on 16 cores, 3 s with -m "not ui"
uv run ruff check .
uv run ruff format --check .
uv run mypy                # checks wid/, as set in pyproject.toml
```

Tests run offline and headless (Textual's test runner). UI tests start the app with `run_app`
and click through `click` and `reveal` in `tests/helpers.py`, which wait until a widget has
settled on screen. Every test that starts the app carries the `ui` marker (`pytestmark` for a
whole module, `@pytest.mark.ui` otherwise), so mark a new one too. Shared helpers live in
`tests/helpers.py`, never in another test module. Shared fixtures are in `tests/conftest.py`;
save tests use `tmp_path`, and an autouse fixture points `XDG_CONFIG_HOME` at a temporary
directory so no test touches your real settings.

## Making a change

Run the checks above before you commit. CI runs the same ones.

### Code

- Python 3.13, lines up to 110, the Ruff rules in `pyproject.toml`, and mypy on `wid/`. Public
  functions have type hints.
- The rules live in `rolls.py` and `dangers.py`. The state and its wording live in
  `base_game.py`, `game.py` and `gm.py`. The terminal and the browser only read input and show
  the result.
- Dice and files are passed in, so the rules can be tested without them.
- A run of `if`s or `elif`s asking the same question becomes a lookup table, or guard clauses
  that return early.
- Refuse a bad state with a specific exception. Don't catch everything or quietly fall back.
- Reuse a helper rather than copying it.
- Comments say why, not what. Docstrings go on modules, classes and functions only.

### Tests

- A test earns its place when a break would spoil a session at the table: wrong dice or numbers,
  a lost save, a screen that won't start. wid is played among friends, so a small gap is fine.
  How things look is checked by hand before a release.
- One short test per behaviour, named for it, such as `test_undo_keeps_the_names_typed_since`.
- Test the usual path. Leave out a refusal of something no screen offers.
- Never assert on wording: not on a message, a history line or a formatted line. Assert on the
  exception's type, the state or a number. A name the player typed is data and fine.
- Prefer a domain test. A screen test shows that a button reaches the game, or that a file or a
  game can't be lost by a misclick.
- A bug fix comes with an assertion that fails without the fix.
- Every test must be able to fail. No `is not None`, and nothing that repeats the code.
- Keep tests fewer and shorter than the code they cover. Coverage is not measured.
- Tests use made-up data and never go online.

### Docs and history

- When behaviour changes, update README.md, HOWTO.md or this file. `tests/test_howto.py` fails
  when HOWTO.md names a label the screens no longer have.
- A change a player would notice adds a line under **Unreleased** in
  [CHANGELOG.md](CHANGELOG.md), in the same change. Use the program's words, in short
  sentences.
- Commit messages use Conventional Commits: `feat:`, `fix:`, `refactor:`, `test:`, `docs:` or
  `chore:`, then a short lowercase summary.

## Release builds

The releases are built with PyInstaller, which lives in its own dependency group
(`uv sync --locked --group dev --group release`; a plain `--group dev` sync removes it).
Each system builds its own release; PyInstaller cannot cross-compile. On Windows:

```powershell
powershell -ExecutionPolicy Bypass -File release\build_release.ps1 -Smoke
```

It installs the pinned environment, builds, runs `wid.exe --self-test` (which also serves the
character sheet and the GM page once each through uvicorn, proving its by-name imports,
templates and static files were bundled, and activates a Danger on the GM screen), and (with
`-Smoke`) presses real keys in a Windows pseudo console, then writes the zip and its checksum
to `dist\`. The smoke test starts `wid.exe --no-web` and drives the player's screen only; the
GM mode is covered by the self-test.
Add `-Python 3.13` to choose the interpreter.

On Linux or macOS:

```sh
release/build_release.sh [3.13]
```

It builds a single-file program, runs `wid --version` and `wid --self-test`, then writes
`wid-<version>-<linux|macos>-<arch>.tar.gz` (the program, `README-unix.txt` as `README.txt`,
and `HOWTO.md`) and its checksum to `dist/`. A tar keeps the executable bit. There is no
pseudo-console smoke test on these systems. Like the Windows script, it syncs the project
environment without the dev group, so run `uv sync --locked --group dev` afterwards, or set
`UV_PROJECT_ENVIRONMENT` to build in a separate environment.

GitHub Actions:

- `.github/workflows/ci.yml` runs on every push and pull request. On Linux it runs the tests
  (8 workers, then `wid --self-test`) and the quality checks (`ruff check`,
  `ruff format --check` and `mypy`). On Windows it runs the tests without the screens
  (`-m "not ui"`).
- Both workflows pin each action to a commit, with its version in a comment.
- `.github/workflows/release.yml` builds and smoke-tests the Windows zip, and builds and
  self-tests the Linux x86_64 (on Ubuntu 22.04, for the widest glibc support) and macOS arm64
  archives, on every pull request and every push to `main`, uploading each as a build artifact.
  Pushing a tag such as `v0.2.0` also attaches every archive and checksum to a draft GitHub
  release, which you publish yourself; the file names, `wid --version` and the Windows file
  properties all take their version from that tag. Without a tag, the `publish` job is skipped.

To release, rename **Unreleased** to the version and date (such as
`## [0.5.0] - 2026-11-02`), add an empty **Unreleased** above it and the compare links at the
end, then tag that commit and push the tag: `git tag v0.5.0 && git push origin v0.5.0`. The
`publish` job takes the draft release's notes from that version's section
(`release/changelog_notes.py`) and stops if there is none. Both workflows check out the full
history (`fetch-depth: 0`) so the tag is visible to `hatch-vcs`.

## Project structure

```text
wid/
├── __init__.py         # Lightweight package marker
├── __main__.py         # python -m wid
├── cli.py              # wid command: a save, --gm, --no-web, --port, --no-browser, --self-test, --version
├── profiles.py         # Genre metadata and attributes
├── rolls.py            # Validated rules, scoring, and resource transitions
├── dangers.py          # The GM's Dangers: loadouts, a scene's threshold and activation
├── scenario.py         # A scenario sheet: its fields, lists, incitement and Dangers
├── scenario_sheet.py   # A scenario sheet in Markdown, read and written for import and export
├── formatting.py       # Plain-text renderings: dice, pools, statuses, history lines
├── gm_formatting.py    # Plain-text renderings of the GM's game: the scene, Dangers, the scenario
├── base_game.py        # What both roles share: history, save, load, export, undo, recovery
├── game.py             # The player's game: the character sheet and its actions
├── gm.py               # The GM's game: the kit, the scene and an action for each control
├── export.py           # Markdown export: the sheet, the notes and the action history
├── history.py          # Structured action history entries, their text, and dice statistics
├── sessions.py         # The versioned save format and the session file path rules
├── storage.py          # Atomic file writes for saves, exports and settings
├── selftest.py         # `wid --self-test`: the app checked headless, for release builds
├── settings.py         # Remembered preferences in a small JSON file
├── ui/
│   ├── base.py         # What both Textual screens share: theme, feedback, act, log, kit question,
│   │                   # and the save, load, export, quit and recovery dialogs
│   ├── app.py          # The player's screen: shows the sheet, passes actions to the game
│   ├── gm_app.py       # The GM's screen: the scene and the activations
│   ├── switch.py       # One run, both screens: starts an app and hands over when it asks to switch
│   ├── widgets.py      # Character, options, session, result and scene widgets
│   ├── dialogs.py      # Questions with any number of answers, and the path prompts
│   ├── outcomes.py     # Hit, miss, and fumble colours that stay readable in any theme
│   ├── themes.py       # The default danger theme: cream paper, lavender fields, kit highlights
│   └── roller.tcss     # Bundled interface styles
└── web/
    ├── server.py       # The browser version: listens on 127.0.0.1 only, opens the browser with a token
    ├── app.py          # FastAPI app: the page, POST /actions/<name>, downloads, safety checks
    ├── forms.py        # The posted fields copied into the game, and each page's action table
    ├── view.py         # Colours (light, dark, per kit), notes preview, each page's template context
    ├── templates/      # Jinja2 page, sheet and GM page: one form, each button posts to its action
    └── static/         # sheet.css; theme.js; sheet.js: posts the form and swaps the reply in
.github/workflows/      # ci.yml: tests, ruff, mypy; release.yml: per-system builds, draft release
release/                # PyInstaller spec, build scripts, readmes, smoke test, icon, release notes
tests/                  # Domain, persistence, headless UI, and launch tests
HOWTO.md                # How to use the program (for players)
README.md               # Short overview for players, linking to the how-to
CHANGELOG.md            # What changed in each release, for players
```

Front ends call `Game` (`wid/game.py`), which owns the session, history, roll options,
character, notes and file path, records history and words the feedback; game rules stay in
the domain models, independent of Textual. What is not the character sheet (the history, the
session name, notes and file path, Undo, saving, loading, exporting and the recovery copy) is
`BaseGame` (`wid/base_game.py`), so another mode of play only supplies its own state and save model. The terminal
screens split the same way: `BaseApp` (`wid/ui/base.py`) holds the theme and settings, the
feedback line, `act`, the history log, the kit question, the command palette and the save,
load, export and quit dialogs, and
`RollerApp` and `GmApp` (`wid/ui/gm_app.py`) compose their panels and name their buttons. Textual runs one app at a time, so `run_roles` (`wid/ui/switch.py`) starts one, and when it exits with `SWITCH` (the **G** key) starts the other with the game that role had before (`Role` in `wid/sessions.py` names the two). It also hands each app the game waiting on the other screen (`other_game`), so quitting asks about both and drops both recovery copies. The terminal app copies what the player typed into
the game before each action (`collect`), then redraws from it (`refresh_sheet`), so a second
front end only needs the same two steps; the browser version does them per request (each action
posts the whole sheet, `collect` copies it in, the action runs, the sheet comes back). The GM
page is a second `Mode` in `wid/web/app.py` (its template, action table, `collect` and context),
and `gm.html` shares the band, the session block, the history and the question dialog with
`sheet.html` through includes. One run serves both games: `serve` builds the two and
`create_app` gives each its page (`PAGES`: the player's at `/`, the GM's at `/gm`). Each page
sends its `role` in a hidden field, and the two download links carry it as `?role=`, so a
request reaches its own game with both pages open in two tabs. The band links to the other page
(`other_page`); `sheet.js` sends what was typed before following it and skips the leave warning,
as the game stays in wid. Each page offers its recovery copy on its first load only. Every web
request must come from `127.0.0.1` or `localhost`, carry the cookie set when the per-launch
address is first opened (the address works once), and, for actions, the `X-Wid-Page` header
that `sheet.js` adds (see `wid/web/app.py` for why each check is needed). The cookie is named
after the launch token, so two wid games can run at once in one browser. Every reply
sends a Content-Security-Policy that lets the page run only scripts from `/static`, so the
templates hold no inline script.
Persistence depends on the models, not the interface.
Package initializers do not import the application.

## Files the program writes

**Session files** (JSON, chosen by the player). **Save session** is explicit, never automatic,
and the terminal and the browser read and write the same files. A file holds everything on the
sheet, the options for the next roll, the current result with the dice picked from it, the notes
and the history (`SavedSession` in `wid/sessions.py`). Loading never rolls dice, charges
resources or refills Tech. The layout, the Edit/Preview choice, the undo history and the random
generator are not saved, so **Undo** has nothing to take back right after a load.

- The format is versioned (`version: 3`); files from an unknown version, a marked wound with an
  unmarked box before it, or invalid values are rejected without replacing the current game. A
  file from a newer wid says so and asks the player to update.
- A change to the save format bumps `version` on `SavedSession` and adds one function to
  `UPGRADES` in `wid/sessions.py`, keyed by the old version, that turns an old file's data into
  the new version's. Loading runs the steps in turn, so files of every earlier version still load.
- A save goes to a temporary file that is renamed into place, so a failed write never leaves a
  half-written save. A new save will not overwrite an existing file without confirmation; on
  filesystems without hard links the name is reserved first.

**GM session files** have `kind: "gm"` and their own `version: 2` (`GmSave` in
`wid/sessions.py`). They hold the session name, the kit, the scene and its notes (`Scene` in
`wid/dangers.py`), the scenario (`Scenario` in `wid/scenario.py`), the notes and the history. A
scene or scenario that holds something its kit lacks is refused. The last activation and the
scenes already ended are only in the history. The scene and the scenario each number their Dangers with a counter that is never
reused, so Undo can tell Dangers apart after one is removed. A player's file has no `kind`, and each role refuses the other's
file and says to switch to the other role. A change to the GM format bumps `GmSave.version` and
adds a step to `GM_UPGRADES`.

**Recovery copy** (JSON): `recovery.json` beside the settings, and `gm-recovery.json` for the
GM mode, so a GM and a player on one computer never overwrite each other's. While a started
game has unsaved changes, `BaseGame.keep_recovery` writes it in the save format, with the typed
session name and file path beside it. Both front ends call it after every action, and again 3
seconds after the last keystroke so typed text is kept too: the terminal from a timer in
`BaseApp`, the browser through `POST /typed`, which answers without redrawing the page. The copy
goes once nothing is unsaved, or when the player quits and agrees to lose the changes. On start,
an untouched game offers it back; **Start fresh** leaves it until the new game writes over it.
Two games running at once take turns in it. A write that fails is reported once and play goes
on.

**Settings** (JSON): the theme, the open tab, and whether the strain tracker and items are
collapsed. They live in `~/.config/wid/settings.json`, `%APPDATA%\wid\settings.json` on
Windows, or under `$XDG_CONFIG_HOME` when it is set. A missing or invalid file means defaults.

**Exported history** is a Markdown file: a title, a line with the character's name, looks and
nature, a Sheet section summing up the sheet, the Notes as written, one numbered section per
action with its dice lines in a code block, then the dice Statistics.
