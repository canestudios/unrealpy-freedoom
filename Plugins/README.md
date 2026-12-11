# Plugins

[Install UnrealPy for UE 5.9](https://unrealpy.canestudios.xyz/docs/getting-started/installation/) before opening
the project: into the engine, or here as `Plugins/UnrealPy`. The Fab build includes ScriptCore. UnrealPy is
distributed separately and is not part of this repository; what you put in this folder is git-ignored.

If you have a developer build with two plugins, copy the matching folders to `Plugins/UnrealPy` and
`Plugins/ScriptCore`. The plugin binaries load only in the engine version they were built for: use the Unreal
Engine 5.9 builds.

Use a build that supports the project's `Content/Python/unrealpy` import root.
