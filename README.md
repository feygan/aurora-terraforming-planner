# Aurora Terraforming Planner

A standalone, offline terraforming planner for **Aurora 4X** on Windows. Open your Aurora save, choose a world and forecast the gas orders needed to reach your colony-cost, water and temperature targets. You enter the orders in the game. The planner opens the save read-only.

## Download v1.0

**[Download the Windows x64 app](https://github.com/feygan/aurora-terraforming-planner/releases/download/v1.0/Aurora-Terraforming-Planner-v1.0-Windows-x64.zip)** · **[Read the illustrated PDF user guide](https://github.com/feygan/aurora-terraforming-planner/releases/download/v1.0/Aurora-Terraforming-Planner-v1.0-User-Guide.pdf)**

The same files are available in the [downloads folder](downloads/).

1. Extract the whole ZIP and open **AuroraTerraforming.exe**. The app uses an installed copy of Microsoft Edge or Google Chrome for its window. The Python calculation engine is bundled.
2. Choose **Try an example** to explore the fictional Morrow campaign, or **Open Aurora save** to select your own `AuroraDB.db`, campaign and civilisation.
3. Choose the system, star and body, set your targets and select **Calculate plan**. The **User guide** link in the app opens the included PDF offline.

## What you can plan

- Browse planets with their moons in orbital order, followed by asteroids and comets.
- Compare orbital planning points and atmosphere preferences. See the projected colony cost, gas pressures, water coverage, elapsed time and limiting factors.
- Use the saved colony workforce and orbital capacity, or enter a total number of fully staffed ground facilities to explore a future project.
- Follow individual gas orders, automatic pressure stops or copyable fleet reminders for timed water stages.
- Choose a possible final terrain using the forecast conditions and your save's terrain catalogue. Aurora determines the actual terrain as the world changes.

The interface communicates with the local engine on your own PC. All features run without an internet connection, an AI subscription or an API key.

## Build and run from source

Use Windows x64 with a **full x64 CPython 3.12 installation**, the Windows .NET Framework 4.x C# compiler, and an installed Edge or Chrome browser. The build reads the standard library and DLLs from the Python directory you supply. The checkout includes the guide in `downloads/`.

```powershell
.\build.ps1 -PythonRoot 'C:\Path\To\Python312'
Expand-Archive -LiteralPath '.\dist\Aurora-Terraforming-Planner-v1.0-Windows-x64.zip' -DestinationPath '.\dist\unpacked'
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
