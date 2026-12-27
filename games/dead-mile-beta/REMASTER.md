# Dead Mile Beta 0.9: remaster notes

Produced by Jack Orville Rose Jr

The whole of Dead Mile (v3.1, `JORJ1989F05/games/dead-mile`) with a plush cast, a new soundtrack, a graphics choice before loading, and 28 graphics and 23 sound settings. The road, the rules, the numbers, the jokes and the 58 zones are the original game's own code, unchanged.

## What the original is

- A 3D endless runner already built in three.js r170, with photographed CC0 surfaces, HDR light, soft shadows, fog, screen-space reflections, depth of field and adaptive resolution up to 4K.
- People were MakeHuman bodies (CC0): 4 runners and 8 kinds of dead, posed on the GPU by 17 bones from 13 procedural clips.
- Music was a live Web Audio step sequencer; every effect is synthesised. No sound files.
- No earlier remaster exists (no `remadeAs` in games.json, no `dead-mile-4k` or `-remastered` folder in F04 to F20).

## Zones (58)

1. Downtown
2. Interstate 13
3. Old Town
4. Desert Highway
5. Metro Line 6
6. Galleria Mall
7. Pine Forest
8. Harbor Bridge
9. Seaside Boardwalk
10. Parking Garage
11. Route 9
12. Army Checkpoint
13. Junkyard
14. Lantern Street
15. Otter Creek High
16. Autumn Woods
17. Blackgate Prison
18. County Fair
19. Neon Strip
20. Public Library
21. Vineyard
22. Runway 27
23. Airport Terminal
24. Wind Farm
25. Rooftops
26. Container Port
27. Freighter Deck
28. Auto Factory
29. Red Canyon
30. Bamboo Grove
31. Grand Alder Hotel
32. Old Cemetery
33. Flooded Quarter
34. Oil Refinery
35. Data Center
36. Maple Street
37. Alder Peak Ski Resort
38. Frozen Lake
39. Cathedral Square
40. Otter Stadium
41. Pinewood Trailer Park
42. Supermarket
43. Sunflower Fields
44. Cooling Towers
45. Salt Flats
46. Rail Yard
47. Coal Mine
48. Stonecut Quarry
49. Hollis Dam
50. Solar Farm
51. Research Lab
52. Launch Pad 4
53. Casino Floor
54. Splash Canyon Water Park
55. Cypress Swamp
56. Wildfire Ridge
57. Volcano Road
58. St. Agnes Hospital

Every zone is built by the original code from rules and props; the Beta does not change any zone, so every one is the same layout, length and danger as before.

## Cast (Part U)

Every human is now a stuffed toy, built on that person's exact skeleton (same 17 joints, same height), so every pose, hitbox, reach and speed is unchanged. Bodies are stitched fabric pieces with seams, button eyes, felt muzzles and short fur.

| Original | Plush | Signature kept |
| --- | --- | --- |
| Mara, courier | Red fox | Navy jacket, dark trousers, cream trainers, orange backpack |
| Dex, firefighter | Brown bear | Tan turnout coat with yellow reflective bands, red air tank |
| Ines, paramedic | Rabbit | White top, lime hi-vis panels, navy trousers, red medic bag |
| Walt, inmate | Raccoon | Orange jumpsuit with D-4417 on the back, white trainers |
| Dead z0 | Cat (tabby stripes) | Casual shirt, jeans |
| Dead z1 | Mouse (big round ears) | Casual top, jeans |
| Dead z2, the brute | Bulldog, 1.3 times as bulky | Work vest with hi-vis trim |
| Dead z3 | Goat with horns and beard | Old suit with lapels |
| Dead z4 | Sheep with wool tufts | Suit |
| Dead z5 | Poodle with a pom head | Casual, jeans |
| Dead z6 | Badger with a face stripe | Casual, jeans |
| Dead z7 | Monkey with a curled tail | Casual, jeans |

The dead have one ear that has lost its stuffing, mismatched buttons for eyes, patches, loose stitches and a torn spot with stuffing showing. The game still tints their fur and clothes for variety, as before. No blood: the old blood stains on bodies, roads and the lens are now dirt, oil and rain.

Text changed for toys: one hint line now says "the stuffed horde". Runner names gain their animal ("Mara the fox, courier"). Nothing else was reworded.

## Rules and numbers

Unchanged and read from the same code: run speed curve, lane width 2.4 m, jump and slide timing, stumble windows (8 s, 5 s for Dex), surge timing, shells, brutes taking two shells, serum and mission numbers.

## Controls

Unchanged: arrows or A/D change lane or turn, up or Space jumps, down slides, F or click fires, E sprints, Q looks back, Esc pauses. Controller: stick or D-pad, A jump, B slide, RT fire, X adrenaline, Y or LB look back, Menu pause. Touch: swipe to move, double tap to sprint, tap the shells to shoot.

## Saves

Own save name `deadmileB`. On the first start the progress from the first Dead Mile (`deadmile1`) is copied in once; the old save is left as it is. `deadmileB_boot` remembers whether the last start reached the road, so a failed start picks Quick next time.

## Look and light (Parts L and P)

The art direction stays the original's: a real, slightly worn modern America at different hours and weathers, now populated by soft toys. The kit's light, fog, AO, reflections and grading are the original's own, which already pass a filmic tone mapper in linear light. The Beta adds brightness, contrast, colour strength, colour-vision correction and a high-visibility edge (warm on runners, red on the dead) as settings. Not done: a per-map light plan rewrite and gray/clipping checks, because this machine cannot render the game's 3D.

## Menus (Part M)

Style: Xbox-like panels built from the game's own highway signs (green signs, white borders, yellow tags), now with square edges everywhere. Settings are a new screen with tabs, short groups, and every value changed with left and right on any input; a line describes the focused setting. No browser sliders, dropdowns or checkboxes remain in settings. Before and after pictures of the screens were not captured: no 3D browser here.

## Settings (Part G)

Graphics and picture (28): quality preset, resolution, automatic resolution, frame rate limit, show frame rate, anti-aliasing, texture detail (reload), texture sharpness at angles, model detail, view distance, rain and snow, shadows, ambient occlusion, reflections, bloom, light shafts, menu depth of field, rain on the lens, speed blur, brightness, contrast, colour strength, field of view, rear-view mirror, colour vision mode, high visibility, screen shake, flash softening. Also display size, larger text and reduced motion.

Sound (23): master, music, effects, background, voices, menu sounds, footsteps, warnings, soundtrack (new or classic), music follows the action, music while paused, mute all, mute in the background, mono, balance, stereo width, night mode, bass, treble, echo, sound captions, on-screen sound cues, danger alarm.

Each one was changed by the test robot, its effect checked on the sound graph or picture uniforms where it has one, and kept after a reload.

## Sound (Part S)

New soundtrack composed in code (`tools/music.py`), 132 bpm like the original's run music: four road themes for four kinds of zone (city synth rock, iron works, neon night, back-road banjo), each about 93 seconds, each with a danger layer in step that fades in when the horde is close or a surge is on; a menu theme; and a short "caught" sting. Loops are rendered on a circle and played with exact loop points. Mixed to about -16 LUFS. The first version's music is the Classic choice. A sound test screen plays every track and effect. I could not listen to any of it.

## Graphics choice (Parts A and Q)

Before anything large downloads the game asks for Quick, Medium, High, 4K Ultra or Auto, each with a picture, one line and its size, and marks one Recommended from a quick device check. Quick also loads five kinds of dead instead of eight. Auto keeps the original adaptive resolution.
