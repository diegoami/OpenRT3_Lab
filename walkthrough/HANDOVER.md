# Handover, 2026-12-29: another program's bot in the original game and in OpenRT3

For whoever goes on with only this repository, the repository rt3engine and the owner's private store (its places are in PLACES.md there, not here: this repository is public). Read this first, then [mirror.md](mirror.md) (what is checked before each order, the fork's tests, the discarded games).

**The rule of the two rooms.** Whoever has read this fork's source writes no code of rt3engine and tells its sessions nothing of what stands in the source, only what the running game does. Nothing of the game's data or programs, and nothing made from them (the built DLL, `rdata.inc`, `builtin_strings.inc`), goes into a repository.

The fork has no licence of its own. Its author is not written to by a session, and no pull request goes there.

## What runs

- **The original 1.05** under Wine, on a screen nobody sees, with a remote control beside it (`rt3drv.c`, spoken to by `rt3.py` and `rt3game.py`).
- **OpenRT3** ("the Lab"): the same program with every function replaced by the fork's, built here with clang. It was rebuilt from the program that we call 1.05, not from the players' 1.06.
- **The mirror** (`mirror.py`): rt3engine's bot thinks (`rt3ctl mirror next`), its orders are carried out here, the game runs a month on, and so forth.

## From an empty machine to one turn

Done on Ubuntu with four processors; what was not tried says so. `W` is the folder `walkthrough` of this repository, `LAB` an empty folder without blanks in its name, `RT3ENGINE` a clone of rt3engine.

1. **Packages** (done once at the start of the work, not again in the trial):
   `dpkg --add-architecture i386; apt-get update; apt-get install --no-install-recommends wine wine64 wine32:i386 libgl1-mesa-dri:i386 libgl1:i386 libglx-mesa0:i386 xvfb xdotool x11-apps x11-utils imagemagick clang lld llvm gcc-mingw-w64-i686 g++-mingw-w64-i686 python3 rclone`. Wine was version 9.
2. **The game and a Wine folder:** the owner's own copy of the game, version 1.05, as `$LAB/game` (with `RT3.exe` in it), and a Wine folder in which it runs as `$LAB/prefix` (with `drive_c` in it). Where both lie ready to unpack is in PLACES.md. Without the ready one: `WINEPREFIX=$LAB/prefix wineboot` and the DirectX 9 libraries `d3dx9`; not tried.
3. `$W/host/setup.sh $LAB/game` makes the copies `a`, `b` and `lab` (hard links, no room taken), one folder `saves` for all, and builds the remote control.
4. `$W/host/boot.sh a 7303 93` starts the original on port 7303, screen :93. The first start of each copy makes a Wine folder of its own (1.3 GB, half a minute). It answers when the last line reads `rt3drv: port 7303 bind 0 listen 0`.
5. **The Lab:** with copy `a` at its menu, `$W/labbuild/build_lab.sh`. It ends with "OpenRT3 is in …/lab". One minute.
6. **The bot:** in `$RT3ENGINE`, `cargo build --release -p rt3ctl`. It wants the game's folder in `RT3_HOME` (`export RT3_HOME=$LAB/game`). The commit named for whole games is 224ae8c1433167a47e1f200f23ca4d8a4d1968db; see rt3engine's `docs/handover/bot-and-mirror.md`.
7. **A new game:** `python3 $W/mirror.py 7303:93 start "South East USA" 9 run1-001.gms` (9 is the number the chance begins at; the company has its $1,100,000, nobody else is added). The save lies in `$LAB/saves`.
8. **Turns:** `RT3ENGINE=… $W/host/play.sh run1 1 24` plays 24 turns on the copies `a` and `b`; the log, the orders, the answers, the yearly books and the bot's memory lie in `$LAB/runs/run1`. To go on after a stop: the same with the next turn's number; if the stop was in the middle of a turn, first copy `bot-before.json` over `bot.json`.
9. **The same in the Lab:** `RT3RE=1 $W/host/play.sh run1 1 24 lab 7302 92 b 7305 95`.

Steps 2 to 9 were tried so from an empty folder on 2026-12-29, 00:00 UTC, three turns in the original and the same three in the Lab: the same line, the same cash to the dollar ($283,901, $119,102, $109,931).

## Switches

| | |
| --- | --- |
| `MIRROR_STRICT=1` | no help at all: a station where it was ordered or refused, a line dragged once after its stations are paid. For level 1 |
| `RT3RE_OWNDATA=0` | for the Lab whenever the remote control is beside it: the game's data stays at the original's addresses, where the remote control reads |
| `WITHOUT=…` | what the bot is told it cannot order (`host/ask.sh`). From the version of 2026-12-29 on also `take-down-track,take-down-station,take-down-service` |
| `LAB_FPU=24`, `LAB_LEAVES=0-40` | for the fork's tests: single precision; only these of the 1,203 small functions |

## Two games beside each other

Tried: two games in the original, four copies, for some twenty minutes. Give each game its own two copies (`cp -al $LAB/a $LAB/c`, then a port and screen of its own) and its own name. They may share `saves`. Four processors carry two games, or one game and the tests.

## What it costs

| | |
| --- | --- |
| a month without orders | 3 to 4 seconds, two of them the bot's thinking; on small maps 2 |
| a line along the bot's points | 6 to 20 seconds; when the planner has to look for a way, one to six minutes |
| fifteen years of South East USA | some 12 minutes, if the planner is seldom needed |
| replaying known orders, original or Lab | about 1 second a month without painting |
| room | 1.4 GB for the game, 1.3 GB for the Wine folder of each copy, 20 MB for each save of South East USA (one a year is kept, and each with a refusal). Below 3 GB the loop does not begin |

## What stands

- **The Lab beside the original**, the same 60 months of orders: they part no further than the original from itself (mirror.md). One start only.
- **The fork's tests: 852 of 861**, each of the nine others with its reason. Two of them, `save_ByteStreams` and `leaves_all`, are only partly run through because of it.
- **A month foretold:** from the same save, rt3engine's cash a month on was within $658 of the original's in half of 90 months without orders (first ten years of the first game). It says nothing of whole games.
- **No whole game counts yet.** All are discarded for faults of the adapter, listed in mirror.md.

## What is open, in this order

1. **A rehearsal: one whole game whose every refusal is looked at by hand**, refused by the game or by us. Only when one has none of ours do games count. Known to be still ours:
   - **a line into the middle of our own line.** It needs a flat run-in. In eleven places tried, 16 of 44 drags joined, the others stopped beside the line or were refused. Example: the save `river.gms` with `river.jsonl`, a branch at Baton Rouge over the Mississippi. The adapter goes to the nearest piece and tries both directions; it should also swing alongside, and try pieces further along;
   - `build-industry` has never been seen to succeed; several cargoes for one stop are refused; the `side` of a station or shed is not looked at.
   - Not decided: a line into Venice (`reh-alps2`, turn 131) that stops 5.5 cells short among houses. I take it for the game's refusal; not proved.
2. **The five years beside each other on two more starts**, one with a line at once, one on another map: `alike.py`, once with the Lab and once with the original.
3. **Level 1:** thirty starts (South East USA, Germantown, Ireland, chance 1 to 10), strictly, as rt3engine's `docs/evidence/bot-against-lab-v1.md` has it. None is made.
4. **Level 2:** ten whole games in the Lab, some of them in the original beside it from the same saves.
5. The fork's issues 2, 3 and 4 (a run without anybody, a player in the human seat, a run without a picture): the mirror gives a run without anybody and orders under the buttons' checks, from outside. What a port inside the fork would add was not written up.

## Traps

- **The functions behind the buttons check nothing**, or not the cash. An order added to `mirror.py` has to make the button's checks first (mirror.md has the table).
- **A refused drag is not nothing:** it turns the end of the track a little. Repeat all drags as they were tried, the refused ones too.
- **The answer `adapter` bans that kind of order for good.** Only for kinds that cannot be done at all.
- **Start a scenario by its bare file name**, as `new_scenario` does; with a folder before it the save's heading does not read.
- **A game that is open has to be left (`menu()`) before another save is loaded.**
- **Saves from the start screen on are of 9701.** The players' 1.06 writes 9901: do not hold the fork against it.
- **The texts for the build** are to be dumped with no language file loaded, from the menu.
- `game_WindowLoad` lists the folder of saves: it fails while another game saves there.
- The British Isles hang while they load under the remote control; not looked into.
- **After the machine has slept** the screens are dead and their files remain, and the game breaks off at the start. `start.sh` clears those files since 2026-12-31.
- **For pictures, look at one first.** With the Wine folder of the archive the game's window was two dots high and every picture black on 2026-12-31, for the original as for OpenRT3, while it calculated as ever (`info` tells the window's size). The same copy with a Wine folder made anew on this machine (`WINEPREFIX=<folder> wineboot -i`) drew as it should. Why the older one does not is not known; the mirror needs no pictures.
- Stop only your own copies: `host/stop.sh <copy>`.

## In the private store

The ten years of the first game with saves and pictures, both comparisons, the rehearsals with the orders, answers, books and memory of each, the built Lab with its checksums. PLACES.md there says where.
