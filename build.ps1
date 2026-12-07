param(
    [Parameter(Mandatory = $true)][string]$PythonRoot,
    [string]$Guide = (Join-Path $PSScriptRoot 'downloads\Aurora-Terraforming-Planner-v1.1.1-User-Guide.pdf')
)
$ErrorActionPreference = 'Stop'
$python = Join-Path (Resolve-Path -LiteralPath $PythonRoot).Path 'python.exe'
& $python -I -B (Join-Path $PSScriptRoot 'build.py') --guide $Guide
if ($LASTEXITCODE -ne 0) { throw 'The Windows build failed. See the error above.' }
