<#
.SYNOPSIS
Packages the web (Wasm) build of Freedoom on UnrealPy into <Output>\Wasm, ready to upload as a static site.

.DESCRIPTION
Needs Unreal Engine 5.9 with the Wasm platform, the Emscripten SDK the engine asks for (README.md, Web build),
and the Freedoom data set imported. UnrealPy's web Python (CPython and NumPy for Wasm) is downloaded and installed
by the plugin's Wasm step below the first time. Only Freedoom is packaged: the retail data set is never staged,
and the script fails if any of it reaches the output.
#>
param(
    [string]$Engine = "C:\Program Files\Epic Games\UE_5.9",
    # MSVC toolset for the builds: UE 5.9 needs 14.44 or newer, which UnrealBuildTool does not pick by default.
    [string]$Compiler = $env:UNREALPY_COMPILER,
    [string]$Output = (Join-Path $PSScriptRoot "..\Saved\Web"),
    [ValidateSet("Shipping", "Development")] [string]$Config = "Shipping"
)
$ErrorActionPreference = "Stop"
$root = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$project = Join-Path $root "UnrealPyDoom.uproject"
$uat = Join-Path $Engine "Engine\Build\BatchFiles\RunUAT.bat"

if (-not (Test-Path (Join-Path $root "Content\Python\unrealpy\doom_local_freedoom1\manifest.json"))) {
    throw "The Freedoom data set is not imported (README.md, Import with DOOM_IWAD=freedoom1)."
}

# The editor (the metadata step below and the cook run it) needs the project's and the plugins' editor modules.
Push-Location (Join-Path $Engine "Engine\Build\BatchFiles")
[string[]]$msvc = if ($Compiler) { @("-CompilerVersion=$Compiler") } else { @() }
try { & .\Build.bat UnrealPyDoomEditor Win64 Development "-Project=$project" -WaitMutex -NoHotReload @msvc; if ($LASTEXITCODE) { throw "Building the editor failed." } }
finally { Pop-Location }

# The packages the game needs at runtime, without the development tools of .venv. UnrealPy stages this
# environment instead of .venv; on the web only its pure-Python packages are kept (NumPy is built in).
$uv = (Get-Command uv -ErrorAction SilentlyContinue).Source
if (-not $uv) { $uv = Join-Path $root "Intermediate\UnrealPy\uv\uv.exe" }
$env:UV_PROJECT_ENVIRONMENT = Join-Path $root "Intermediate\UnrealPy\RuntimeVenv"
try { & $uv sync --project $root --no-dev --frozen --quiet; if ($LASTEXITCODE) { throw "uv sync failed" } }
finally { Remove-Item Env:UV_PROJECT_ENVIRONMENT }

# Install the pinned web Python, then build the project-specific archive. UBT uses its generation pointer as a
# makefile dependency.
# UE 5.9 keeps each Python version in its own folder (Python3\3.13\Win64).
$python = Join-Path $Engine "Engine\Binaries\ThirdParty\Python3\3.13\Win64\python.exe"
if (-not (Test-Path $python)) { $python = Join-Path $Engine "Engine\Binaries\ThirdParty\Python3\Win64\python.exe" }
$compiler = Join-Path $root "Plugins\UnrealPy\Tools\NativePython\unrealpy_wasm.py"
$emsdk = $env:WASM_EMSDK_ROOT
if (-not $emsdk) { $emsdk = $env:EMSDK }
if (-not $emsdk) { throw "Set WASM_EMSDK_ROOT or EMSDK to the Unreal Wasm SDK." }
& $python -I -B $compiler --project-dir $root --engine-dir $Engine --configuration $Config --emsdk $emsdk
if ($LASTEXITCODE) { throw "Preparing the Wasm Python library failed ($LASTEXITCODE)." }

# Archiving copies into the folder without emptying it, and UnrealPy prunes only its own Python trees there: any other
# file an earlier build staged would stay on the site.
Remove-Item (Join-Path $Output "Wasm") -Recurse -Force -ErrorAction SilentlyContinue

[string[]]$uatCompiler = if ($Compiler) { @("-ubtargs=-CompilerVersion=$Compiler") } else { @() }
& $uat -WaitForUATMutex "-ScriptsForProject=$project" BuildCookRun "-project=$project" -platform=Wasm "-clientconfig=$Config" `
    -build -cook -stage -pak -iostore -package -archive "-archivedirectory=$Output" -nop4 -utf8output -unattended -NoDebugInfo -nocompileeditor @uatCompiler
if ($LASTEXITCODE) { throw "BuildCookRun failed ($LASTEXITCODE); see the UAT log above." }

$site = Join-Path $Output "Wasm"
# Cooked assets sit inside the containers, so the cook output is checked as well as the staged loose files.
# Case-sensitive: FreedoomLocal must not match DoomLocal.
$cooked = Join-Path $root "Saved\Cooked\Wasm"
$retail = @($site, $cooked) | Where-Object { Test-Path $_ } | ForEach-Object { Get-ChildItem $_ -Recurse } |
    Where-Object { $_.FullName -cmatch "\\doom_local(\\|$)|\\DoomLocal(\\|$)" }
if ($retail) { throw "Retail Doom data reached the build: $($retail[0].FullName). Do not upload it." }
$size = (Get-ChildItem $site -Recurse -File | Measure-Object Length -Sum).Sum / 1MB
"Web build in $site ({0:N0} MB). Test it with $(Join-Path $Output 'Play_UnrealPyDoom.bat')." -f $size
