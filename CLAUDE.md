# Zwift Click Mapper

A Windows desktop app (Python) that connects to a **Zwift Click** remote over Bluetooth LE and turns its `+` and `-` buttons into Windows key presses. It runs in the system tray and can start with Windows. Built into a single `ZwiftClickMapper.exe` with PyInstaller.

## Working with the user

- Reply in Polish.
- After every code change, rebuild the exe (see "Building") unless the user says otherwise.
- Verify visual changes with a screenshot (see "Tests").

## Code rules (agreed with the user)

- **No comments or docstrings** in Python code.
- **Human-sounding text**: user-visible strings must not contain characters typical of AI-generated text: en/em dashes, arrows, the single-character ellipsis, middle dots, decorative quotes, symbols such as circles or triangles. Use a plain hyphen `-`, three dots `...`, parentheses and commas instead. Icons (list chevron, status dot, `+` and `-` on tiles) are **drawn** (Canvas / CTkFrame), not typed as characters.
- **All UI and log texts go through translations** (`zwiftclick/i18n`). Never hardcode text in a widget. Add a new key to `pl.py`, `en.py` and `de.py`.
- Split into classes, one responsibility per module (see "Structure").
- Check: `python -m pyflakes main.py zwiftclick` must pass with no warnings.

## Structure

```
main.py                   entry point (calls zwiftclick.app.main)
make_icon.py              generates icon.ico from zwiftclick/icon.py
build.bat                 creates .venv, installs dependencies, builds the exe
requirements.txt          pinned, tested library versions
tests/smoke_test.py       UI test on simulated events (no Click needed)
zwiftclick/
  __init__.py             APP_NAME, APP_ID, __version__
  app.py                  Application: controller, event queue, wires everything together; main()
  ble.py                  ClickConnection: scanning, connecting, auto-reconnect (bleak, separate asyncio thread)
  protocol.py             UUIDs, RideOn handshake, frame decoding (ButtonState, BatteryLevel, ...)
  keyboard.py             Keyboard: SendInput with scan codes (works in games), key table
  mapper.py               KeyMapper: tap / hold / repeat modes (repeat runs in its own thread)
  config.py               Settings, ButtonBinding, ConfigStore (JSON in %APPDATA%\ZwiftClickMapper\config.json)
  system.py               Autostart (registry HKCU\...\Run), SingleInstance (socket 127.0.0.1:47811), resource_path
  tray.py                 TrayIcon (pystray): icon with a coloured status dot, menu
  icon.py                 draw_click_icon(): draws the Click icon with PIL (tray and icon.ico)
  i18n/                   Translator `t`, system language detection, pl.py / en.py / de.py
  ui/
    theme.py              colours, fonts, button styles
    widgets.py            Card, StatusDot, Chevron, Dropdown (custom list with mouse wheel scrolling), ButtonTile, ButtonCard
    main_window.py        MainWindow: builds the window, set_* methods update the view
```

### Data flow

1. `ClickConnection` runs in a separate thread with an asyncio loop and puts events into a `queue.Queue`: `("log", key, params)`, `("state", "connected"|"connecting"|"disconnected")`, `("battery", percent)`, `("button", "plus"|"minus", pressed)`, `("scan_result", [FoundDevice])`.
2. `TrayIcon` and `SingleInstance` also put `("tray", action)` into this queue.
3. `Application._poll()` takes events off the queue every 15 ms in the Tk thread and calls `_on_<kind>()`.
4. `MainWindow` knows no logic, it calls controller methods (`on_scan`, `on_connect_clicked`, `on_bindings_changed`, `on_language_changed`, ...).
5. Changing the language rebuilds the whole window (`Application._rebuild_window`) while keeping state (devices, log, battery, connection). Tray menu texts are lambdas, so `update_menu()` refreshes them.

## Zwift Click protocol (BLE)

- Service `00000001-19ca-4651-86e5-fa29dcdd09d1`
- `...0002...` async (notify): button events
- `...0003...` sync RX (write): after connecting we send `b"RideOn"`
- `...0004...` sync TX (indicate): responses
- Manufacturer in BLE advertisements: `0x094A`
- Frame `0x37`: protobuf, field 1 = `+`, field 2 = `-`, value **0 = pressed**, 1 = released
- Frame `0x19`: battery (field 1 = percent), `0x15`: keep-alive
- Unknown frames go to the log as hex. Zwift Click **v2** (newer, different protocol) is not supported. If the user has a v2, ask for the "Unknown frame" lines from the log.

The Click supports only one connection at a time (it cannot be connected to Zwift or a phone simultaneously). It goes to sleep, hence auto-reconnect every 3 s.

## Environment and running

Requirements: Windows 10 1809+ / 11, Python 3.12+ (tested on 3.13), a Bluetooth LE adapter.

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python main.py
```

The `--minimized` argument starts straight in the tray (used by autostart).

## Building

```powershell
.\build.bat
```

or directly:

```powershell
.venv\Scripts\pyinstaller --noconfirm --onefile --windowed --name ZwiftClickMapper --icon icon.ico --add-data "icon.ico;." --collect-all bleak --collect-all winrt --collect-all customtkinter --collect-all pystray main.py
```

Result: `dist\ZwiftClickMapper.exe` (about 20 MB). Close a running exe before building, otherwise the file is locked. After the build, check that it starts: run it and wait for the "Zwift Click Mapper" window (process title) to appear, then close the process.

## Tests

```powershell
.venv\Scripts\python tests\smoke_test.py
```

The test opens a real window with a separate, temporary config (user settings are untouched) and a separate lock port, simulates Click events (scan, connection, battery, buttons), checks the sent keys (captured, nothing reaches the system), settings saving, the tray menu and language switching, and finally closes the app. It saves screenshots to the folder given as an argument (`--shots <folder>`) so the look can be inspected.

A real connection to a Click cannot be tested automatically. So far only BLE scanning (works) and frame decoding on sample data are verified.

## Releases (GitHub Actions)

- `.github/workflows/ci.yml`: pyflakes, `tests/smoke_test.py`, exe build, exe start check, `ZwiftClickMapper-exe` artifact. Also called by the release workflow (`workflow_call`).
- `.github/workflows/release.yml`: on a `vX.Y.Z` tag (or manually) runs CI and creates a GitHub Release with the exe and `.sha256`. The version comes from `__version__` in `zwiftclick/__init__.py`; the tag must equal `v<__version__>`.
- `.github/workflows/codeql.yml`: CodeQL for Python (weekly, push, PR). `.github/dependabot.yml`: weekly updates for Actions and pip.
- New release: bump `__version__`, commit, `git tag vX.Y.Z`, `git push origin vX.Y.Z`. The released commit must be on `main`; the release includes a build provenance attestation.
- Hardening rules: pin every action to a full commit SHA (with a `# vX.Y.Z` trailer), keep `permissions: {}` at workflow level and grant per job, use `persist-credentials: false`, pass `${{ }}` values to shell scripts through `env:`.
- Dependencies: edit `requirements.in`, then run `pip-compile --generate-hashes --allow-unsafe --strip-extras --output-file requirements.txt requirements.in` (Python 3.12, Windows). CI installs with `--require-hashes`.
- The smoke test opens a real Tk window, so it works on `windows-latest` only while the runner has a desktop. If CI fails, start with that step.

## Pitfalls

- `CTkToplevel.geometry()` scales width and height by DPI but not the `+x+y` position. `Dropdown.open()` recalculates it by hand.
- The native Tk menu (`CTkOptionMenu`) does not scroll with the mouse wheel, hence the custom `Dropdown`.
- Changing the look of a `CTkFrame` with children after `root.destroy()` raises `TclError`. `Application._poll` stops processing events once `_closing` is set.
- Keys reach programs running as administrator only if the mapper also runs as administrator (UIPI).
- The exe is not signed: SmartScreen will show a warning, and antivirus products sometimes flag PyInstaller files as false positives.
