# WiD Dice Roller

An unofficial dice roller for **[We're in Danger](https://thelollygaggers.com/were-in-danger/)**.
It rolls your tests and tracks strain and wounds. It saves your game, so you can pick it up next
session.

## How to use it

Start with the [how-to](HOWTO.md). It covers everything from your first roll to saving a game.

wid opens in your browser, and nothing leaves your computer. `wid --no-web` runs it in a
terminal instead.

For the Game Master, the GM's page works out a Danger's threshold and loadout from its class and
difficulty. **Switch to the GM** on the character sheet opens it, and `wid --gm` starts there.
`wid --no-web --gm` does the same in a terminal, where **G** switches between the player's
screen and the GM's.

## Get it (Windows)

1. Download `wid-<version>-windows-x86_64.zip` from the Releases page.
2. Unzip it anywhere.
3. Open the folder and double-click `wid.exe`. Your browser opens the character sheet. A console
   window opens too. That window is the game, so leave it open while you play and close it to
   stop. To play in a terminal instead, run `.\wid.exe --no-web` in that folder, best in
   **Windows Terminal**.
4. To open a saved session straight away, run `.\wid.exe game.json`, or right-click the save,
   choose **Open with** and pick `wid.exe`.

Windows may say "Windows protected your PC", because the program is not code-signed. Choose
**More info**, then **Run anyway**. To check the download, compare
`Get-FileHash <zip> -Algorithm SHA256` with the `.sha256` file that comes with it.

Your theme and layout are remembered in `%APPDATA%\wid\settings.json`. Games are saved only
when you press **Save session**, to the file you choose. Until then wid keeps a recovery copy
beside the settings, and offers it back if wid closed without a save.

## Get it (Linux and macOS)

1. Download `wid-<version>-linux-x86_64.tar.gz` or `wid-<version>-macos-arm64.tar.gz` (Apple
   silicon) from the Releases page.
2. Unpack it with `tar -xzf <file>` and run `./wid` in the new folder from a terminal. Your
   browser opens the character sheet. Keep the terminal open while you play, and press Ctrl+C
   in it to stop. `./wid --no-web` plays in the terminal instead. `./wid game.json` opens a
   saved session straight away.

macOS blocks the program the first time because it is not signed by Apple: run
`xattr -d com.apple.quarantine wid` in the folder, or choose **Open Anyway** under System
Settings > Privacy & Security. The Linux build needs glibc 2.35 or newer (Ubuntu 22.04 and
later). Settings are kept in `~/.config/wid/settings.json`. The `README.txt` in the download
explains checking the `.sha256` file.

## For developers

[DEVELOPING.md](DEVELOPING.md) covers running from Python, the rules for a change, and building
a release.

[CHANGELOG.md](CHANGELOG.md) lists what changed in each release.
