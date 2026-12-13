# Freedoom on Android

Use the `release/1.1-android` branch with UE 5.9. Its project settings select CPython 3.14 for the editor, cooker and Android game. Install an Android-capable UnrealPy 1.1 development build in `Plugins/UnrealPy` and provision the desktop CPython 3.14 profile on the packaging host. Follow the [plugin installation notes](../Plugins/README.md) if your build ships ScriptCore separately. The project starts with the x86_64 Vulkan configuration in `Config/Android/AndroidEngine.ini`. UnrealPy prepares the Android SDK automatically from the committed `uv.lock`, which includes NumPy 2.5.5 for both Android ABIs.

Import the official Freedoom Phase 1 WAD from the desktop editor before cooking. Set `DOOM_IWAD=freedoom1` for the importer. The resulting assets and WAD stay in their git-ignored directories. See [the import instructions](../README.md#import-once-per-data-set).

With UE's Android SDK, NDK, JDK and `uv` available, run this from the project root on Windows or Linux.

```sh
unrealpy package --platform Android --config Development --archive-dir Saved/Packaged/Android-Development
```

To invoke Unreal AutomationTool directly from PowerShell, use the following commands.

```powershell
$ue = 'C:\Path\To\UE_5.9'
$project = (Resolve-Path .\UnrealPyDoom.uproject).Path
$archive = Join-Path (Split-Path $project) 'Saved/Packaged/Android-Development'
& "$ue/Engine/Binaries/ThirdParty/Python3/3.13/Win64/python.exe" `
  .\Plugins\UnrealPy\Content\Python\Tools\NativePython\unrealpy_install_automation.py `
  --project-dir (Split-Path $project) --engine-dir $ue
& "$ue/Engine/Build/BatchFiles/RunUAT.bat" "-ScriptsForProject=$project" BuildCookRun `
  "-project=$project" -targetplatform=Android -cookflavor=ASTC -clientconfig=Development `
  -build -cook -map=/Engine/Maps/Entry -stage -pak -package -archive "-archivedirectory=$archive" `
  -unattended -nop4 -utf8output
```

For the launch check, set `$archive` to the archive directory above. Use a Vulkan-capable emulator with a booted x86_64 Google APIs image. List its adb serial with `adb devices` and run the smoke test against the archived APK.

```powershell
.\Tests\android_smoke.ps1 -Apk "$archive/Android_ASTC/UnrealPyDoom-x64.apk" -Device emulator-5566
```

The engine's own Python on UE 5.9 is CPython 3.13, which has no Android runtime, so the project keeps `PythonVersion=Python314` in `Config/DefaultUnrealPy.ini`. An earlier ARM64 Development APK packaged on UE 5.9.0 with `unrealpy package --platform Android` passed the probe on a Pixel 8a running Android 16 (Python 3.14.10, NumPy 2.4.6).

The probe checks Android CPython 3.14, the reflected `DoomHangarMode` class, and a NumPy-backed Unreal vector. The test compares a new launch nonce with the result returned by the game and confirms a normal launch does not produce a probe result.

To build the ARM64 variant, enable `bBuildForArm64` and disable `bBuildForX8664`. UnrealPy selects the ARM64 wheel from the same lock. The build accepts one ABI at a time.

On a phone the game runs in landscape with touch controls from [`touch.py`](../Content/Python/unrealpy/doom/touch.py). Drag on the left half to move and on the right half to turn. On-screen buttons fire, use, switch weapon, open the menu and show the map. In menus, tap a row or swipe for the arrow keys, and Android's back button acts as Escape. Desktop input is unchanged.

For a non-debuggable Shipping APK, use `-clientconfig=Shipping -distribution` and configure a local Android signing keystore. Install the APK, launch Freedoom normally, and check that the title menu loads. `adb shell run-as com.canestudios.unrealpyfreedoom pwd` should fail because the app is non-debuggable. The Development script requires a debuggable APK.
