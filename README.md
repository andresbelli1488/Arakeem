# Halqavar

An explorable desert capital for Unreal Engine 5.8. You arrive at a storm gate, walk downhill through a vaulted market and a ring of shade, and descend forty-five metres into the stepwell the whole city is built around. You can enter four rest houses, and fly a Saltwing, a flapping-wing aircraft, over it all.

Halqavar is an original city. It was designed after studying how Arrakeen, from Frank Herbert's *Dune*, and real desert cities deal with wind, heat and scarce water. It does not copy their names, layouts or buildings. Sources, gaps and inventions are listed in [docs/RESEARCH.md](docs/RESEARCH.md).

## Controls

| Key | Action |
|---|---|
| W A S D, mouse | Walk and look |
| Shift | Sprint, or fly faster |
| E | Use: open a door, board or leave a Saltwing |
| Space / Ctrl | Jump, or rise / sink while flying |
| F | Toggle free flight |
| V / M | First or third person / music on or off |
| Q / R | Previous / next landmark |
| [ / ] | Move the clock back / forward |
| H | Show or hide help |

In a Saltwing, W / S set speed, A / D turn, and Space / Ctrl climb and descend. You can only step out on the ground.

Gamepad controls are mapped but have not been tested on a device.

## Open it

You need Unreal Engine 5.8, Visual Studio 2022 C++ tools and a GPU with hardware ray tracing.

1. Clone to a **short path** such as `D:\halqavar`. Unreal fails on very long paths.
2. Run `python scripts/setup_mannequin.py` once. It copies Epic's animated mannequin, which is the player's body, from your engine folder; those files are not kept in this repository.
3. Double-click `Halqavar.uproject` and let it compile the module.
4. Press Play. The level is `Content/Maps/L_Halqavar`.

## How it is built

Nothing was modelled by hand. Python describes the city, and Unreal turns that description into Nanite meshes, materials and one level.

| Part | Where |
|---|---|
| City plan: dimensions, ground, where everything goes | `Content/Python/halqavar/plan.py` |
| Architecture kit | `kit_houses.py`, `kit_civic.py`, `kit_props.py` |
| Desert and cliffs | `terrain.py` |
| Landmarks and walking route | `places.py` |
| Unreal materials and level | `materials.py`, `level.py` |
| Rest houses, Saltwings, clothing | `kit_play.py`, `kit_breeches.py`, `play_level.py` |
| Original music and sounds | `scripts/make_score.py`, output in `SourceArt/Audio` |
| Player, doors, aircraft, clock, HUD, verification runs | `Source/Halqavar` |

Change a number in `plan.py`, then rebuild everything:

```powershell
& "C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" D:\halqavar\Halqavar.uproject -ExecutePythonScript=D:\halqavar\Content\Python\build_city.py -unattended
```

Then run the same command with `build_play.py` to put the rest houses, Saltwings and sound back.

This **replaces** the generated level and everything in `Content/City` and `Content/Play`, so keep hand-made edits in a separate level.

## Checks

Plan and mesh tests need only a normal Python:

```powershell
python -m unittest discover -s tests
```

The in-game check visits every landmark, measures frame time, saves screenshots, then walks from the gate to the floor of the well:

```powershell
& "C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe" D:\halqavar\Halqavar.uproject -game -windowed -ResX=1920 -ResY=1080 -HalqavarShots=D:\halqavar\Saved\Shots -HalqavarWalk -HalqavarHour=8.5
```

Results are the `HALQAVAR_CHECK` lines in `Saved/Logs/Halqavar.log`.

To check doors, boarding, flight, landing and music, replace the last three options with `-HalqavarPlayTest=D:\halqavar\Saved\PlayTest`. Results are the `HALQAVAR_PLAY` lines.

## Measured results

On 22 December 2026, on an RTX 5090 with a Core Ultra 9 285K, in a 1920 x 1080 window:

| Check | Result |
|---|---|
| Plan and mesh tests | 33 of 33 pass |
| Doors, Saltwing and music | 17 of 17 pass |
| Morning, 17 viewpoints | 200 to 231 fps |
| Night with 363 lamps, 17 viewpoints | 201 to 230 fps |
| Gate to well floor on foot | 48 of 48 legs, 89 s, every point within 27 cm of its planned height |

The frame rates and walk time were measured before the rest houses, Saltwings and sound were added.

Many readings sit at about 230 fps, which may be a display or driver cap.

## Not included

- No inhabitants. The only interiors are the bazaar, the ring, the Hall of Shares and the four rest houses; other house doors do not open.
- The pilot is not shown while flying.
- The music was checked by measurement, not by ear.
- No packaged build has been made or tested. The checks above ran from the editor executable in game mode.
- One early development run crashed in the renderer while shaders were still compiling for the first time. It has not happened again, and the cause was not found.
