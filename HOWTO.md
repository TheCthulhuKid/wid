# How to use wid

wid is a dice roller and tracker for **We're in Danger**.

## Start

1. Choose a **Genre kit** (top left in the terminal, top right in the browser). Core WiD is the
   default.
2. Give each attribute a different rank (1, 2 or 3) in the **Character** tab.
3. Press **Start game**. The ranks are locked until you change kit or start a new character.
4. Press **Roll** beside an attribute. The result appears on the right.

**Load session** (next to Start game) opens a saved session instead. **Ctrl+Q** quits, asking
first if anything is unsaved.

## Rolling

Set the options under the attributes, then press **Roll**:

- **Scared**: pick 0 to 3.
- **Assisted**: tick it when the roll is assisted.
- **Expertise**: tick it to include your expertise in the next roll.

**Assisted**, **Expertise** and a Heckboy power apply to one roll: they untick themselves
afterwards, so tick them again when they apply to the next one. **Scared** stays as you set it.

The line under the options shows the size of the pool (for example `Pool: 4d6`). The result
lists every die as *hit*, *miss* or *fumble* (green, yellow, red) with the totals below.

**Ctrl+R** rolls again with the last attribute you used, from anywhere in the program.

**Roll 1d6** (beside **Show log**) rolls a single die outside a test, for anything the game asks
you to roll, and writes the result to the history.

**Show log** shows the history. In the browser it is the History list. At the top are the dice
so far, counted as first rolled: how many tests, their hits, misses and fumbles, and how often
each pool size came up. Rerolls and bonuses don't count, so no die is counted twice.

**Copy result** (under the result) copies the attribute, each die and the totals as plain text,
ready to paste into a chat. In the terminal it goes through the terminal's clipboard, which most
terminals pass on (macOS Terminal does not).

**Undo** (under the result) takes back your last change to the sheet; press it again for the
one before, up to 10. The history keeps what happened and notes each undo. Rolling again after
undoing a roll gives new dice, not the same ones. Names you typed since stay, and undoing a roll
brings back the options it cleared. Loading a game, a new character or a new kit starts with
nothing to undo.

## Items and expertise

Type a name for each item under **Items** (**Appropriate Item** and **Inappropriate Item**).
Second Contact has no items: Tech replaces them, so the section is called **Tech** there and holds
your Tech slots instead (below). **Apply to die** works the same way for Tech.
After a roll:

1. Choose a die in **Apply to die**.
2. Press **+1 value** beside the item you are using.

Each item adds +1 to a single die, once per roll; its button greys out until your next roll. Use
the other item on the same die or another. **Undo** takes back the last bonus and frees it
again. For expertise, name it and press **+1 hit** (or tick **Expertise** before rolling). Buttons
stay greyed out until the name is filled in and there is a roll to change.

## Genre kits

Every kit has the same screen. Each adds at most one thing:

| Kit | Attributes | Extra control |
|---|---|---|
| **Core WiD** | Athleticism, Composure, Reasoning | None |
| **Heckboy** | Aberrance, Ferocity, Savvy | Two powers (below) |
| **Second Contact** | Science, Culture, Muscle | **Tech** slots instead of **Items** (below) |
| **Oldheart** | Depravity, Hospitality, Fitness | Rerolls, Corruption and manifestations (below) |
| **Ball Season** | Propriety, Stoutness, Yearning | A **Standing** track (below) |
| **This Isn't Happening** | Instincts, Endurance, Charity | **Resources**, a crafted item (below) |

**Powers (Heckboy).** Every Heckboy has a **Reliable power** (+1 die, +1 strain) and an
**Erratic power** (+2 dice, +2 strain). Type each power's name in its box. Tick **Use** beside one
before rolling to use it: the pool grows and the strain is added to the tracker for you. Only one
power can be used per roll, and **Use** unticks itself after the roll. Once Defeat is marked,
a power can no longer be used. After a Danger is
overcome, choose its difficulty in **Danger** and press **Recover**: the strain Heckboy gives
back for that difficulty is cleared from the tracker, and the history notes it. **Second Wind**
beside **Take 1 wound** clears 2 of your newest strain, once per character; wounds, and strain
before a marked wound, stay marked.

**Tech (Second Contact).** You get one Tech slot for each rank of Muscle as soon as the game starts.
A slot stays empty until you use it, and each one starts at Science + Culture. Tech is used after
rolling, like an item:

1. Type a name in an empty slot (or use a slot you named before).
2. Choose a die in **Apply to die** and press **Use** on that piece.

The die gets the piece's strength, and the piece loses 1 for next time. You can use several pieces
on one test, each once. At 0 a piece is depleted and its buttons grey out. **Undo** takes a use
back and returns the strength. To stop a Danger's extermination, press **Sacrifice** on a named
piece that still works: its strength drops to 0 and the history notes it. At the start of each
scenario, press **New scenario** to empty every slot again. **Undo** takes either back too.

**Standing (Ball Season).** A five-dot track: **Esteemed** on the left, **Scandalous** on the
right, and **Reputable** for the three dots in between. You start on the centre dot. Click a dot,
or click the track and press ← and →, to move. Standing never changes your dice, but it can
change how many hits a test needs: when a test involves standing, choose the other side's tier
in **Target standing** before rolling, and the pool line and the result say how many more hits
the test needs to pass, one for each tier between you. Like **Assisted**, it applies to one
roll and clears itself afterwards.

**Corruption (Oldheart).** Tick dice in the result, then press **Reroll selected**: each rerolled
die costs 1 Corruption. For Corruption from anything else, such as a Danger, choose how much in
the box beside **Gain Corruption** and press it; for strain you chose to avoid on a task, choose
the strain avoided and press **Avoid strain** instead, and the history says so. Corruption never
goes down during a scenario. Every gain makes a manifestation check for you: one die per point
just gained, and a total at or under your new Corruption means a manifestation. The dice and the
outcome go to the history. Name each manifestation in its box. Use **Add manifestation** for one
from elsewhere (such as delivering an undesirable quarry) and **Remove manifestation** to undo a
mistake. Each manifestation adds 1d6 to Depravity tests and takes 1d6 from Hospitality tests, as
the pool line shows; a test always rolls at least 1d6. At the third manifestation the character
succumbs and becomes a Brute Danger for the GM.

Once per scenario, a character with a manifestation can recover a wound. Press **Recover wound**
to unmark your newest wound. The strain before it stays marked. **Wound recovered** is ticked
then, so untick it when a new scenario starts.

**Resources (This Isn't Happening).** Your pool starts at your Charity rank when the game starts
and stays between 1 and 6. Press **−** or **+** when a task taxes it, a Danger depletes it, or
you spend extra hits on it (after a roll with extra hits, the result panel reminds you). At 6,
press **Spend 6 Resources** and choose one effect; the pool then resets to your Charity rank:

- **+1d6 on the next test** (to confront a Danger or defend against it): the pool line shows the
  extra die until your next roll.
- **Automatically pass** an obstacle that does not involve a Danger: noted in the history.
- **Craft an item**: unlocks the **Crafted Item** line under **Items**, your third item. Name it
  and use it like the others. Press **Lose** if it is lost; that frees the slot to craft again.
- **Recover 1d6 strain**: rolls the die and unmarks that much of your newest strain. Wounds,
  and strain before a marked wound, stay marked. With no strain to clear it is refused, and
  the Resources stay.

After a Danger is overcome, choose its difficulty in **Danger** and press **Recover** to take
the Resources the kit gives for it instead of healing; a full pool keeps what does not fit.

During a confrontation, choose **Resources to spend**, then press **Build barricade** (it
costs your Endurance rank for strength 1, and each Resource beyond that adds 1) or press
**Strengthen barricade** (each Resource adds 1). The history notes the strength; the GM keeps
the barricade itself. The pool never drops below 1, so a build it cannot pay is refused.
**Sacrifice** beside a named item gives it up for 3 Resources; a crafted item frees its slot,
as **Lose** does.

**Changing kit.** A kit lasts the whole game, so picking another kit in **Genre kit** starts a
new game: the character, names, strain, history, notes, session name and file path are all
cleared. You are asked first if there is anything unsaved. Set the ranks and press
**Start game**.

## Strain tracker

Three rows of boxes: strain, strain, strain, then a wound (the last row ends in Defeat).

- **Take 1 strain** fills the next box. **Take 1 wound** fills every box up to and including
  the next wound (Defeat after the second). You can also click boxes yourself.
- A wound can only be ticked after every box before it is ticked.
- While a wound is ticked, the boxes before it stay ticked. Clear the latest wound first.
- Boxes that cannot change are greyed out; hover over one to see why.
- Type a name beside each wound.

The title counts what is marked (`Strain tracker: 3 strain, 1 wound`), even when the tracker is
folded away. A wound is not counted as strain.

## Character, notes and saving

**Character** tab: your name, looks and nature, plus the attributes.

**Session** tab: the session name, your notes, and the file path.

- Notes accept Markdown. **Preview** shows it formatted and **Edit** takes you back.
- **Save session**: enter a session name and a file path, then press the button. You are asked
  before an existing file is replaced.
- **Load session**: press it and a box asks for the path; it starts with the one from the Session
  tab. You are asked first if you would lose anything unsaved.
- **Export history**: writes a Markdown file you can read or share: your character, a summary of
  the sheet (ranks, strain, named items and powers, and your kit's Tech, Corruption, Standing or
  Resources), your notes, then all the rolls and every change to strain, Standing and Resources,
  and the dice statistics. The suggested name is your save file's name ending in `.md`.
- **New character**: clears the sheet for a new character in the same kit (after a character
  dies, for example): name, looks, nature, ranks, item and expertise names, strain, Scared and the
  current roll. The history, notes, session name and file path stay. You are asked first if
  there is anything to lose. Set the ranks again and press **Start game**.

A save includes everything on screen: kit, ranks, options, items, Tech, strain, Corruption,
notes, character details and the history.

To open a save as wid starts, name it: `wid game.json`, or `wid --web game.json` for the
browser. On Windows you can also right-click a save, choose **Open with** and pick `wid.exe`.
If the file cannot be opened, wid starts an empty game and says why.

While a game has unsaved changes, wid also keeps a recovery copy of it beside its settings,
including what you type, a few seconds after you stop. If
wid closes without a save (a crash, or a closed window), the next start asks whether to
**Restore** that game or **Start fresh** (**Keep the opened game** if you named a save to open).
A restored game still needs saving. **Start fresh**
keeps the copy until the new game has something to lose, and quitting with Ctrl+Q after saying
you will lose your changes removes it. Two games running at once share the one copy, so it
holds whichever changed last.

## GM mode

Running the game rather than playing a character? Start wid with `wid --gm` (from a release
download, `.\wid.exe --gm` on Windows or `./wid --gm` on Linux and macOS). The screen has no
character sheet: the **Scenario** tab holds your prep, the **Scene** tab the Dangers you are
running, and the right side rolls for them. Opening a GM save (`wid scene.json`) starts this
mode by itself.

**Scenario** tab, the scenario sheet:

- **Title**, **Author**, **Themes**, **Pitch** and **Cast**.
- **Scene starters**, **NPCs**, **Waypoints** and **Obstacles**, six entries each, and the
  **Incitement** table, each folded until you open it.
- The scenario's Dangers, up to six. Fill in the row at the bottom and press
  **Add scenario Danger**; each one then has its summary, name, **Class**, **Difficulty**, a
  description and notes, and **Remove**.
- **Clear scenario** empties the sheet, and **Undo** brings it back. What you type is never
  logged and stays when you undo.
- **Scenario file**, at the top, names a Markdown file. **Import scenario** replaces the
  scenario with the one in the file (**Undo** brings the old one back); a file of several
  scenarios asks which. **Export scenario** writes the scenario there, with wid's hits,
  threshold and loadout table for each Danger, and asks before replacing a file.

A scenario file looks like this. Each `# Title` starts a scenario, and each `### Name` with
its *Difficulty Class* line is a Danger; the description follows its table, and **Notes:**
holds your prep notes. A loadout table is optional, but one that differs from wid's is refused.
A **Tasks** section is skipped, as wid works out task strain itself. A line you typed that the
file would read as its own, such as `**Word**` alone, `---`, a `| table |` row or a `# Title`, is
exported after a `\`, and importing takes the `\` off.

```markdown
# The Night Ferry

*By A. Writer*

**Pitch:** The last ferry of the night never reaches the other shore.

**Waypoints**
- The car deck
- The bridge

**Incitement**
| d6 | |
|----|---|
| 1–2 | The fog thickens |
| 3–4 | The engines stop |
| 5–6 | A new **Danger** comes aboard |

### Colossus
*Heavy Brute*

It wades up from the hold.

**Notes:** Starts below deck.
```

**Scene** tab:

- **PCs**: how many player characters are in the scene (1 to 8). The Dangers' thresholds follow.
- Once the scenario has a Danger, choose it in **Scenario Danger** and press **Start scene**: the
  scene starts with that Danger alone, and its description and notes show under the loadout
  table. A new scene starts only once the last one has ended, and **Scenario Danger** then
  offers the next Danger in the scenario (the first again after the last).
- **End scene** is enabled once the scene is overcome, and **They're dead. They're all dead!**
  while it is not. Either one writes the scene and its notes to the history and empties it;
  **Undo** brings it back.
- **Roll on** a scenario list or the **Incitement** table, then press **Roll**: the history
  names the entry the die lands on.
- **Scene notes** are kept with the scene and go to the history when it ends.
- To add a Danger, type a name (optional), choose its **Class** and **Difficulty** and press
  **Add Danger**. The four base classes are always offered; each kit adds its own class.
  Each Danger is listed with its threshold and the hits a PC needs to pass; type its name in
  the box beneath, or press **Remove** to take it out of the scene. A scene holds up to four.
- With two or more Dangers, **Acting Danger** chooses whose loadout the activations roll on:
  **Strongest**, or any one of them. Hits to pass stay the strongest's.
- The line under the Dangers is the scene: the combined threshold, what has been committed
  and the hits to pass of the strongest Danger.
- **Danger reference**, folded at the bottom of the tab, shows what each choice gives: each
  class's abilities on dice 4 and 5, and each difficulty's hits to pass, threshold for the
  current **PCs** and ability on die 6.
- Choose an **Amount**, then press **Commit hits** to progress the threshold, or press
  **Raise threshold** when a Danger's ability raises it. Committed hits never go past the
  threshold.
- Tick **Dangers fight each other** when the Dangers are hostile to one another; at the end
  of a round, **Dangers clash** rolls 1d6 and commits it.
- For a task the PCs undertake, choose its complexity in **Task** and press **Task strain**:
  the strain total for the PCs to share, worked out from **PCs**, goes to the history. In Ball
  Season, **PCs of another standing** adds 1 strain for each PC whose standing differs from the
  task's.

Three kits add a tracker to the scene, shown in that kit only, saved with the scene and taken
back by **Undo**:

- **Ball Season**: a Danger has a **Standing** (Esteemed, Reputable or Scandalous), chosen
  when it is added. Its summary and each activation name it.
- **This Isn't Happening**: the PCs' barricade, from none to 6. **Barricade +1** and
  **Barricade −1** move it as the book says, and the scene line shows it while it stands.
- **Oldheart**: the revelations track. **Hits spent** advances it by the **Amount**, and
  **Task done** by the **Task**'s complexity; the line above says how far the PCs are and how
  many revelations they have reached. **Revelations** sets how many there are to find.

Changing kit with **Keep scene** drops the trackers the new kit lacks along with its Dangers.

On the right, **Activate Danger** (or **Ctrl+R**) rolls 3d6 and shows which ability the Danger
uses, who it targets and the attribute the targets defend with, in the words of the current
kit. The table below it is the acting Danger's loadout, one row per die, with its name above.
**Roll 1d6** rolls a single die, and **Undo** takes back the last change to the scene (not an
activation).

The **Session** tab, **Save session**, **Load session**, **Export history**, the history log,
the theme and the command palette work as in the player's mode. A GM save is its own kind of
file: the player's mode refuses it, and this mode refuses a player's save, each saying which
way to start wid. The recovery copy is separate too, so a GM and a player on one computer
never overwrite each other's.

**Changing kit** asks what to do with the scene when there is anything unsaved: **Save first**
saves and then changes kit, **Keep scene** keeps the Dangers, history and notes (a Danger of a
class the new kit lacks is dropped and named; **Undo** brings it back), **Start new** clears
everything, and **Cancel** keeps the current kit. The player's mode offers **Save first** too,
beside **Start new game** and **Keep current game**.

Keys: **A** opens the Scenario tab, **E** the Scene tab and **S** the Session tab; **Ctrl+R** activates the Danger. The
other keys are the ones below, except **C**, **T** and **I**, which belong to the character
sheet.

**In the browser**, `wid --web --gm` serves the GM page instead of the character sheet, with
the same controls. The scene is a section on the left (on a phone, first), with the scenario
folded below it, and the activation, the loadout table, the scenario Danger's description and
notes, and the history are on the right. The
**PCs** box, **Dangers fight each other** and a scenario Danger's **Class** and **Difficulty**
send themselves as soon as they change, as the sheet's boxes do; everything else is a button.
**Ctrl+R** presses **Activate Danger**. The session block, downloads, uploads and the colours
work as on the sheet, and a player's save uploaded here is refused the same way. Instead of the
**Scenario file** box, the scenario section has **Upload a scenario**, which asks which one when
the file holds several, and **Download scenario**.

## Play in the browser

Prefer a web browser to the terminal? Start wid with `wid --web` (from a release download,
`.\wid.exe --web` on Windows or `./wid --web` on Linux and macOS, in the program's folder). Your
browser opens the sheet by itself. The window you started it from shows the address and must stay
open while you play; press **Ctrl+C** there to stop. Only this computer can reach the game.

The browser sheet has the same game controls as the terminal, with these differences:

- **Character** and **Session** are sections on one page instead of tabs, so there is no **C**
  or **S**.
- Nothing folds: the strain tracker, the items and the history are always shown, so there is no
  **T**, **I** or **Ctrl+L**. The history lists the latest 50 entries. **Export history** and
  **Download history** have them all.
- The only keys of its own are **Ctrl+R** and **Enter** in a text box, which sends what you
  typed. In **Session file**, Enter presses **Load session**. There is no **D** theme picker
  (the colours are below) and no **Ctrl+Q**: close the tab instead.
- The dice appear on the right (on a phone, straight after the options for the next test).
  **Repeat roll** or **Ctrl+R** rolls the last attribute again.
- The **Session** block has two groups of files. **Your browser** has **Download save**,
  **Upload a save** and **Download history**, which need no path. Upload asks first if you would
  lose anything unsaved.
- **Files wid saves itself** has the **Session file** box, for **Save session** and **Load
  session**, and the **History file** box, for **Export history**. Type a path on the computer
  running wid.
- **Preview** is a tick box above the notes: tick it to see them formatted, untick it to edit.
- **Roll 1d6** sits beside **Repeat roll**.
- At 6 Resources, choose an effect in **Spend 6 Resources on** and press **Spend**.
- When something would be replaced or lost, a small box asks first, as in the terminal.
  Closing or reloading the page with unsaved changes asks too.
- The colours follow your browser's light or dark setting. **Colours** in the title band switches
  between Auto (your browser's setting), Light and Dark, and the browser remembers your choice.
  The highlights take the genre kit's colour, as in the terminal's "danger" theme.

Games saved in the browser open in the terminal, and the other way round. The address wid
prints works once, in the browser that opens it first. To play in another browser, or after
closing the browser, stop wid and start it again. It offers back a game you hadn't saved.

## Keys

| Key | What it does |
|---|---|
| **Ctrl+R** | Roll again with the last attribute |
| **C** / **S** | Open the Character / Session tab, then Tab or the arrow keys to move in |
| **T** / **I** | Fold or unfold the strain tracker / the items (Tech in Second Contact) |
| **D** | Pick a colour theme, which is remembered (the default, "danger", takes the kit's colour) |
| **Ctrl+L** | Show or hide the history log |
| **Ctrl+P** | Search the commands: Save session, Load session, Undo and more (not over a dialog) |
| **Tab** / **Shift+Tab** | Move between controls |
| **Ctrl+Q** | Quit (asks first if anything is unsaved) |

The letter keys work when you are not typing in a text box. The bar at the bottom shows the
keys that work at that moment.

## Tips

- On Windows, Windows Terminal gives the best colours.
- A small terminal (80 by 24) works; the strain tracker and items start folded, so press **T** or
  **I** to open them.
- Your theme, last tab and folded sections are remembered between runs.
- `wid --self-test` checks the program, the browser version and the GM mode included, and
  reports which part failed, if any.
