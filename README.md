# Freedoom on UnrealPy

This is the **Android branch** for UnrealPy 1.1. For Windows, Linux and browser builds using Unreal Engine 5.9’s bundled Python 3.13, use [release/1.1](https://github.com/canestudios/unrealpy-freedoom/tree/release/1.1).

![The desktop game on Freedoom's first map: the marine runs through the start rooms, shoots two zombiemen, opens a door and fights the imps behind it](docs/images/gameplay.gif)

Doom, rebuilt in Unreal Engine 5.9 and written in Python on [UnrealPy](https://unrealpy.canestudios.xyz/). It is
the end-to-end example for the plugin: one whole game, from the importer that builds its assets to single player,
saves, co-op and deathmatch, on Windows and Linux, in the editor and packaged. Unreal renders the levels; a small
C++ module supplies the project target and the rest is [Python](Content/Python/unrealpy/doom).

| What UnrealPy does here | Where to read it |
| --- | --- |
| The game mode, the marine, its controller and the monsters are Unreal classes written in Python | [`mode.py`](Content/Python/unrealpy/doom/mode.py), [`player.py`](Content/Python/unrealpy/doom/player.py), [`monsters.py`](Content/Python/unrealpy/doom/monsters.py) |
| Co-op and deathmatch through Unreal's replication and RPCs | [`state.py`](Content/Python/unrealpy/doom/state.py), [`net.py`](Content/Python/unrealpy/doom/net.py), [docs/multiplayer.md](docs/multiplayer.md) |
| The status bar, automap and menus, drawn by a Python HUD | [`hud.py`](Content/Python/unrealpy/doom/hud.py) |
| Saves as an Unreal `SaveGame` | [`savegame.py`](Content/Python/unrealpy/doom/savegame.py) |
| Editor scripting: the importer that turns a WAD into Unreal assets | [`doom_importer.py`](Content/Python/editor/doom_importer.py) |
| Tests: unit tests outside the engine, whole-campaign checks inside it | [Test](#test) |

It is an independent reimplementation, written from how the game plays rather than from id Software's source
release, and contains none of that code. Animation timings and the monsters' decision-making are this project's
own, so the game plays close to the original but not exactly like it; map titles and par times come from the data
set (Freedoom sets both; a WAD without them shows the map number and no par).

**This repository ships no Doom data.** No WAD, texture, sprite, sound or music is committed; everything is
extracted from the free Freedoom, or from a Doom WAD you own, at import time into git-ignored folders.

## Requirements

- Unreal Engine 5.9 on Windows or Linux.
- UnrealPy 1.1 for UE 5.9: [install it](https://unrealpy.canestudios.xyz/docs/getting-started/installation/) into the
  engine or into this project's [`Plugins/`](Plugins/README.md) folder. It is distributed separately and is not
  part of this repository. [Supported engines and platforms](https://unrealpy.canestudios.xyz/docs/getting-started/compatibility/).
- CPython 3.14 selected in `Config/DefaultUnrealPy.ini`. This profile works on Windows, Linux, Android and Wasm.
  Install the UnrealPy 3.14 desktop runtime on the packaging host before building the editor.
- A WAD ([below](#get-a-wad)).

The project turns Unreal's engine plugins off by default (`DisableEnginePluginsByDefault` in `UnrealPyDoom.uproject`)
and enables only what the game uses: procedural meshes for the levels, Enhanced Input, the animation compression
the engine expects, the network driver for co-op, each platform's device profile selector, and in the
editor the asset scripting the importer uses, the Content Browser's asset view and Cascade (the engine's renderer
settings expect its console variables, and cooking fails without them). The other plugins cost build and package
size and are never touched, so the editor opens without most of the tools a new project shows.

Open `UnrealPyDoom.uproject` in the editor once. On that first start UnrealPy creates the Python environment
(`.venv-3.14`, from `pyproject.toml` and `uv.lock`; it needs internet once) and the `ue` type stubs that editors and the
unit tests use.

The commands below use three variables, with `<UE>` the engine's install folder and `<repo>` this one. On Windows
(PowerShell):

```powershell
$ue = "<UE>\Engine\Binaries\Win64\UnrealEditor.exe"         # the editor, and the game with -game
$uecmd = "<UE>\Engine\Binaries\Win64\UnrealEditor-Cmd.exe"  # the same, headless (logs to the console)
$project = "<repo>\UnrealPyDoom.uproject"
```

On Linux:

```sh
ue="<UE>/Engine/Binaries/Linux/UnrealEditor"
uecmd="<UE>/Engine/Binaries/Linux/UnrealEditor-Cmd"
project="<repo>/UnrealPyDoom.uproject"
```

The import and play commands are shown for both. The others are the same on Linux: write `"$ue" "$project" ...`
for `& $ue $project ...`, and `export NAME=value` for `$env:NAME = "value"`.

`-UnrealPyRun=module:function` makes UnrealPy call that Python function once the engine is up and then exit (`-UnrealPyKeepAlive` keeps the game running), and
`-UnrealPyResult=<file.json>` writes what it returned (or the error) to a file.

## Get a WAD

The game reads one of two data sets, named by `DOOM_IWAD`:

- `freedoom1`: [Freedoom](https://freedoom.github.io) Phase 1, free and BSD-licensed. It is the data set anyone
  can get, and the one the project is named after. Put `freedoom1.wad` in a `wads/` folder at the repo root.
- `doom`: your own copy of Doom / Ultimate Doom (Steam or GOG), `DOOM.WAD`.

Without `DOOM_IWAD` the data set is `doom`, unless Freedoom is the only one you imported. So with Freedoom alone,
set `DOOM_IWAD=freedoom1` for the import and nothing afterwards.

For the selected data set, the first match is the WAD:

1. `DOOM_WAD`: explicit path to the file.
2. `wads/` at the repo root (git-ignored): `DOOM.WAD`, `doom.wad` or `freedoom1.wad` (case-insensitive).
3. `doom` only, on Windows: the default Steam (`Ultimate Doom/base` or `rerelease`) and GOG install folders.

If none exists the importer fails naming the data set and pointing here. Each data set has its own extraction
folder (`Content/Python/unrealpy/doom_local[_freedoom1]/`) and Unreal content root (`/Game/DoomLocal`,
`/Game/FreedoomLocal`), both git-ignored.
If you imported a data set while the game's Python was in `Python/`, move its extracted files from
`Python/doom_local` or `Python/doom_local_freedoom1` into the matching directory under `Content/Python/unrealpy/`
before opening the project again.

## Import (once per data set)

```powershell
$env:DOOM_IWAD = "freedoom1"   # leave unset for your own DOOM.WAD
& $uecmd $project -nullrhi -unattended -nosplash -nopause "-UnrealPyRun=Content/Python/editor/doom_importer.py:main"
```

```sh
export DOOM_IWAD=freedoom1     # leave unset for your own DOOM.WAD
"$uecmd" "$project" -nullrhi -unattended -nosplash -nopause -UnrealPyRun=Content/Python/editor/doom_importer.py:main
```

The [importer](Content/Python/editor/doom_importer.py) runs in the editor (no `-game`). It extracts maps,
textures, sprites, sounds and music from the WAD and imports them as Unreal assets. After that the game no
longer reads the WAD. It takes a few minutes.

## Music

The score is rendered once, at import: each extracted `D_*.mid` is turned into a WAV with the FluidSynth
command line and a General MIDI SoundFont, then imported as a looping `SoundWave` under `<content root>/music`
(22.05 kHz mono WAVs, each peak-normalized to about -1 dBFS so every score is equally loud; they stay in the
git-ignored extraction folder). In the game the music is a plain Unreal 2D sound, so it plays on every platform.
Set these before running the importer:

- **Windows**: download the FluidSynth release zip (github.com/FluidSynth/fluidsynth/releases) and a free
  SoundFont such as GeneralUser GS (github.com/mrbumpy409/GeneralUser-GS); set `FLUIDSYNTH` to `fluidsynth.exe`
  and `DOOM_SOUNDFONT` to the `.sf2` file.
- **Ubuntu**: `sudo apt install fluidsynth fluid-soundfont-gm`; both are found automatically (`fluidsynth` on
  `PATH`, `/usr/share/sounds/sf2/FluidR3_GM.sf2`).

Without FluidSynth or a SoundFont the import logs one line and the game runs silent. Already imported tracks
are not rendered again; playback needs no environment variables.

## Play

```powershell
& $ue $project -game -windowed -ResX=1280 -ResY=720 "-UnrealPyRun=doom.game:play" -UnrealPyKeepAlive
```

```sh
"$ue" "$project" -game -windowed -ResX=1280 -ResY=720 -UnrealPyRun=doom.game:play -UnrealPyKeepAlive
```

When both data sets are imported, set `DOOM_IWAD` as for the import to choose one.

Controls: WASD move, mouse look, left click fire, E use, Shift run, 1-8 weapons (1 toggles fist and
chainsaw) or mouse wheel, Tab automap, R restart level, Enter next level after the exit, Escape menu
(new game, load, save, multiplayer, resume, lighting, quit), F5 quick save, F9 quick load.

Cheat console (F1 or Escape to close; Up/Down recall history), the Doom cheat codes:

| Command | Effect |
| --- | --- |
| `IDDQD` | god mode (toggle) |
| `IDFA` | all weapons, full ammo, armor |
| `IDKFA` | also all keys |
| `IDCLEVxy` | warp to episode x, map y (a new game there) |
| `IDCLIP` | no clipping (toggle): walls and things stop blocking, the marine flies level |
| `IDBEHOLDx` | toggle a power: `V` invulnerability, `S` berserk, `I` invisibility, `R` radiation suit, `A` automap, `L` light amp (`IDBEHOLD` alone lists them) |
| `IDCHOPPERS` | the chainsaw |
| `IDMYPOS` | your position and angle |
| `IDDT` | cycles the automap: as it is, every line, every line and the things |
| `IDMUSxy` | plays the music of episode x, map y (on this machine only) |
| `CLEAR`, `HELP` | |

The automap (Tab) shows walls and special lines; with the automap power (`IDBEHOLDA`) it also shows the steps and
ledges, with `IDDT` every line and then the monsters and items.

<details>
<summary>Save format and crusher mechanics</summary>

Saves are the engine's own save games: a `DoomSave` object (`savegame.py`) in slot `<data set>-slot-N`, which the
engine keeps as `Saved/SaveGames/FreedoomLocal-slot-N.sav` (in a packaged game, under the user's local
application data). Slot 0 is the autosave at level start, slot 5 the quick save; a save is bound to the SHA-256 of
the imported data. Unreal properties have no maps or unsigned numbers, so the game's dicts are kept as lists of
structs that carry their key, and the `random` module's state as signed 32-bit words.

Crushers follow `P_ChangeSector`: a ceiling (linedef specials 6, 25, 44, 49, 72, 73, 77, 141) that closes on
a marine, a monster or a barrel deals 10 damage every fourth tic (in a deathmatch the level's kill is a suicide,
-1 frag), corpses in the way turn into gibs (`POL5`) and dropped items vanish. The ceiling slows to 1/8 speed while
it squeezes something, except the fast crushers (6, 77), and goes on to the floor. A ceiling that does not crush
(41, 43, 40) stops against what is in its way; a closing door reopens, except the plain `close` doors.

</details>

## Multiplayer

Up to four marines play the whole campaign in co-op, or a deathmatch (Doom's deathmatch and altdeath), over
Unreal's networking: the host is a listen server that simulates the game, and the clients receive state.
[Rules and how it works](docs/multiplayer.md).

Host and join from the main menu's **MULTIPLAYER** screen. The host picks the game (co-op, deathmatch, altdeath),
the episode and map, monsters and the frag and time limits, then **HOST GAME**: a listen server that starts the map
and waits. Every other player (one client per machine, up to three besides the host) types the host's address on
the **JOIN** row and presses Enter (the game uses UDP port 7777; `address:port` selects another one). This works in
every build, a Shipping package included. In a network game, the menu's **LEAVE GAME** goes back to the
single-player title (the host's ends the game for everybody). Every machine needs the same data set imported.

The same from the command line, in an editor build (a Shipping package has no `-UnrealPyRun`):

```powershell
# the host
& $ue $project -game -windowed -ResX=1280 -ResY=720 "-UnrealPyRun=doom.game:host" -UnrealPyKeepAlive
# every other player: DOOM_SERVER is the host's address (default 127.0.0.1; the game uses UDP port 7777,
# "address:port" selects another one)
$env:DOOM_SERVER = "192.168.1.20"
& $ue $project -game -windowed -ResX=1280 -ResY=720 "-UnrealPyRun=doom.game:join" -UnrealPyKeepAlive
```

Headless, for a test, add `-nullrhi -unattended -nosplash -nopause` (`-RenderOffscreen` to draw), start the host
first, and give each process its own `-abslog`.

With `doom.game:host`, the host's choices are environment variables or `key=value` arguments. Either way they
travel in the map's URL (`?listen?match=deathmatch?fraglimit=10`), where the game mode reads them
(`net.host_options`); the clients learn the game from the replicated game state and need no option:

| Option | Env | Values |
| --- | --- | --- |
| `match` | `DOOM_MATCH` | `coop` (default), `deathmatch` (Doom's `-deathmatch`), `altdeath` (`-altdeath`, deathmatch 2.0) |
| `monsters` | `DOOM_MONSTERS` | `0` or `1`; default `1` in co-op, `0` in the deathmatch modes (Doom's `-nomonsters`) |
| `fraglimit` | `DOOM_FRAGLIMIT` | frags that end the level, `0` for none (default) |
| `timelimit` | `DOOM_TIMELIMIT` | minutes that end the level, `0` for none (default) |
| `map` | `DOOM_MAP` | the first map, e.g. `E1M5` (default `E1M1`) |

```powershell
$env:DOOM_MATCH = "deathmatch"; $env:DOOM_FRAGLIMIT = "10"; $env:DOOM_TIMELIMIT = "15"; $env:DOOM_MAP = "E1M5"
& $ue $project -game -windowed -ResX=1280 -ResY=720 "-UnrealPyRun=doom.game:host" -UnrealPyKeepAlive
```

`host` also takes the options as `key=value` arguments: a JSON list such as
`["match=altdeath", "monsters=1", "fraglimit=20"]` in a file named by `-UnrealPyArgsFile=<file>`. They override the
environment.

## Lighting

The look follows the project settings; the game forces nothing. At level start it reads the engine's console
variables and, when everything below is on, lights the game with Lumen (lit materials, point lights on torches,
lamps and barrels, flickering sectors, sun and sky light, muzzle and projectile flashes). Otherwise it keeps
Doom's flat unlit look, which is what this project's settings give.

To get the lit look, enable in Project Settings > Engine > Rendering:

- Global Illumination: Dynamic Global Illumination Method = Lumen;
- Reflections: Reflection Method = Lumen;
- Hardware Ray Tracing: Support Hardware Ray Tracing, and Use Hardware Ray Tracing when available (Lumen);
- Default RHI = DirectX 12 with Shader Model 6;
- Optimizations: Support Compute Skin Cache (the engine refuses ray tracing without it).

The ray tracing and SM6 settings need an editor restart, and the GPU must support DXR 1.1. Run the import once
more afterwards so the lit materials exist. The Escape menu's `LIGHTING: LIT / CLASSIC` row then switches the
look while you play. [What is lit, the menu's sliders and the environment variables](docs/lighting.md).

## Test

Unit tests, lint and type checks run outside the engine, on UnrealPy's engine-less `ue` and its stubs (written at
the first editor start). The type check matters most: the stubs list every Unreal type by its real name, so `ty`
reports a call to one that does not exist, which would otherwise fail only when the game reaches it.

Use the environment the editor prepared. Set `UV_PROJECT_ENVIRONMENT=.venv-3.14` in your shell first
(`$env:UV_PROJECT_ENVIRONMENT = '.venv-3.14'` in PowerShell).

```sh
uv run --no-sync python -m pytest
uv run --no-sync python -m ruff check Content/Python Tests
uv run --no-sync python -m ty check --python .venv-3.14 Content/Python Tests
```

The engine checks run headless in the game. `-UnrealPySelfHost` makes UnrealPy start its own interpreter, as a
packaged game does; the exit code is 0 when the check passed, and the result file says what it found:

```powershell
$headless = "-game", "-nullrhi", "-unattended", "-nosplash", "-nopause", "-UnrealPySelfHost"
# every map, all skills, live walls, save/restore, secret exits (either data set; needs the rendered music)
& $uecmd $project @headless "-UnrealPyRun=Tests/scenarios/doom_campaign.py:demo" "-UnrealPyResult=Saved\campaign.json"
# E1M1 gameplay: monsters, weapons, specials, crushers, the console cheats (your own DOOM.WAD only)
& $uecmd $project @headless "-UnrealPyRun=doom.game:demo" "-UnrealPyResult=Saved\demo.json"
```

The campaign check runs on either data set and reports `skipped` when it is not extracted; it backs up and
restores save slots 0 and 4. The demo checks retail E1M1 and E2M2 by their geometry, so it needs the `doom` data
set. It also runs the console cheats (`IDCLIP`, `IDBEHOLD`, `IDCHOPPERS`, `IDMYPOS`, `IDDT`, `IDMUS`, `IDDQD`,
`IDFA`, `IDKFA`) and lets E2M2's crushers (specials 73 and 77) kill a marine, kill a monster, gib a corpse and
remove a dropped item.

## Modules (`Content/Python/unrealpy/doom`)

| Module | Role |
| --- | --- |
| `dataset` | Data set selection (`DOOM_IWAD`) and WAD discovery |
| `wad` | WAD reader and extractor (levels, graphics, sounds, music) to the local folder |
| `game` | Entry points: `play`, `host`, `join`, `demo`; level-start orchestration |
| `mode` | `DoomHangarMode`, the game mode (the simulation): per-level state, firing, use, tick, co-op rules |
| `level` | `LevelRuntime`: the level on one machine (data, materials, geometry, queries), shared by the game mode and the game state |
| `state` | `DoomPlayerState` (one marine's inventory) and `DoomGameState` (map, moving sectors, totals), both replicated |
| `net` | Network helpers: roles, per-instance replication, player lookup, the host's options (`DOOM_MATCH`...) |
| `campaign` | Menus, level loading and progression, save/load (the snapshot of a game and its restore) |
| `savegame` | `DoomSave` (a `SaveGame`) and the structs it holds; writing, reading and labelling the slots |
| `rules` | Static rules: monsters, weapons, items, skills, the network game modes, the save slots' names and checks |
| `specials` | Linedef actions: doors, lifts, switches, teleports, crushers |
| `geometry` | Live sector walls and sky-ceiling collision |
| `world` | Level actors: geometry, sprites, barrels, effects |
| `monsters` | `DoomDemon` AI and attacks |
| `projectiles` | Fireballs and rockets |
| `player` | `DoomMarine`, input class and `DoomController` (controls, and the client's requests to the server) |
| `animation` | Frame and state tables for attacks and deaths |
| `visual` | Sprite view selection (rotations, mirrored lumps) |
| `hud` | `DoomHUD`: status bar, weapon, automap, menus |
| `console` | F1 cheat console: the cheat codes (on a client they go to the server through `to_server_cheat`) |
| `lighting` | Lumen lighting when the project settings allow it, otherwise Doom's flat unlit look (see Lighting) |
| `music` | `DoomMusic`: plays the rendered score as looping 2D Unreal audio |
| `common`, `runtime` | Shared constants/helpers, and a facade namespace over them |

The classes are found through the `doom` class package (`Config/DefaultUnrealPy.ini`, `+ClassPackages=doom`).

## Android build

Follow the [Android packaging and launch checks](docs/android-test.md). The default APK targets x86_64 Vulkan
emulators. For a phone or tablet, select ARM64 alone before packaging. The lock includes NumPy for both ABIs.
Touch controls are available on Android.

## Web build (Unreal Engine 5.9, Wasm)

The game also runs in a browser: Unreal Engine 5.9's WebAssembly target, with UnrealPy's web Python (CPython 3.14
and NumPy 2.5.5 compiled to WebAssembly and linked into the game). Only the Freedoom data set is packaged. The web Python
is prebuilt: the packaging command downloads the release UnrealPy pins, from
[canestudios/cpython-emscripten-static](https://github.com/canestudios/cpython-emscripten-static), the first time it
runs, so neither WSL nor a Linux machine is needed.

Once per machine: Unreal Engine 5.9 with the Wasm platform, Visual Studio with the C++ workload (on Windows, MSVC
14.44 or newer; pass `-Compiler 14.44.35207` or set `UNREALPY_COMPILER`), and the Emscripten SDK version the engine
requires (6.0.10, in `Engine/Platforms/Wasm/Config/Wasm_SDK.json`), with `WASM_EMSDK_ROOT` pointing at it:

```powershell
git clone https://github.com/emscripten-core/emsdk C:\emsdk
C:\emsdk\emsdk.bat install 6.0.10; C:\emsdk\emsdk.bat activate 6.0.10
[Environment]::SetEnvironmentVariable('WASM_EMSDK_ROOT', 'C:\emsdk', 'User')   # then restart the shell
```

Import the Freedoom data set (above, `DOOM_IWAD=freedoom1`), then package:

```powershell
.\tools\package-web.ps1 -Engine 'C:\Program Files\Epic Games\UE_5.9'
# Saved\Web\Wasm is the site; Saved\Web\Play_UnrealPyDoom.bat serves it locally
```

The script stages the game's Python but not the retail data set, nor what only the import reads (sounds, sprites),
and fails if retail data reaches the output. Without `DOOM_IWAD`, the game picks the retail data set when it is
extracted and Freedoom otherwise, so the web build needs no setting. Saves go where the engine keeps save games,
which on the web is the browser's persistent storage.

The page settings are in `Config/DefaultEngine.ini` (`[/Script/WasmTargetPlatform.WasmTargetSettings]`): the game
starts on a click (browsers allow sound only after one), phones are refused (keyboard and mouse), only the forward
renderer is cooked, and the service worker adds the cross-origin isolation headers, so a static host can serve the
`Wasm` folder as it is (never upload `Wasm-Debug`). Multiplayer is not available in the browser: a page cannot host a
game or open UDP sockets.

To check a build without a window, run the engine's web harness in headless Chrome (needs Playwright 1.64):

```powershell
python <UE>\Engine\Platforms\Wasm\Build\Tools\web\webrun.py run --stage Saved\Web\Wasm --fixture boot --headless --out Saved\WebRun
```

## Licences and contact

Cane Studiosâ€™ gameplay code and documentation use the [MIT License](LICENSE). The repository contains no game
data: [Freedoom](https://freedoom.github.io/), which the browser build above bundles, is the work of the Freedoom
contributors under its [BSD licence](FREEDOOM-COPYING.txt). UnrealPy, Unreal Engine and other dependencies keep
their own licences.

[contact@canestudios.xyz](mailto:contact@canestudios.xyz)

## Trademarks

DOOM is a trademark of id Software / ZeniMax Media. This project is not affiliated with or endorsed by them, and
contains none of their data.
