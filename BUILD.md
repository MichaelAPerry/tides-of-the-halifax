# Building and testing

You need Windows x64, Python 3.12, NSIS 3 on PATH, and your own copy of Cast n Chill (Steam 1.3.1, build 174). The code and art are in `src`. Tested with PyInstaller 6.22.3 and NSIS 3.08.

```powershell
cd src
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-build.txt
.\.venv\Scripts\python.exe package.py
makensis setup.nsi
Get-FileHash .\Tides-of-the-Halifax-Setup.exe
```

`package.py` makes `dist\Tides.exe` and collects the licences of the bundled libraries in `ThirdParty.txt`. `setup.nsi` wraps them with the guide and an uninstaller. No game files go into either one.

## Tests

The tests read your installed game and change nothing. Set `CASTNCHILL` to the game folder if it is not in the default Steam location. They run on Linux or WSL as well as Windows.

```bash
cd src
export CASTNCHILL="/mnt/c/Program Files (x86)/Steam/steamapps/common/Cast n Chill"
uv run --python 3.12 --with UnityPy==1.25.4 --with pillow==12.2.0 python -m unittest discover -p "test*.py"
```

`test_manager.py` covers the launcher (switching, upgrades, interrupted switches, saves) with made-up files and needs no game.

`Tides.exe --check --compile` checks the installed game and builds the whole expansion in memory. `--test-ui` opens and closes the title screen. Both exit with 0 when all is well.

## How it works

The launcher keeps the original of every file it changes, checks each one by its SHA-256, and builds the expansion on the player's PC from those originals. It touches five asset bundles and the catalog.

| File | What it does |
| --- | --- |
| `tides.py`, `manager.py` | the title screen, switching, saves and recovery |
| `river.py`, `harbour.py`, `halifax.py`, `region.py` | the new area, its six spots, fish and baits |
| `biology.py` | sizes, weights, behaviour and Florida's rules for each fish |
| `progress.py` | Rusty's lines, the tip jar, the trophies and the rod |
| `coast.py`, `shore.py`, `places.py`, `scenery.py`, `estuary.py` | the shorelines |
| `tide.py`, `wind.py`, `atmosphere.py`, `beacon.py` | tides, gusts, clouds and the lighthouse beam |
| `life.py`, `fauna.py`, `lagoon.py`, `dolphin.py`, `pelican.py`, `traffic.py`, `motion.py` | everything that moves |
| `habitat.py`, `bed.py` | the river bottom at each spot |
| `travelmap.py` | the river on the travel map |

`motion_check.py out.mp4` renders the wildlife of all six spots to a video, without starting the game. `fieldguide.py` redraws the size chart. `sheet_import.py` cuts a generated sheet into sprites.
