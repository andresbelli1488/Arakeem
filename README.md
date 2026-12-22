# Halqavar

An explorable desert capital for Unreal Engine 5.8. You arrive at a storm gate, walk downhill through a vaulted market and a ring of shade, and descend forty-five metres into the stepwell the whole city is built around.

Halqavar is an original city. It was designed after studying how Arrakeen, from Frank Herbert's *Dune*, and real desert cities deal with wind, heat and scarce water. It does not copy their names, layouts or buildings. Sources, gaps and inventions are listed in [docs/RESEARCH.md](docs/RESEARCH.md).

## Controls

| Key | Action |
|---|---|
| W A S D, mouse | Walk and look |
| Shift | Sprint, or fly faster |
| Space / Ctrl | Jump, or rise / sink while flying |
| F | Toggle flight |
| Q / E | Previous / next landmark |
| [ / ] | Move the clock back / forward |
| H | Show or hide help |

Gamepad controls are mapped but have not been tested on a device.

## Open it

You need Unreal Engine 5.8, Visual Studio 2022 C++ tools and a GPU with hardware ray tracing.

1. Clone to a **short path** such as `D:\halqavar`. Unreal fails on very long paths.
2. Double-click `Halqavar.uproject` and let it compile the module.
3. Press Play. The level is `Content/Maps/L_Halqavar`.

## How it is built

Nothing was modelled by hand. Python describes the city, and Unreal turns that description into Nanite meshes, materials and one level.

| Part | Where |
|---|---|
| City plan: dimensions, ground, where everything goes | `Content/Python/halqavar/plan.py` |
| Architecture kit | `kit_houses.py`, `kit_civic.py`, `kit_props.py` |
| Desert and cliffs | `terrain.py` |
| Landmarks and walking route | `places.py` |
| Unreal materials and level | `materials.py`, `level.py` |
| Player, clock, HUD, verification run | `Source/Halqavar` |

Change a number in `plan.py`, then rebuild everything:

```powershell
& "C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" D:\halqavar\Halqavar.uproject -ExecutePythonScript=D:\halqavar\Content\Python\build_city.py -unattended
```

This **replaces** the generated level and everything in `Content/City`, so keep hand-made edits in a separate level.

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

## Measured results

On 22 December 2026, on an RTX 5090 with a Core Ultra 9 285K, in a 1920 x 1080 window:

| Check | Result |
|---|---|
| Plan and mesh tests | 13 of 13 pass |
| Morning, 17 viewpoints | 200 to 231 fps |
| Night with 363 lamps, 17 viewpoints | 201 to 230 fps |
| Gate to well floor on foot | 48 of 48 legs, 89 s, every point within 27 cm of its planned height |

Many readings sit at about 230 fps, which may be a display or driver cap.

## Not included

- No inhabitants, sound or building interiors beyond the bazaar, the ring and the Hall of Shares.
- No packaged build has been made or tested. The checks above ran from the editor executable in game mode.
- One early development run crashed in the renderer while shaders were still compiling for the first time. It has not happened again, and the cause was not found.
