# Zwift Click Mapper

A Windows desktop app that turns the buttons of a **Zwift Click (v1)** remote into keyboard keys. It talks to the Click directly over Bluetooth LE, so you can use the remote with any program that accepts keyboard input: other cycling apps, video players, presentations, games.

> **Supported hardware:** Zwift Click v1 only. Zwift Click v2 and Zwift Play use a different protocol and are not supported.

## Download

Ready-to-run builds are published on the [Releases](../../releases) page. Download `ZwiftClickMapper-vX.Y.Z-windows-x64.exe` from the latest release and run it. No installation and no Python are required. A `.sha256` file is attached to every release if you want to verify the download.

The exe is not code-signed, so Windows SmartScreen may show a warning on first launch (More info, then Run anyway).

## Features

- Maps the `+` and `-` buttons to any key, with tap, hold and repeat modes
- Runs in the system tray, optional start with Windows
- Shows connection state and battery level
- Reconnects automatically when the Click goes to sleep
- Sends keys as scan codes, so it also works in games
- Interface in English, Polish and German

## Usage

1. Make sure the Click is not connected to Zwift or a phone. It accepts only one connection at a time.
2. Start the app, scan for devices, pick your Click and connect.
3. Choose a key for each button.

Programs running as administrator receive keys only if the mapper runs as administrator too (Windows UIPI restriction).

## Requirements

- Windows 10 (1809 or newer) or Windows 11, 64-bit
- A Bluetooth 4.0 LE adapter

## Platform support

| Platform | Status |
|---|---|
| Windows 10 / 11 | Supported |
| Linux | Planned. BLE (bleak) and the UI toolkit already work there; key injection and autostart need Linux-specific backends. |

## Running from source

Requires Python 3.12 or newer.

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python main.py
```

Use `--minimized` to start straight in the tray.

To build the exe yourself, run `build.bat`. The result is `dist\ZwiftClickMapper.exe`. Project structure, protocol notes and development conventions are described in [CLAUDE.md](CLAUDE.md).

## Releases

GitHub Actions builds and publishes releases:

- `ci.yml` runs on pushes to `main` and on pull requests: pyflakes, a UI smoke test, the exe build and a check that the exe starts.
- `release.yml` runs CI and publishes a GitHub Release with the exe and its SHA-256 checksum. The version is read from `zwiftclick/__init__.py`.

To cut a release: bump `__version__`, commit and push, then `git tag vX.Y.Z` and `git push origin vX.Y.Z`. The workflow can also be started manually from the Actions tab, in which case the tag is created automatically.

## License

Released under the [MIT License](LICENSE).

## Disclaimer

This is an independent project. It is not affiliated with or endorsed by Zwift, Inc. Zwift and Zwift Click are trademarks of their respective owners.
