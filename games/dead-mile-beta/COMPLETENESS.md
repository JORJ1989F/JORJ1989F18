# Dead Mile Beta 0.9: how complete is it

Produced by Jack Orville Rose Jr. Counted from the original game's code. Evidence is the test robot (`tools/` in the work notes), which runs the game's real code in Node with a stand-in for the graphics card and sound card, plays runs, changes every setting and reloads.

Level reached: **2, Playable**. Start to finish works and nothing is missing, but several groups are Built or Can't test rather than Verified, because this machine cannot draw the 3D or play sound.

| Group | Verified | Built | Can't test | Total | Score |
| --- | --- | --- | --- | --- | --- |
| Zones (58) | 3 reached by the robot (Downtown, 2 others in runs) | 55 unchanged code | 0 | 58 | 5% |
| Cast (4 runners, 8 dead) | 12 load, are posed and drawn by the game's code | 0 | 12 looks in a real browser | 12 | 100% load, 0% seen in 3D |
| Moves and rules (lane, jump, slide, turn, shoot, sprint, look back, stumble, surge, revive) | 9 seen in robot runs | 1 (look back) | 0 | 10 | 90% |
| Numbers (speed, jump, timing, damage, scoring) | 10 unchanged lines of the original code | 0 | 0 | 10 | 100% |
| Text and jokes | 2 changed lines listed in REMASTER.md, rest unchanged | 0 | 0 | all | 100% |
| Music and sound | 10 tracks load and play by script; every effect has a route | 0 | listening | 10 tracks, 26 effects | 0% heard |
| Menus and screens | menu, settings (4 tabs), sound test, controller test, pause, end of run, graphics choice open and close by script | runners, upgrades, zones, missions, controls (original code) | looks at 4K and on phones | 12 | 58% |
| Settings | 51 changed, effect checked where it has one, kept after reload | 0 | 0 | 51 | 100% |
| Saves | own save name, first-start copy, failed-start memory | 0 | Safari clearing storage | 3 | 100% |
| Controls | keyboard pause, robot input | controller, touch (original code) | real controller, iPhone, iPad | 4 | 25% |

Gates: no level that cannot be finished (endless; robot reached zone 20), no crash or stuck state seen, no lost save, no console errors, no missing files. Not passed: every item is not yet Verified by eye.

Not Verified, most serious first:
1. How the plush cast and settings look in a real browser with 3D (frame rate, 4K, phones).
2. The soundtrack by ear: loudness, loops, mix.
3. A real controller, iPhone and iPad.

Next three things: a 5-minute play on a laptop with a controller; one on an iPhone; listen through the sound test screen.
