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

## The fork's own tests in this build

`labbuild/` builds the fork and its tests with clang under Linux, and runs them under Wine beside the original's functions. **743 of 861 agree, 118 do not** (2026-12-28). *Until each has its reason, a figure of this build proves nothing about the original, and the original is played instead.*

| File | Tests | Agree |
| --- | --- | --- |
| test_collection.cpp | 5 | 5 |
| test_containers.cpp | 4 | 4 |
| test_dialog_flow.cpp | 2 | 1 |
| test_dialog_selection.cpp | 1 | 1 |
| test_engine.cpp | 3 | 2 |
| test_forwarders.cpp | 9 | 8 |
| test_leaves.cpp | 1 | 0 |
| test_map_lifecycle.cpp | 2 | 2 |
| test_misc_fakes.cpp | 11 | 10 |
| test_network_train_sync.cpp | 1 | 1 |
| test_os_wrappers.cpp | 4 | 4 |
| test_ptrlist.cpp | 3 | 3 |
| test_render.cpp | 131 | 125 |
| test_runtime_wrappers.cpp | 3 | 3 |
| test_stream.cpp | 1 | 1 |
| test_strings.cpp | 1 | 1 |
| test_text.cpp | 1 | 1 |
| test_tool_lifecycle.cpp | 4 | 4 |
| test_track_tool_action.cpp | 1 | 0 |
| test_train_consist.cpp | 4 | 4 |
| test_train_engine_swap.cpp | 1 | 0 |
| test_train_initialization.cpp | 2 | 0 |
| test_train_loading.cpp | 1 | 1 |
| test_train_station.cpp | 1 | 0 |
| test_ui.cpp | 646 | 544 |
| test_util.cpp | 8 | 8 |
| test_util2.cpp | 4 | 4 |
| test_view_mode.cpp | 6 | 6 |

Those that do not agree, with the reason where it is known:

| Test | Result | Reason |
| --- | --- | --- |
| game_HighScoresShow | FAIL | not looked into |
| engine_UiPrimitives | not run | not run: waits for a window |
| state_Streams | FAIL | not looked into |
| leaves_all | HANGS | not looked into |
| misc_FatalExit | FAIL | not looked into |
| render_SetShaderConstants | FAIL | not looked into |
| game_PlayerInit | FAIL | not looked into |
| game_PackShutdown | FAIL | not looked into |
| game_WorldYearEvents | CRASH | not looked into |
| game_DialogSetupHelpers | HANGS | not looked into |
| game_DialogSetupHelpers3 | CRASH | not looked into |
| game_TrackToolBulldoze | FAIL | one marker bit of a number that is no number (0x7f8… becomes 0x7fc…), copied over the x87; the test puts such numbers in, no game value was seen to have it |
| game_TrainReplaceEngine | FAIL | one marker bit of a number that is no number (0x7f8… becomes 0x7fc…), copied over the x87; the test puts such numbers in, no game value was seen to have it |
| game_TrainAutoAddCars | FAIL | not looked into |
| game_TrainPlaceInitialEngine | FAIL | not looked into |
| game_TrainProcessStop | FAIL | not looked into |
| ui_TablesAndGauges | FAIL | not looked into |
| ui_SceneLists | CRASH | not looked into |
| ui_ScenarioRecords | FAIL | not looked into |
| ui_BuildingCountsTable | FAIL | not looked into |
| ui_TrackInfoText | FAIL | not looked into |
| ui_WidgetHandleEvent | FAIL | not looked into |
| ui_NewspaperFill | FAIL | not looked into |
| ui_CompanyWindowShowTab | FAIL | not looked into |
| ui_CompanyStepAndTreeRender | FAIL | not looked into |
| game_CameraMouseAndScroll | FAIL | not looked into |
| rules_RuleVarGet | FAIL | not looked into |
| sim_IndustryProduce | FAIL | not looked into |
| ui_MenuAttach | FAIL | not looked into |
| save_ByteStreams | CRASH | not looked into |
| misc_CarSegmentsCashCamera | FAIL | not looked into |
| misc_WalkTablesAndDirtyCells | FAIL | not looked into |
| map_BlockFlagSearches | CRASH | not looked into |
| misc_SetupDestroyMusicStart | FAIL | not looked into |
| misc_ModelOrderLobbyTick | FAIL | not looked into |
| misc_ShellOpenCommand | FAIL | not looked into |
| net_SessionClose | FAIL | not looked into |
| misc_MarkTypesSaveSetup | FAIL | not looked into |
| net_Connect | FAIL | not looked into |
| net_SessionOpen | FAIL | not looked into |
| ui_EditorHousesEvent | FAIL | not looked into |
| load_BuildingTypesAll | FAIL | not looked into |
| ui_RulesFillEffectTypes | CRASH | not looked into |
| save_BlockLoad | FAIL | not looked into |
| net_Dispatch | FAIL | not looked into |
| site_CheckPlacement | FAIL | not looked into |
| ui_RulesDialogConstruct | CRASH | not looked into |
| game_WorldReset | FAIL | not looked into |
| game_TrackSmoothHeights | CRASH | not looked into |
| game_FontHitTestAndVehicleInit | FAIL | not looked into |
| game_VehiclesAddAndTerrainRefresh | FAIL | not looked into |
| ui_FontMoveCaretLines | FAIL | not looked into |
| render_TerrainInitMaps | FAIL | not looked into |
| game_BuildingInitAndUpgrade | CRASH | not looked into |
| game_BuildingLoad | FAIL | not looked into |
| render_TerrainCreate | FAIL | not looked into |
| ui_IndustryDrawProduction | FAIL | not looked into |
| ui_EditBoxHandleEvent | FAIL | not looked into |
| ui_DialogRunMessage | FAIL | not looked into |
| ui_ViewCompanyHelpers | FAIL | not looked into |
| ui_IndustryWindowRefresh | FAIL | not looked into |
| game_EventShowText | CRASH | not looked into |
| render_EngineResetAndInit | FAIL | not looked into |
| render_GameWndProc | FAIL | not looked into |
| ui_ListBoxOnMouse | FAIL | not looked into |
| game_EngineTypesLoad | FAIL | not looked into |
| ui_StockListDrawRow | FAIL | not looked into |
| game_HotkeysRegisterDefaults | FAIL | not looked into |
| game_TrackAddCatenary | FAIL | not looked into |
| render_SceneRenderFrame | FAIL | not looked into |
| game_TrackNetWalkLine | FAIL | not looked into |
| game_TrackNetBuildState | FAIL | not looked into |
| game_TrackNetShapePiece | FAIL | not looked into |
| game_SitesSpreadAndRunFinish | FAIL | not looked into |
| game_BuildingDialogConstruct | FAIL | not looked into |
| game_ButtonHandleEvent | FAIL | not looked into |
| game_EventBuildIndustries | FAIL | not looked into |
| game_TrainsResolveClash | FAIL | not looked into |
| game_CarStatusText | FAIL | not looked into |
| game_EffectsDispatch | CRASH | not looked into |
| game_EffectsRunTrigger | FAIL | not looked into |
| game_CompanyInit | HANGS | not looked into |
| game_CityGrow | FAIL | not looked into |
| game_WorldCheatPrompt | CRASH | not looked into |
| game_WorldSetupPlayers | FAIL | not looked into |
| game_WorldOpenEventItem | FAIL | not looked into |
| game_EventPanelFoundCompany | CRASH | not looked into |
| game_CompanyWindowDraw | CRASH | not looked into |
| game_WorldPrepareTestGame | CRASH | not looked into |
| game_TrackNetBuildLine | FAIL | not looked into |
| game_TrackNetExtendTo | FAIL | not looked into |
| game_TrackMsgApply | FAIL | not looked into |
| game_TrackToolResume | FAIL | not looked into |
| game_NetRunFrameMessages | FAIL | not looked into |
| game_WorldSaveGame | FAIL | not looked into |
| game_NetMsgTrackBuildRequest | FAIL | not looked into |
| game_AICompanyAndPlayerTurn | FAIL | not looked into |
| game_TypesRefreshAndCarSetPiece | FAIL | not looked into |
| game_WorldFrame | FAIL | not looked into |
| game_WorldLoadGame | FAIL | not looked into |
| game_AppRunAndWinMain | FAIL | not looked into |
| game_TrackToolHandleEvent | FAIL | not looked into |
| game_SmallCallbacksB440 | FAIL | not looked into |
| game_SmallCallbacksb441 | FAIL | not looked into |
| game_SmallCallbacksb447 | FAIL | not looked into |
| game_SmallCallbacksb449 | FAIL | not looked into |
| game_SmallCallbacksb453 | FAIL | not looked into |
| game_SmallCallbacksb454 | FAIL | not looked into |
| game_SmallCallbacksb456 | FAIL | not looked into |
| game_SmallCallbacksb461 | FAIL | not looked into |
| game_SmallCallbacksb465 | FAIL | not looked into |
| game_SmallCallbacksb472 | FAIL | not looked into |
| game_SmallCallbacksb478 | FAIL | not looked into |
| game_SmallCallbacksb481 | FAIL | not looked into |
| game_SmallCallbacksb483 | FAIL | not looked into |
| game_SmallCallbacksb485 | FAIL | not looked into |
| game_SmallCallbacksb497 | FAIL | not looked into |
| game_SmallCallbacksb500 | FAIL | not looked into |
