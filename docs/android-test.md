# Freedoom on Android

This local branch exercises UnrealPy's CPython 3.14 Android integration with UE 5.8. Start with the x86_64 Vulkan configuration in `Config/Android/AndroidEngine.ini`. Install the matching local Cogitator builds of UnrealPy and ScriptCore. Provision the desktop CPython 3.14 profile on the packaging host, then run Cogitator's `Plugins/UnrealPy/Tools/CPython/provision_android.py --arch x64 --numpy-wheel <wheel> --numpy-sha256 <digest>` for the APK SDK. Cogitator's Android packaging report describes how to build the NumPy 2.4.6 wheel.

Import the official Freedoom Phase 1 WAD from the desktop editor before cooking. Set `DOOM_IWAD=freedoom1` for the importer. The resulting assets and WAD stay in their git-ignored directories. See [the import instructions](../README.md#import-once-per-data-set).

From a PowerShell environment with UE's Android SDK, NDK, JDK, and `uv` available, package with Unreal AutomationTool.

```powershell
$project = (Resolve-Path .\UnrealPyDoom.uproject).Path
$archive = Join-Path (Split-Path $project) 'Saved/Packaged/Android-Development'
& "$ue/Engine/Build/BatchFiles/RunUAT.bat" "-ScriptsForProject=$project" BuildCookRun `
  "-project=$project" -targetplatform=Android -cookflavor=ASTC -clientconfig=Development `
  -build -cook -map=/Engine/Maps/Entry -stage -pak -package -archive "-archivedirectory=$archive" `
  -unattended -nop4 -utf8output
```

Use a Vulkan-capable emulator with a booted x86_64 Google APIs image. List its adb serial with `adb devices` and run the smoke test against the archived APK.

```powershell
.\Tests\android_smoke.ps1 -Apk "$archive/UnrealPyDoom-x64.apk" -Device emulator-5566
```

The probe checks Android CPython 3.14, the reflected `DoomHangarMode` class, and a NumPy-backed Unreal vector. The test compares a new launch nonce with the result returned by the game and confirms a normal launch does not produce a probe result.

To build the ARM64 variant, enable `bBuildForArm64` and disable `bBuildForX8664`, and provision the corresponding ARM64 SDK. The build accepts one ABI at a time.

For a non-debuggable Shipping APK, use `-clientconfig=Shipping -distribution` and configure a local Android signing keystore. Install the APK, launch Freedoom normally, and check that the title menu loads. `adb shell run-as com.canestudios.unrealpyfreedoom pwd` should fail because the app is non-debuggable. The Development script requires a debuggable APK.
