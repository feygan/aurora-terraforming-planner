# Aurora Terraforming Planner

A standalone, offline terraforming planner for **Aurora 4X** on Windows. Open your Aurora save, choose a world and forecast the gas orders needed to reach your colony-cost, water and temperature targets. You enter the orders in the game. The planner opens the save read-only.

## Download v1.1.1

**[Download the Windows x64 app](https://github.com/feygan/aurora-terraforming-planner/releases/download/v1.1.1/Aurora-Terraforming-Planner-v1.1.1-Windows-x64.zip)** · **[Read the complete user guide](docs/user-guide.md)** · **[Download the illustrated PDF](docs/Aurora-Terraforming-Planner-v1.1.1-User-Guide.pdf?raw=1)**

The v1.1.1 release ZIP includes the original eight-page guide. To open the revised 15-page guide from an existing installation, download the PDF above and replace the file of the same name beside **AuroraTerraforming.exe**. The original release files are also available in the [downloads folder](downloads/). The [v1.0 release](https://github.com/feygan/aurora-terraforming-planner/releases/tag/v1.0) is also available.

1. Extract the whole ZIP and open **AuroraTerraforming.exe**. The app uses an installed copy of Microsoft Edge or Google Chrome for its window. The Python calculation engine is bundled.
2. Choose **Try an example** to explore the fictional Morrow campaign, or **Open Aurora save** to select your own `AuroraDB.db`, campaign and civilisation.
3. Choose the system, star and body, set your targets and select **Calculate plan**. The **User guide** link in the app opens the included PDF offline.

## What you can plan

- Browse planets with their moons in orbital order, followed by asteroids and comets.
- Compare orbital planning points and atmosphere preferences. See the projected colony cost, gas pressures, water coverage, elapsed time and limiting factors.
- Use the saved colony workforce and orbital capacity, or enter a total number of fully staffed ground facilities to explore a future project.
- Follow individual gas orders, automatic pressure stops or copyable fleet reminders for timed water stages.
- Select a final terrain to see its environmental requirements beside the forecast. Check which conditions you can influence with terraforming and which depend on the body. Aurora makes the final terrain selection. If terrain selection is unavailable, the Final terrain card explains why and gives the next step for that world.

In Aurora 3.3.1, a terraforming update that makes another terrain eligible prompts a new selection. The terrain must qualify across the orbit, and the game can select the current terrain again. Aurora 3.3 keeps the current terrain while it remains eligible. [Developer's 3.3.1 patch notes](https://aurora4x.com/t/aurora-v3-3-1-patch-notes-november-14th-2026/1386)

The interface communicates with the local engine on your own PC. All features run without an internet connection, an AI subscription or an API key.

## Build and run from source

Use Windows x64 with a **full x64 CPython 3.12 installation**, the Windows .NET Framework 4.x C# compiler, and an installed Edge or Chrome browser. The build reads the standard library and DLLs from the Python directory you supply. The checkout includes the revised guide in `docs/`. Source builds bundle that PDF.

```powershell
.\build.ps1 -PythonRoot 'C:\Path\To\Python312'
Expand-Archive -LiteralPath '.\dist\Aurora-Terraforming-Planner-v1.1.1-Windows-x64.zip' -DestinationPath '.\dist\unpacked'
& '.\dist\unpacked\Aurora-Terraforming-Planner\AuroraTerraforming.exe'
```

For an alternate local guide file, pass `-Guide 'C:\Path\To\Guide.pdf'` to the build script. The extracted app always uses the release guide filename.

## Run the tests

From the repository root, run the following with Python 3.12 on your path.

```powershell
$env:PYTHONPATH = (Resolve-Path '.\backend').Path
python -m unittest discover -s tests -q
```

The tests create synthetic Aurora databases in temporary directories. They exercise read-only import, body ordering, environmental models, facility overrides, orbital output, water orders and terrain selection.

## Project origins

The planner adapts the deterministic terraforming engine and interface from the [Galactic Exploration Archive](https://github.com/feygan/galactic-exploration-archive/tree/v2.23.0). It is a separate Windows companion. The bundled Python licence is in `runtime/LICENSE.txt` inside the release ZIP.
