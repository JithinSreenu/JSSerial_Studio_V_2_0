# JSSerial Studio v2.0

Multi-port serial monitor built with a Sci-Fi HUD interface, 32 themes, embedded offline fonts, live streaming fixes, and an Electron Windows desktop installer.

## Download Windows Installer

- **[JSSerial-Studio-Setup-2.0.0.exe (Google Drive)](https://drive.google.com/file/d/1oTh1M-ljVzI7I_76NqxDGUtjJhnA9hjD/view?usp=sharing)** — Windows x64 NSIS installer (~78 MB, accessible to anyone with the link)

> **Note:** The installer is unsigned, so Windows SmartScreen may show a warning on first run (**More info → Run anyway**).

## Features

- **Multi-Port & Simultaneous Windows** — Connect multiple serial devices (e.g., multiple Arduinos, including identical CH340/CP2102 USB-serial adapters) side-by-side in Tabs, Split H, Split V, or Grid layouts.
- **Per-Window Port & Baud Controls** — Switch COM/USB ports, baud rates (including custom rates), and frame formats (`8N1`, `7N2`, parity, flow control, DTR/RTS) directly inside each monitor window with live hot-reconnect.
- **Live Streaming & Rendering** — Immediate partial-line rendering (`Serial.print` without `\n`), clean split `\r\n` and lone `\r` handling, re-entrancy-safe control characters, background-unthrottled Electron window updates, and non-blocking tools/menus while streaming.
- **32 Themes & Expanded Fonts** — 20 Sci-Fi themes (Cyberpunk default, Matrix, etc.) and 12 Classic themes, plus bundled offline `Share Tech Mono` and `VT323` WOFF2 fonts.
- **Built-in Simulators & Tools** — Sensor, GPS NMEA, AT Modem, ANSI Menu, Boot Log, Loopback Echo, Binary Frames, and Random Bytes simulators; real-time plot, search, regex filters/highlights, triggers, macros, logging, protocol decoders, and command palette (`Ctrl+Shift+P`).

## Quick Start

### Option 1: Standalone HTML (Chrome / Edge Desktop)
Open `jsserial_studio.html` directly in Chrome or Edge desktop (uses the Web Serial API).

### Option 2: Build the Windows Desktop Installer (`.exe`)
Requires Node.js and npm:

```powershell
cd desktop
npm install
node node_modules\electron\install.js   # if npm blocks electron postinstall
npm run build
```

The NSIS installer is generated at `dist/JSSerial-Studio-Setup-2.0.0.exe`.

> **Note:** Locally built installers are unsigned, so Windows SmartScreen may show a warning on first run (**More info → Run anyway**).

### Option 3: Python Tkinter Companion
`jsserial_studio.py` is also included as a standalone Tkinter companion (uses `pyserial` if installed, or its built-in simulator fallback).

## Project Structure

- `jsserial_studio.html` — Standalone single-file Web Serial app
- `desktop/` — Electron desktop wrapper (`main.js`, `preload.js`, `index.html`, icons, `package.json`)
- `jsserial_studio.py` — Standalone Python Tkinter companion
