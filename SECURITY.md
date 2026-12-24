# Security Policy

## Supported versions

Only the latest release receives fixes.

## Reporting a vulnerability

Please do not open a public issue for security problems. Use GitHub's private reporting instead: open the repository's **Security** tab and choose **Report a vulnerability**. You can expect an initial answer within a few days.

## Verifying a download

Every release asset comes with a SHA-256 checksum (`.sha256` file) and a build provenance attestation created by the release workflow. To verify that a file was built by this repository's workflow:

```powershell
gh attestation verify ZwiftClickMapper-vX.Y.Z-windows-x64.exe --repo TomResz/ZwiftClick
```

## What the app does

- Talks over Bluetooth LE to a paired Zwift Click and sends keyboard input to Windows.
- Listens on `127.0.0.1:47811` only, to bring an already running instance to the front.
- Stores settings in `%APPDATA%\ZwiftClickMapper\config.json`.
- Makes no network connections and collects no data.
