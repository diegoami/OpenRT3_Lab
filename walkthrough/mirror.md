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

The fork calls it 1.06. There are two programs with the same build date, 8 September 2004, that differ in 936 places: one saves games as version 9701 or 9801, the other, patched later by players, always as 9901. **The fork agrees with the first.** Held against the second, 74 of its tests fail for that reason alone or for others beside it; against the first, 16.

## The fork's own tests in this build

`labbuild/` builds the fork and its tests with clang under Linux, and runs them under Wine beside the original's functions. **845 of 861 agree, 16 do not** (2026-12-28).

| File | Tests | Agree |
| --- | --- | --- |
| test_collection.cpp | 5 | 5 |
| test_containers.cpp | 4 | 4 |
| test_dialog_flow.cpp | 2 | 2 |
| test_dialog_selection.cpp | 1 | 1 |
| test_engine.cpp | 3 | 2 |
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
| test_ui.cpp | 646 | 636 |
| test_util.cpp | 8 | 8 |
| test_util2.cpp | 4 | 4 |
| test_view_mode.cpp | 6 | 6 |

Those that do not agree, with the reason where it is known:

| Test | Result | Reason |
| --- | --- | --- |
| engine_UiPrimitives | no answer | gives no answer here |
| leaves_all | HANGS | gives no answer here |
| render_SetShaderConstants | FAIL | not known yet |
| game_TrackToolBulldoze | FAIL | one marker bit of a number that is no number (0x7f8… becomes 0x7fc…), copied over the x87; the test puts such numbers in |
| game_TrainReplaceEngine | FAIL | one marker bit of a number that is no number (0x7f8… becomes 0x7fc…), copied over the x87; the test puts such numbers in |
| game_TrainPlaceInitialEngine | FAIL | one marker bit of a number that is no number (0x7f8… becomes 0x7fc…), copied over the x87; the test puts such numbers in |
| rules_RuleVarGet | FAIL | numbers beyond 16 million: the original rounds the sum to single precision; seen in the first case only, the others not looked at |
| sim_IndustryProduce | FAIL | not known yet |
| save_ByteStreams | CRASH | not known yet |
| map_BlockFlagSearches | CRASH | not known yet |
| game_SmallCallbacksb449 | FAIL | not known yet |
| game_SmallCallbacksb456 | FAIL | not known yet |
| game_SmallCallbacksb461 | FAIL | not known yet |
| game_SmallCallbacksb481 | FAIL | not known yet |
| game_SmallCallbacksb483 | FAIL | not known yet |
| game_SmallCallbacksb500 | FAIL | not known yet |
