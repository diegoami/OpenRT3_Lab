# The mirror, and how far this build of OpenRT3 may be trusted

`mirror.py` lets another program play the running game. It reads a turn's orders (one JSON object a line), carries them out, answers each, runs a month on and saves. `loop` does turn after turn in one running game. The page of the orders is kept by the program that gives them.

## What stands before each order

The remote control calls the functions *behind* the buttons. Read in the fork's sources, most of them do as they are told: the button's window asks for money and rights, the function does not. So `mirror.py` asks first, at the game's own price:

| Order | The function itself looks at | `mirror.py` looks at before |
| --- | --- | --- |
| buy an industry | **nothing**, it even takes the price it is given | that the building is what was ordered and nobody's, the right to the territory, the game's price against the cash |
| sell an industry | **nothing** | that it is ours; half of what was paid, as the button gives |
| a station, tower or shed, an industry of its own | rights and place, **not the cash** | that the window offers it, its price at that place against the cash (the button allows $500 more) |
| lay track | the ground, **not the cash** | the price of the line and its stations, taken from a second copy of the game, against the cash before anything is built |
| buy a train | **nothing** | that the locomotive is on sale that day, its price (the button allows $500 more than the cash), that the stops hang together |
| issue a bond | **nothing** | fewer than twenty, credit, that the scenario allows it; the rate is the game's |
| repay a bond | **nothing** | the cash |
| buy back shares | that they are free | the lot the button makes, its price and 2% against the cash |
| dividend | **nothing** | the game's own highest |
| shares for the player | what the player may buy, with credit on shares | the shares that are free |
| access to a territory | **nothing** | that it is for sale, the game's price |

Where it differs from a player still: a station the game refuses where it was ordered is moved to the nearest spot within two cells, and a line that cannot be laid is found out in the second copy before its stations are paid for. A player who looks at the preview can do both. The second copy is given money for these tries, the game that is played never is.

## No help at all

With `MIRROR_STRICT=1` a station stands exactly where it was ordered or is refused, and a line is dragged once in the game itself, after its stations are paid, each drag only if its preview costs no more than the cash.

## Which original the fork was rebuilt from

The fork calls it 1.06. There are two programs with the same build date, 8 September 2004, that differ in 936 places: one saves games as version 9701 or 9801, the other, patched later by players, always as 9901. **The fork agrees with the first.** Held against the second, 74 of its tests fail for that reason alone or for others beside it; against the first, 9.

## The fork beside the original, with a whole railway in it

The same 60 months of orders (South East USA, 1835 to 1839: two lines, trains, farms), given once more to the fork and once more to the original 1.05, each held against the first game's cash:

| After month | The fork | The original again |
| --- | --- | --- |
| 1 to 10 | $0 each month | $0 each month |
| 11 | $21 | $21 |
| 12 | $0 | $0 |
| 15 | $10 | $11 |
| 24 | $979 | -$38 |
| 36 | $9,568 | -$75,701 |
| 48 | $174,373 | $2,195 |
| 60 | -$62,335 | -$127,259 |

The original parts from itself as far as the fork parts from it. One game each: it shows no difference, it does not prove that there is none.

## The fork's own tests in this build

`labbuild/` builds the fork and its tests with clang under Linux, and runs them under Wine beside the original's functions. **852 of 861 agree, 9 do not** (2026-12-28), and each of the nine has its reason, none of which touches play.

| File | Tests | Agree |
| --- | --- | --- |
| test_collection.cpp | 5 | 5 |
| test_containers.cpp | 4 | 4 |
| test_dialog_flow.cpp | 2 | 2 |
| test_dialog_selection.cpp | 1 | 1 |
| test_engine.cpp | 3 | 3 |
| test_forwarders.cpp | 9 | 9 |
| test_leaves.cpp | 1 | 0 |
| test_map_lifecycle.cpp | 2 | 2 |
| test_misc_fakes.cpp | 11 | 11 |
| test_network_train_sync.cpp | 1 | 1 |
| test_os_wrappers.cpp | 4 | 4 |
| test_ptrlist.cpp | 3 | 3 |
| test_render.cpp | 131 | 130 |
| test_runtime_wrappers.cpp | 3 | 3 |
| test_stream.cpp | 1 | 1 |
| test_strings.cpp | 1 | 1 |
| test_text.cpp | 1 | 1 |
| test_tool_lifecycle.cpp | 4 | 4 |
| test_track_tool_action.cpp | 1 | 0 |
| test_train_consist.cpp | 4 | 4 |
| test_train_engine_swap.cpp | 1 | 0 |
| test_train_initialization.cpp | 2 | 1 |
| test_train_loading.cpp | 1 | 1 |
| test_train_station.cpp | 1 | 1 |
| test_ui.cpp | 646 | 640 |
| test_util.cpp | 8 | 8 |
| test_util2.cpp | 4 | 4 |
| test_view_mode.cpp | 6 | 6 |

| Does not agree | Result | Reason |
| --- | --- | --- |
| render_SetShaderConstants | FAIL | only a marker bit or the sign of a number that is no number (0x7f8…, 0x7fd…); the test puts such numbers in |
| game_TrackToolBulldoze | FAIL | only a marker bit or the sign of a number that is no number (0x7f8…, 0x7fd…); the test puts such numbers in |
| game_TrainReplaceEngine | FAIL | only a marker bit or the sign of a number that is no number (0x7f8…, 0x7fd…); the test puts such numbers in |
| game_TrainPlaceInitialEngine | FAIL | only a marker bit or the sign of a number that is no number (0x7f8…, 0x7fd…); the test puts such numbers in |
| save_ByteStreams | CRASH | asks whether the processor knows an old AMD instruction; it does not here, and the fault is not caught |
| game_SmallCallbacksb461 | FAIL | a narrow number handed over in a wide slot: the upper half differs, the function called reads the lower alone |
| game_SmallCallbacksb481 | FAIL | a narrow number handed over in a wide slot: the upper half differs, the function called reads the lower alone |
| game_SmallCallbacksb500 | FAIL | a narrow number handed over in a wide slot: the upper half differs, the function called reads the lower alone |
| leaves_all | 1,201 of 1,203 functions agree | in the other two, Map_MarkTileDirty and Terrain_ShadeVertex, the original breaks off on nonsense (no map; a place far outside), and the fork does not |

What agrees only since it was looked at: which way the water flows (the compiler kept numbers on the x87's stack of eight while a piece of the game's machine code needed it: mended for every such piece); a number beyond two thousand million made whole; one message of games between several people (the test hands over memory that overlaps). `game_WindowLoad` reads the folder of saved games and differs while another game saves there.

## Games that do not count

A game is discarded for a fault of the adapter found in its log, never for its result. Every whole or broken-off game is here.

| Game | Result | Counts? |
| --- | --- | --- |
| South East USA, start 1, 1835 to 1849 (seusa4) | lost | no: "adapter" was answered in 1843 and 1844, which made the bot give up that kind of order for good |
| South East USA, start 2 (seusa5) | broken off in December 1845 | no: the disk was full; its first line was spoilt by the adapter as well |
| South East USA, start 2 (seusa6) | broken off in June 1845 | no: the first line was laid otherwise than it was tried |
| South East USA, start 2 (seusa7) | lost | no: a line of 1840 refused for money that was there; two games overwrote each other's working saves in 1849 |
| South East USA, start 1, ten years (seusa1 to seusa3) | not played to the end | no: trials while the adapter was written |
| Crossing the Alps, start 1 (reh-alps) | broken off in 1905 | no: lines to a free end were not made yet, refused 37 times |

| South East USA, start 9 (reh-se) | stopped in June 1836 | no: a branch into the middle of our own line, refused by the adapter |
| Crossing the Alps, start 1 once more (reh-alps2) | broken off in December 1885 | no: the bot wanted track taken up, for which the orders had no word |

**So no whole game counts yet.** In a rehearsal every refusal is looked at: by the game's own rule, or by the adapter. How to go on is in [HANDOVER.md](HANDOVER.md).
