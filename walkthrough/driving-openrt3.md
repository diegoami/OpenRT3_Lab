# Can OpenRT3 be driven by a program, as rt3engine is?

An evaluation of 28 December 2026. Nothing described here as an option has been built.

**Short answer.** Yes, and most of it exists. OpenRT3 is the original program with its functions exchanged one by one, so what drives the original should drive OpenRT3 too. The remote control in this folder has already led the original to gold with the bot's plan. What is missing is a way for rt3engine's bot to think about a game that runs elsewhere. The advice is a *mirror*: the other game saves now and then, rt3engine reads the save, the bot thinks there, and its orders go across.

Marks: **[S]** read in OpenRT3's source or papers, **[R]** run, **[G]** a guess.

## 1. What OpenRT3 is now

- A rewrite in C++, function by function, loaded into the original RT3.exe 1.06 **[S]**. It needs the original's program and data. By its own count all 4,416 functions of the game are rewritten **[S]**. A version without the original program is said to work in development and is not published **[S]**.
- Upstream commit looked at: `0d3efa16`, 25 December 2026.
- It wants Windows and Visual Studio 2019 **[S]**. Compiled under Linux with another compiler and small edits it loads ("4408 functions replaced") and crashes at the start, in three set-ups **[R]**. So nothing about OpenRT3 itself was seen running here.
- It has no mode without a window **[S]**.
- It has no licence. Changed copies should not be published without the author's word.

## 2. How it takes orders

- In single player each window calls the rules directly: one function to place a building, one to lay track, one to buy a train **[S]**.
- In multiplayer the actions looked at (building, track, trains and their stops, company, shares, takeover, bulldozing) are numbered messages of a fixed layout, handled in one table of some 130 entries **[S]**. Single player does not go that way.
- A test tool plays a list of actions at given frames in a loaded game, then saves and ends **[S]**. Nothing comes back while it runs.
- That tool replaces the clock and sets the seeds, and its runs are compared byte by byte **[S]**. With the remote control the step is fixed, but the same save did not always go the same way **[R]**.
- The original runs faster than time when it is not drawn: five game years in one to two minutes **[R]**.

## 3. What can be read

From the memory of the original: cash and the books by year, towns, stations with stock and price of every cargo, industries for sale, trains, track, rivals, shares, performance, date **[R]**. The state of the goals was read only from messages and pictures **[R]**. OpenRT3 keeps its data in a place of its own by default; a switch turns that off **[S]**.

## 4. The options

The yardstick for the times: the remote control and the first gold on the Alps took one day.

| | What | Where it stands | Work |
| --- | --- | --- | --- |
| a | A control port inside OpenRT3 | Possible. It calls the same functions as the remote control. Upstream might take it as an extension of the test tool **[G]** | 1 to 2 days once OpenRT3 builds |
| b | Replay of a recorded game | Done in the original **[R]**: exact orders fail, a script that follows what each order meant won the Alps in 4 of 6 starts and Britain once, with repairs | Half a day to try in OpenRT3, some hand work for each map |
| c | Remote control from outside | Exists, made to load beside OpenRT3 as well | Half a day after a build that runs |
| d | The original itself by the same remote control | Works, 1.05 and 1.06 **[R]** | None |
| e | The mirror | New. The bot stays nearly unchanged, and one adapter serves the original and OpenRT3 | 3 to 5 days to a first game that plays itself **[G]** |

A port alone does not carry the bot: it puts some hundred different questions to rt3engine's game and in several places copies the whole game to try something out. Only the mirror answers that.

What can break the mirror:

- rt3engine refused every save of Italy that was tried.
- What trains and stations earned before the save comes across as zero.
- A warning of the shareholders is lost.
- The original refuses some places and slopes that rt3engine allows, so track is laid by the planner in this folder, at some minutes a line.
- A save of 1.06 was not tried, and OpenRT3 is 1.06.

## 5. The clean-room side

- rt3engine holds the bot and the import, in its own words. The adapter lives in this fork and is written by someone who has read OpenRT3's source, never by those who write rt3engine.
- Across go only orders in a player's words (a small station at this place, track along these points, a train of this kind between these stations), answers (done, or refused and why, cost, where it landed), saves and dates. No names, addresses or layouts from OpenRT3.
- Changes of OpenRT3's own files are not pushed here without the author's word.

## 6. Advice and first proofs

The original first, by the mirror; OpenRT3 after it, by the same adapter, when it runs on a Windows PC.

1. One company, one line, one train by orders from outside, in the original: done.
2. The same in OpenRT3, seen in its window: needs a build on Windows.
3. One turn of the mirror: save in the original on the Alps, import, let the bot name its next order, carry it out there, run one month on.
