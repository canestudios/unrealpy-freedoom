param(
    [Parameter(Mandatory)] [string] $Apk,
    [Parameter(Mandatory)] [string] $Device,
    [string] $Adb = 'adb'
)

$ErrorActionPreference = 'Stop'
$package = 'com.canestudios.unrealpyfreedoom'
$activity = "$package/com.epicgames.unreal.GameActivity"

function Start-Game([string] $CommandLine) {
    & $Adb -s $Device shell am force-stop $package
    if ($LASTEXITCODE -ne 0) { throw 'adb could not stop Freedoom' }
    & $Adb -s $Device shell "am start -W -n $activity --es cmdline '$CommandLine'"
    if ($LASTEXITCODE -ne 0) { throw 'adb could not start Freedoom' }
}

function Read-Result([string] $Name) {
    $result = & $Adb -s $Device shell "run-as $package cat files/$Name.json" 2>$null
    if ($LASTEXITCODE -eq 0) { $result -join "`n" }
}

& $Adb -s $Device install -r (Resolve-Path -LiteralPath $Apk).Path
if ($LASTEXITCODE -ne 0) { throw 'adb could not install the Development APK' }
$directory = (& $Adb -s $Device shell "run-as $package pwd").Trim()
if ($LASTEXITCODE -ne 0 -or $directory -notmatch '^/data/(user/\d+|data)/[a-zA-Z0-9.]+$') {
    throw 'The Development APK must expose its app-private directory through adb run-as'
}
$nonce = [guid]::NewGuid().ToString('N')
$resultName = "unrealpy-android-$nonce"
Start-Game "-detectvulkan -nosound -UnrealPyRun=doom.android_probe:verify -AndroidProbe=$nonce -UnrealPyResult=$directory/files/$resultName.json"
$probe = $null
for ($attempt = 0; $attempt -lt 90; $attempt++) {
    if ($result = Read-Result $resultName) {
        try { $probe = $result | ConvertFrom-Json } catch { Start-Sleep -Seconds 1; continue }
        if (!$probe.ok -or $probe.value.nonce -ne $nonce -or $probe.value.vector_length -ne 5) {
            throw "Unexpected Android probe result: $result"
        }
        break
    }
    if ($attempt -gt 3 -and !(& $Adb -s $Device shell pidof $package)) { break }
    Start-Sleep -Seconds 1
}
if (!$probe) {
    & $Adb -s $Device logcat -d -t 300 'UE:V' '*:S'
    throw 'Android probe timed out'
}
$negativeName = "unrealpy-android-negative-$nonce"
Start-Game "-detectvulkan -nosound -UnrealPyResult=$directory/files/$negativeName.json"
$started = $false
for ($attempt = 0; $attempt -lt 30; $attempt++) {
    $gamePid = & $Adb -s $Device shell pidof $package
    if (!$gamePid) { break }
    if (& $Adb -s $Device logcat -d "--pid=$gamePid" 'UE:V' '*:S' | Select-String "Game class is 'DoomHangarMode'" -Quiet) {
        $started = $true
        break
    }
    Start-Sleep -Seconds 1
}
if (Read-Result $negativeName) { throw 'Freedoom wrote a probe result without receiving a run request' }
if (!$started) { throw 'The normal Freedoom launch did not load DoomHangarMode' }
$probe.value
exit 0
