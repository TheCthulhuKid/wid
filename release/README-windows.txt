wid - a dice roller for We're in Danger, in a browser or the terminal

HOW TO RUN
  1. Unzip this folder anywhere you like.
  2. Double-click wid.exe. Your browser opens the character sheet.
     A console window opens too. That window is the game, so leave it open while
     you play. Close it (or press Ctrl+C in it) to stop. Only this computer can
     reach the game.
  3. To open a saved session straight away, right-click the save, choose "Open with"
     and pick wid.exe. Or run:   .\wid.exe game.json

"WINDOWS PROTECTED YOUR PC"
  The program is not code-signed, so Windows SmartScreen may warn the first time.
  Choose "More info", then "Run anyway".

RUNNING THE GAME
  The Game Master's page, with the Dangers instead of a character:   .\wid.exe --gm

  To start it with a double-click, make a shortcut:
    1. Right-click wid.exe and choose "Create shortcut".
    2. Right-click the new shortcut, choose "Properties", and add  --gm  to the end
       of "Target", for example:   "C:\Games\wid\wid.exe" --gm
    3. Double-click the shortcut.
  A shortcut made for an older wid with  --web  still works.

PLAY IN A TERMINAL
  Open Windows Terminal or PowerShell, go to the folder and run:   .\wid.exe --no-web
  The Game Master's screen:   .\wid.exe --no-web --gm
  Windows Terminal looks best.

HOW TO USE IT
  HOWTO.md in this folder explains the screen, the genre kits, saving and the keys.

CHECK THE DOWNLOAD
  In PowerShell:  Get-FileHash .\wid-VERSION-windows-x86_64.zip -Algorithm SHA256
  The result must match the contents of the .sha256 file next to the download.

CHECK THAT IT WORKS
  .\wid.exe --version
  .\wid.exe --self-test      (runs the program, browser version included, and reports ok or FAIL)

YOUR SETTINGS
  Theme, last tab and collapsed sections are kept in %APPDATA%\wid\settings.json.
  Delete that file to start fresh. Saved sessions and exported history go where you choose.
  A game with unsaved changes is also kept in recovery.json there, and offered back if wid
  closes without a save.
