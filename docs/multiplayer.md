# Multiplayer: rules and how it works

How to host and join a game is in the [README](../README.md#multiplayer). This page is the detail: what the
server does, what replicates, and the rules of each network game.

## Co-op

Up to four marines play Doom's cooperative game on one map, through the whole campaign: every map, the secret
exits, the boss levels and the end of each episode. Single-player is the same code with one local player (a
listen server or the standalone game).

Every machine needs the extracted data and imported assets of the same data set: a client builds the level from
its own copy of the map and only receives state. A client may join at any time: it gets the current map (and
whatever the intermission or the episode end is showing) and the state of every marine.

- **The server simulates.** The game mode exists only on the server: monster AI, line crossings and specials,
  doors and lifts, damage, pickups, projectiles. None of that runs on a client.
- **What replicates.** `DoomGameState` carries the map and a serial (clients rebuild the native geometry when it
  changes), the heights of the doors, floors and ceilings (one float array, applied to the client's own
  geometry), the pressed switches, the totals, the intermission and episode-end flags and the name of the game
  rules. `DoomPlayerState` carries each marine's health, armor, ammo, weapon, keys, powerup expiry times, the
  level score (kills, items, secrets, frags) and weapon animation counters.
  Monsters, pickups, barrels and projectiles are replicated actors (position through replicated movement, plus
  a compact pose: sprite frame, facing, dead); each client picks the rotation frame from its own camera.
  Pickups replicate `taken`, barrels `exploded`. Puffs, blood, teleport flashes and one-shot sounds are
  multicast events (sounds get quieter with distance); music, lighting and the menu stay local to each machine.
  Each machine applies the screen settings (fixed exposure, no anti-aliasing) and the lighting itself: the game mode on
  the server, the game state on a client. Unreal mutes a window that loses focus (`[Audio] UnfocusedVolumeMultiplier`,
  0 by default): with two windows on one PC, only the focused one is heard.
- **Input.** Movement is Unreal's character movement. Fire, use, weapon switches, running and cheats are requests
  the controller sends to the server (`to_server_*`); a client sends its own aim direction (it knows its viewport)
  and the server resolves the hits.
- **Rules.** Each player starts at its Doom player start (things 1 to 4). A dead player comes back after three
  seconds at its start with the pistol and without keys. Weapons and keys stay on the floor (each marine takes
  one of each). An exit used by anyone ends the level for everyone. Nothing pauses: Escape opens a menu (resume,
  lighting, leave game, quit) over the running game. Saving and loading are single-player only.
  `rules.MatchRules` (`COOP`, `DEATHMATCH`, `ALTDEATH`) holds what differs between the network game modes (weapons
  stay, inventory carries over, frags count, random spawns, item respawn, cheats allowed); the game state
  replicates the active one by name and `mode.match` returns it.
- **Level changes.** The intermission lasts eight seconds (Enter on any machine skips it), then the server loads
  the next map and every client rebuilds it. Vanilla co-op rules apply: health, armor, weapons and ammo carry
  over; keys, powerups (invulnerability, berserk, invisibility, radiation suit, light amp) and the automap power are
  cleared; a marine that is dead at the exit starts the next map like a new one. Secret exits go to the
  secret map and come back as in single-player (E1M3 to E1M9 to E1M4, and so on). The level score starts again on
  each map.
- **End of an episode.** After the last map of an episode (a boss level, or the exit of E?M8) every machine shows
  the "Episode complete" screen for twelve seconds, then the server starts the first map of the next episode with
  new marines (episode 4 returns to episode 1).
- **Intermission statistics.** Kills, items and secrets are counted per marine on the server: a kill goes to the
  marine whose shot, rocket, plasma or barrel explosion did the damage, an item to the marine that picked it up,
  a secret to the first marine to enter the sector. The intermission shows, on every machine, one row per marine
  (`P1`..`P4`) with kills %, items %, secrets % and frags (in co-op the kills of other marines, as in vanilla),
  then the time and the par (when the data set sets one). It is drawn as text in the
  single-player intermission's style; the data set's `WI*` graphics are not used by it.
- **Cheats.** Vanilla netgames disable cheats except in co-op, where they work, and so does the console here
  (`MatchRules.cheats`). On a client the console routes `IDDQD`, `IDFA`, `IDKFA`, `IDCLIP`, `IDBEHOLDx` and
  `IDCHOPPERS` to the server, which applies them to that client's own marine and answers in the console.
  `IDCLEVxy` changes the map for everybody, so only the host may use it (a client gets "ONLY THE HOST CAN CHANGE THE
  MAP"). `IDMYPOS`, `IDDT` and `IDMUSxy` are local to each machine.
- **Nightmare.** The server respawns dead monsters as in Doom (a corpse older than twelve seconds, a 4/256
  roll every 32 tics): both the corpse's spot and the spawn spot get a teleport fog and sound (multicasts), and the
  same replicated actor's `dead` flag and position change, so the corpse disappears and the monster stands again at
  its spawn point on every client.

Not yet: restarting the level from a client.

## Deathmatch

The clients learn the game from the replicated game state, so only the host chooses it. The rules follow
Doom 1.9:

- **Spawns.** A marine starts, and comes back after dying (three seconds later), at one of the map's deathmatch starts
  (thing 11, the first ten): twenty random tries for a start nobody stands on. When none is free it arrives on a
  random start anyway and telefrags whoever stands there (the frag is the arriving marine's). A map without
  deathmatch starts uses its four player starts. The marine always comes back with the pistol, 50 bullets, 100
  health and no keys.
- **Things.** The map's items, weapons and barrels are there, including the things flagged "not in single player"
  (16), which Doom spawns in every network game; monsters only with `monsters=1`.
- **Deathmatch 1.0.** Weapons stay on the floor and each marine takes each one once per life (a weapon gives five
  clips of ammo); keys stay; ammo, health and armor are taken for good and do not return.
- **Altdeath (2.0).** Weapons disappear when taken, and every item returns after 30 seconds in the item fog
  (`IFOG`) with its sound, except the invulnerability and invisibility spheres and a monster's drop, which never
  do. Keys still stay.
- **Frags.** Killing another marine (bullets, fists, a rocket or its splash, the BFG) gives the killer +1. A suicide
  gives -1: your own rocket splash, a barrel you set off that kills you, nukage, or the level itself. A monster's kill
  counts for nobody. The server keeps each marine's frags and who it killed (`DoomPlayerState.frags`, `frag_table`),
  replicated. The status bar shows the frags where the ARMS panel is (the weapon numbers are hidden), and the
  intermission shows the frag matrix (killers by victims, the diagonal is the suicides) with each marine's total.
  The frags start again on every map. Damage from monsters and the environment is never a frag by itself (the
  environment's counts only as a suicide). Co-op counts frags too, as vanilla does (no fraglimit and no status
  bar frags there, only the intermission column); `MatchRules.count_frags` is what makes the HUD, the frag matrix
  and the limits deathmatch-only.
- **Combat.** Every weapon hurts other marines, splash included (bullets, projectiles, splash and the BFG, in
  co-op as well: vanilla has friendly fire). Telefrag damage (10000) ignores god mode and
  invulnerability, as in Doom.
- **Level end.** An exit used by anyone ends the level for everyone, as in vanilla. So do the frag limit (the first
  marine to reach it) and the time limit (Doom's `leveltime`, which never pauses, so a level where everybody is dead
  still ends on time): the intermission shows the frag matrix for eight seconds, then the server loads the next
  map; the inventories do not carry over. Cheats are off in a deathmatch (`MatchRules.cheats`).
