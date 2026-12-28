# How to use wid

wid is a dice roller and tracker for **We're in Danger**. It opens in your browser. To play in a
terminal instead, see [In the terminal](#in-the-terminal).

## Start

Run `wid`. From a release download, double-click `wid.exe` on Windows, or run `./wid` in the
program's folder on Linux and macOS. Your browser opens the character sheet.

The window you started wid from is the game, so leave it open while you play. Press **Ctrl+C**
in it, or close it, when you are done. Nothing outside this computer can reach the game.

1. Choose a **Genre kit**, top right. Core WiD is the default.
2. Give each attribute a different rank (1, 2 or 3) under **Character**.
3. Press **Start game**. The ranks are locked until you change kit or start a new character.
4. Press **Roll** beside an attribute. The result appears on the right. In a narrow window it
   comes straight after the options for the next test.

To carry on with a saved game, see [Saving and loading](#saving-and-loading).

**Switch to the GM**, in the title band, opens the GM's page, and **Switch to the player** there
brings you back. Both games stay open while wid runs, each with its own saves, so you can also
keep the two pages in two tabs. See [GM mode](#gm-mode).

## Rolling

Set the options under **Next test**, then press **Roll**:

- **Scared**: pick 0 to 3.
- **Assisted**: tick it when the roll is assisted.
- **Expertise**: tick it to include your expertise in the next roll.

**Assisted**, **Expertise** and a Heckboy power last for one roll and then untick themselves.
**Scared** stays where you set it.

Under the options you can see how big the pool is, as in `Pool: 4d6`. The result lists each
die as a *hit*, a *miss* or a *fumble*, coloured green, yellow or red. The totals are
underneath.

Under the result are four buttons:

- **Repeat roll** rolls the last attribute again. So does **Ctrl+R**.
- **Roll 1d6** is for anything else the game asks you to roll. It rolls one die and writes it
  to the history.
- **Undo** takes back your last change to the sheet. Keep pressing to go further back, up to
  10 changes.
- **Copy result** gives you the attribute, the dice and the totals as plain text to paste into
  a chat.

The **History** is below the buttons, newest first, and lists the latest 50 entries. Above it
is a count of your dice so far. It covers the tests, their hits, misses and fumbles, and how
often each pool size came up. Each die is counted once, as first rolled, so rerolls and bonuses
change nothing there.

Nothing you undo is removed from the history. It notes the undo instead. If you undo a roll and
roll again, you get new dice, and the options the roll cleared are back. Names you typed in the
meantime stay. There is nothing to undo after loading a game, starting a new character or
changing kit.

## Items and expertise

Type a name for each item under **Items**, the **Appropriate Item** and the
**Inappropriate Item**. After a roll:

1. Choose a die in **Apply to die**.
2. Press **+1 value** beside the item you are using.

An item adds +1 to one die, once per roll, and its button greys out until you roll again. The
other item can go on the same die or a different one. If you picked the wrong die, **Undo**
gives the item back.

Expertise works both ways round. Name it under **Next test**, then either tick **Expertise**
before you roll or press **+1 hit** afterwards.

A button stays greyed out until its name is filled in and there is a roll to change.

Second Contact has no items. The section is called **Tech** there and holds your Tech slots,
described below.

## Genre kits

Every kit has the same sheet. Each adds at most one thing:

| Kit | Attributes | Extra control |
|---|---|---|
| **Core WiD** | Athleticism, Composure, Reasoning | None |
| **Heckboy** | Aberrance, Ferocity, Savvy | Two powers |
| **Second Contact** | Science, Culture, Muscle | **Tech** slots instead of **Items** |
| **Oldheart** | Depravity, Hospitality, Fitness | Rerolls, Corruption and manifestations |
| **Ball Season** | Propriety, Stoutness, Yearning | A **Standing** track |
| **This Isn't Happening** | Instincts, Endurance, Charity | **Resources** and a crafted item |

### Changing kit

A kit lasts the whole game. Picking another one in **Genre kit** starts a new game, which
clears everything, history and notes included. You get a warning if anything is unsaved, with
**Save first** as one of its answers.

### Heckboy: powers

Every Heckboy has a **Reliable power** (+1 die, +1 strain) and an **Erratic power** (+2 dice,
+2 strain). Type each power's name in its box. Tick **Use** beside one before you roll, and wid
grows the pool and marks the strain for you. Only one power goes into a roll. **Use** unticks
itself afterwards, and no power can be used once Defeat is marked.

When a Danger is overcome, choose its difficulty in **Danger** and press **Recover**. That
clears the strain Heckboy gives back for a Danger of that difficulty.

**Second Wind**, beside **Take 1 wound**, clears 2 of your newest strain, once per character.
It cannot clear a wound, or strain from before one.

### Second Contact: Tech

You get one Tech slot for each rank of Muscle when the game starts. Each slot starts empty,
with a strength of Science + Culture. Tech is used after rolling, like an item:

1. Type a name in an empty slot, or use a slot you named before.
2. Choose a die in **Apply to die** and press **Use** on that piece.

The die gets the piece's strength. The piece then loses 1, and at 0 it is depleted and its
buttons grey out. Several pieces can go into one test, each of them once.

**Sacrifice** stops a Danger's extermination. It needs a named piece that still works, which
it drops to 0. **New scenario** empties every slot again, for when the next scenario starts.
**Undo** takes any of these back.

### Ball Season: Standing

The Standing track has five dots. **Esteemed** is the leftmost and **Scandalous** the
rightmost, with three **Reputable** dots between them. You start in the centre and click a dot
to move.

Standing never changes your dice. What it can change is how many hits a test needs. For such a
test, choose the other side's tier in **Target standing** before you roll. The pool line and
the result then tell you how many more hits it takes, one for each tier between you. The
choice lasts for one roll, like **Assisted**.

### Oldheart: Corruption

Tick the dice you want to roll again in the result, then press **Reroll selected**. Each
rerolled die costs 1 Corruption.

Rerolls are not the only source of Corruption. When a Danger gives you some, choose how much
beside **Gain Corruption** and press it. When you avoid strain on a task, choose the strain
avoided and press **Avoid strain** instead, so the history says where it came from.

Corruption never goes down during a scenario, and every gain comes with a manifestation check.
wid rolls it for you, one die per point just gained. A total at or under your new Corruption
means a manifestation. You can see the dice and the outcome in the history.

Name each manifestation in its box. If one comes from somewhere else, press
**Add manifestation**. **Remove manifestation** is there for mistakes. Each one adds 1d6 to
Depravity tests and takes 1d6 from Hospitality tests, though a test never rolls fewer than
1d6. The pool line shows the result. With a third manifestation the character succumbs and
becomes a Brute Danger for the GM.

Once per scenario, a character with a manifestation can recover a wound. Press
**Recover wound** to unmark your newest wound. The strain before it stays marked.
**Wound recovered** is ticked then, so untick it when a new scenario starts.

### This Isn't Happening: Resources

Your pool starts at your Charity rank and stays between 1 and 6. Move it yourself with **−**
and **+**, when a task taxes it or a Danger depletes it. Extra hits can go into it too, and a
line under the result reminds you when a roll has some.

A full pool can be spent. Choose an effect in **Spend 6 Resources on**, press **Spend**, and
the pool goes back to your Charity rank.

- **+1d6 on the next test**, to confront a Danger or defend against it. The pool line shows
  the extra die until you roll.
- **Automatically pass** an obstacle that does not involve a Danger. Nothing is rolled, so it
  is only written to the history.
- **Craft an item** unlocks the **Crafted Item** line under **Items**. It is your third item
  and works like the other two. If you lose it, press **Lose** and you can craft again.
- **Recover 1d6 strain** rolls the die and unmarks that much of your newest strain. It cannot
  clear a wound, or strain from before one. With no strain to clear, it is refused and you
  keep the Resources.

**Recover** works as in Heckboy, except that you get Resources instead of healing. Choose the
difficulty of the Danger you overcame in **Danger** first. The pool stops at 6.

A barricade costs Resources too. Choose how many in **Resources to spend**.
**Build barricade** takes your Endurance rank for strength 1, and every Resource beyond that
adds 1. **Strengthen barricade** adds 1 per Resource. The GM keeps the barricade, so wid only
writes its strength to the history. Because the pool never drops below 1, a build you cannot
pay for is refused.

**Sacrifice** beside a named item gives it up for 3 Resources. For a crafted item that also
frees the slot, as **Lose** does. With the pool full at 6 a sacrifice is refused, and the item
stays.

## Strain tracker

The tracker is three rows of boxes. A row is three strain boxes and a wound, except that the
last one ends in Defeat.

- **Take 1 strain** fills the next box.
- **Take 1 wound** fills every box up to the next wound, the wound included. After the second
  wound that is Defeat.
- You can tick boxes yourself as well. A wound needs every box before it ticked first, and
  keeps them ticked until you clear it. So clear the latest wound first.
- A greyed-out box cannot change at the moment.
- Each wound has a box for its name.

The title counts what is marked, for example `Strain tracker: 3 strain, 1 wound`. A wound is
not counted as strain.

## Saving and loading

**Character**, at the top of the sheet, has your name, looks and nature. When a character
dies, **New character** clears the sheet for another one in the same kit. It asks before it
clears anything. You keep the history, the notes, the session name and the file path. Set the
ranks again and press **Start game**.

**Session**, at the bottom of the sheet, has the session name, your notes and the files. The
notes take Markdown, and ticking **Preview** shows them formatted.

**Your browser** needs no file path:

- **Download save** puts the game in your downloads. It appears once the game has started.
- **Upload a save** opens one, after a warning if you would lose unsaved changes.
- **Download history** is a Markdown file you can read or share.

**Files wid saves itself** is for paths on the computer running wid. To save, type a session
name and a path in **Session file**, then press **Save session**. An existing file is only
replaced after you agree. **Load session** opens the file in that box, as does Enter.
**Export history** writes to the path in **History file**.

A save holds everything on the sheet, with the notes and the history. A history file holds
your character, a summary of the sheet, your notes, every roll and change, and the dice
statistics.

To open a save as wid starts, name it: `wid game.json`. On Windows you can also right-click a
save, choose **Open with** and pick `wid.exe`. If the file cannot be opened, wid starts an
empty game and says why.

### If wid closes without a save

While a game has unsaved changes, wid keeps a recovery copy of it beside its settings. What
you type reaches the copy a few seconds after you stop.

The next time wid starts, it asks whether to **Restore** that game or **Start fresh**. It asks
once, the first time you open that game's page. If you
named a save to open, the second button is **Keep the opened game**. A restored game still
needs saving. **Start fresh** keeps the copy until the new game has something to lose.

Two games running at once share the one copy, so it holds whichever changed last.

### The page

- The browser warns you before you close or reload a page with unsaved changes. Closing the
  page does not stop wid.
- The address wid prints works once, in the browser that opens it first. To play in another
  browser, or after closing the browser, stop wid and start it again. It offers back a game
  you hadn't saved.
- **Colours**, in the title band, switches between Auto, Light and Dark. Auto follows your
  browser's setting. Your choice is remembered in that browser. The highlights take the genre
  kit's colour.
- **Enter** in a text box sends what you typed.

## GM mode

The GM's page is for whoever runs the game. Press **Switch to the GM** on the character sheet, or
start wid on it with `wid --gm`. From a release download that is `.\wid.exe --gm` on
Windows, or `./wid --gm` on Linux and macOS. A GM save opens in this mode without the flag, as
in `wid scene.json`.

The page has no character sheet. On the left is the **Scene**, with the Dangers you are
running. Below it are the **Scenario**, which holds your prep and starts folded, and the
**Session**. On the right are the activation and the history.

### The scene

- **PCs** is the number of player characters in the scene, from 1 to 8. The Dangers'
  thresholds follow it.
- To add a Danger, choose its **Class** and **Difficulty** and press **Add Danger**. A name is
  optional. Every kit offers the four base classes and one of its own. A scene holds up to
  four Dangers.
- Each Danger is listed with its threshold and the hits a PC needs to pass. Type its name in
  the box beneath, or press **Remove** to take it out of the scene.
- With two or more Dangers, **Acting Danger** chooses whose loadout the activations roll on:
  the **Strongest**, or one you pick. Hits to pass stay the strongest's.
- The line under the Dangers sums up the scene. It gives the combined threshold, what has
  been committed, and the strongest Danger's hits to pass.
- **Commit hits** progresses the threshold by the **Amount** you chose, and never past it.
  **Raise threshold** is for a Danger's ability that raises it.
- Tick **Dangers fight each other** when they are hostile to one another. **Dangers clash**
  then rolls 1d6 at the end of a round and commits it.
- For a task, choose its complexity in **Task** and press **Task strain**. wid works out the
  strain the PCs share from **PCs** and writes it to the history. In Ball Season,
  **PCs of another standing** adds 1 for each PC whose standing differs from the task's.
- **Scene notes** are kept with the scene and go to the history when it ends.
- A scene ends with **End scene** once it is overcome, or with
  **They're dead. They're all dead!** before that. Both write the scene and its notes to the
  history and empty it. **Undo** brings it back.
- **Danger reference**, folded at the bottom, shows what each choice gives. A class decides
  the abilities on dice 4 and 5. A difficulty decides the hits to pass, the threshold for the
  current **PCs** and the ability on die 6.

Three kits add a tracker of their own, which is saved with the scene and covered by **Undo**.

- **Ball Season**: a Danger has a **Standing**, chosen when it is added. Its summary and each
  activation name it.
- **This Isn't Happening**: the PCs' barricade, from none to 6. **Barricade +1** and
  **Barricade −1** move it as the book says, and the scene line shows it while it stands.
- **Oldheart**: the revelations track. **Hits spent** advances it by the **Amount**, and
  **Task done** by the **Task**'s complexity. The line above says how far the PCs are and how
  many revelations they have reached. **Revelations** sets how many there are to find.

### Activating a Danger

On the right, **Activate Danger** rolls 3d6, as does **Ctrl+R**. The roll decides which
ability the Danger uses, who it targets and which attribute they defend with, all in the words
of the current kit. Below it is the acting Danger's loadout, one row per die.

**Roll 1d6** rolls a single die. **Undo** takes back the last change to the scene, but not an
activation.

### The scenario

Open **Scenario**, below the scene, for the scenario sheet:

- **Title**, **Author**, **Themes**, **Pitch** and **Cast**.
- **Scene starters**, **NPCs**, **Waypoints** and **Obstacles**, six entries each, and the
  **Incitement** table. Each is folded until you open it.
- The scenario's Dangers, up to six. Fill in the row at the bottom and press
  **Add scenario Danger**. Each one then has its summary, name, **Class**, **Difficulty**, a
  description and notes, and **Remove**.
- **Clear scenario** empties the sheet, which **Undo** reverses. Typing is never written to
  the history, and an undo leaves what you typed since as it is.
- **Upload a scenario** replaces the scenario with the one in a Markdown file. If the file
  holds several, you are asked which one. **Undo** brings the old scenario back.
- **Download scenario** gives you the scenario as a file, with wid's hits, threshold and
  loadout table for each Danger.

Once the scenario has a Danger, the scene offers it:

- Choose it in **Scenario Danger** and press **Start scene**. The scene starts with that Danger
  alone, and its description and notes show under the loadout table.
- A new scene starts only once the last one has ended. **Scenario Danger** then offers the
  next Danger in the scenario, and the first again after the last.
- Choose a scenario list or the incitement table in **Roll on**, then press **Roll**. The
  history names the entry the die lands on.

A scenario file looks like this:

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

- Each `# Title` starts a scenario.
- Each `### Name` with its *Difficulty Class* line is a Danger. The description follows, and
  **Notes:** holds your prep notes.
- A loadout table is optional, but one that differs from wid's is refused.
- A **Tasks** section is skipped, as wid works out task strain itself.
- Some lines you type look like the file's own: `**Word**` alone, `---`, a `| table |` row or
  a `# Title`. They are written after a `\`, and reading the file takes the `\` off.

### Saving, and changing kit

The **Session** section, the history and the colours work as on the character sheet. A GM save
is its own kind of file. Neither page opens the other's save, but each tells you how to start
wid for it. The recovery copy is separate too, so a GM and a
player on one computer never overwrite each other's.

Changing kit asks what to do with the scene when anything is unsaved:

- **Save first** saves, then changes kit.
- **Keep scene** keeps the Dangers, history and notes. A Danger of a class the new kit lacks
  is dropped and named. A tracker the new kit lacks goes too. **Undo** brings them back.
- **Start new** clears everything.
- **Cancel** keeps the current kit.

The character sheet offers **Save first** too.

## In the terminal

Start wid with `wid --no-web`. From a release download that is `.\wid.exe --no-web` on Windows,
or `./wid --no-web` on Linux and macOS, in the program's folder. Add `--gm` for the GM mode, or
name a save to open it.

The controls are the ones described above. These things differ:

- **Character** and **Session** are tabs, with **Genre kit** at the top left. The GM mode has
  three tabs: **Scenario**, **Scene** and **Session**.
- The items and the strain tracker fold away. The tracker's title still counts what is marked.
- The history is behind **Show log**. **Roll 1d6** is next to that button.
- There is no **Repeat roll** button. **Ctrl+R** does it.
- **Load session** is next to **Start game**. A box asks for the path, starting with the one
  from the Session tab.
- There are no downloads or uploads. **Save session** uses the one file path on the Session
  tab, while **Export history** asks where to write.
- In the GM mode, **Scenario file** names a Markdown file at the top of the Scenario tab.
  **Import scenario** reads it and **Export scenario** writes it, asking before it replaces a
  file.
- **Preview** is a button above the notes. It turns into **Edit**, which takes you back.
- At 6 Resources, press **Spend 6 Resources** and choose the effect in the box that opens.
- On the Standing track you can also press ← and →.
- Hover over a greyed-out strain box to see why it cannot change.
- **Copy result** goes through the terminal's clipboard. Most terminals pass it on, but macOS
  Terminal does not.
- **G** switches between the player's screen and the GM's. Both games stay open until you quit,
  so you come back to what you left. Ranks picked before **Start game** are not kept, and folded
  sections open again.
- **Ctrl+Q** quits. If anything is unsaved on either screen it asks first and says where.
  Quitting anyway removes the recovery copies of both.

### Keys

| Key | What it does |
|---|---|
| **Ctrl+R** | Roll again with the last attribute, or activate the Danger |
| **C** / **S** | Open the Character / Session tab, then Tab or the arrow keys to move in |
| **A** / **E** | In the GM mode, open the Scenario / Scene tab |
| **T** / **I** | Fold or unfold the strain tracker / the items (Tech in Second Contact) |
| **G** | Switch between the player's screen and the GM's |
| **D** | Pick a colour theme, which is remembered. The default, "danger", takes the kit's colour |
| **Ctrl+L** | Show or hide the history log |
| **Ctrl+P** | Search the commands: Save session, Load session, Undo and more |
| **Tab** / **Shift+Tab** | Move between controls |
| **Ctrl+Q** | Quit |

The letter keys work when you are not typing in a text box. The bar at the bottom shows the
keys that work at that moment. **C**, **T** and **I** belong to the character sheet.

### Tips

- On Windows, Windows Terminal gives the best colours.
- A small terminal (80 by 24) works. The strain tracker and items start folded, so press **T**
  or **I** to open them.
- Your theme, last tab and folded sections are remembered between runs.

## Check that wid works

`wid --self-test` checks the program, with the browser version and the GM mode, and reports
which part failed, if any.
