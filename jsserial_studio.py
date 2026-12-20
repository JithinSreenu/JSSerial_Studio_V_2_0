#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
JSSerial Studio v2.0 — Sci-Fi Multi-Port Serial Monitor & HUD Suite.

Requires : pyserial (optional — built-in simulators work without it!)
           pip install pyserial
Run      : python jsserial_studio.py
Build    : pyinstaller --onefile --windowed --name JSSerialStudio jsserial_studio.py
"""

from __future__ import annotations

import copy
import datetime as _dt
import json
import math
import os
import queue
import random
import re
import sys
import threading
import time
import tkinter as tk
from tkinter import (ttk, filedialog, messagebox, colorchooser,
                     simpledialog, font as tkfont)

try:
    import serial
    from serial.tools import list_ports
    HAVE_SERIAL = True
except Exception:
    serial = None
    list_ports = None
    HAVE_SERIAL = False


# --------------------------------------------------------------------------- #
#  DPI + NATIVE CHROME HELPERS
# --------------------------------------------------------------------------- #
def enable_dpi_awareness():
    if sys.platform == "win32":
        try:
            from ctypes import windll
            try:
                windll.shcore.SetProcessDpiAwareness(2)
            except Exception:
                windll.user32.SetProcessDPIAware()
        except Exception:
            pass


def remove_native_chrome(window) -> bool:
    """Strip OS title bar on Windows while keeping resize frame & taskbar entry."""
    window.update_idletasks()
    if sys.platform != "win32":
        return False
    try:
        import ctypes
        GA_ROOT = 2
        hwnd = ctypes.windll.user32.GetAncestor(window.winfo_id(), GA_ROOT)
        if not hwnd:
            return False
        GWL_STYLE = -16
        WS_CAPTION = 0x00C00000
        style = ctypes.windll.user32.GetWindowLongW(hwnd, GWL_STYLE)
        style &= ~WS_CAPTION
        ctypes.windll.user32.SetWindowLongW(hwnd, GWL_STYLE, style)
        SWP_NOSIZE = 0x0001
        SWP_NOMOVE = 0x0002
        SWP_NOZORDER = 0x0004
        SWP_FRAMECHANGED = 0x0020
        ctypes.windll.user32.SetWindowPos(
            hwnd, 0, 0, 0, 0, 0,
            SWP_NOSIZE | SWP_NOMOVE | SWP_NOZORDER | SWP_FRAMECHANGED)
        return True
    except Exception:
        return False


enable_dpi_awareness()

APP_NAME = "JSSerial Studio"
APP_VERSION = "2.0"
CONFIG_DIR = os.path.join(os.path.expanduser("~"), ".jsserial_studio")
CONFIG_FILE = os.path.join(CONFIG_DIR, "config_v2.json")

BAUD_RATES = ["300", "600", "1200", "2400", "4800", "9600", "14400", "19200",
              "38400", "57600", "76800", "115200", "230400", "460800",
              "921600", "1000000", "1500000", "2000000", "3000000"]
DATA_BITS = ["5", "6", "7", "8"]
PARITIES = ["None", "Even", "Odd", "Mark", "Space"]
PARITY_MAP = {"None": "N", "Even": "E", "Odd": "O", "Mark": "M", "Space": "S"}
STOP_BITS = ["1", "1.5", "2"]
FLOWS = ["None", "XON/XOFF", "RTS/CTS", "DSR/DTR"]
LINE_ENDINGS = {"None": b"", "LF": b"\n", "CR": b"\r", "CRLF": b"\r\n"}
DISPLAY_MODES = ["ASCII", "HEX", "HEX + ASCII"]
SEND_MODES = ["TEXT", "HEX", "MIX"]
TS_MODES = ["None", "HH:MM:SS", "HH:MM:SS.mmm", "Epoch (s)", "Delta (ms)"]

SIM_PORTS = [
    "SIM: Sensor Logger",
    "SIM: GPS NMEA",
    "SIM: AT Modem",
    "SIM: Loopback Echo",
]

PREFERRED_FONTS = [
    "Share Tech Mono", "JetBrains Mono", "Fira Code", "Cascadia Code",
    "Cascadia Mono", "Space Mono", "Azeret Mono", "IBM Plex Mono",
    "Source Code Pro", "VT323", "Roboto Mono", "Hack", "Ubuntu Mono",
    "Inconsolata", "Consolas", "Menlo", "Monaco", "DejaVu Sans Mono",
    "Lucida Console", "Courier New",
]

CTRL_BYTES = [
    ("NUL", b"\x00"), ("STX", b"\x02"), ("CTRL+C", b"\x03"),
    ("EOT", b"\x04"), ("ACK", b"\x06"), ("BEL", b"\x07"),
    ("TAB", b"\t"), ("LF", b"\n"), ("CR", b"\r"),
    ("CRLF", b"\r\n"), ("ESC", b"\x1b"), ("SPC", b" "),
]


# --------------------------------------------------------------------------- #
#  THEMES (32 Sci-Fi + Classic Dev Palettes — synced with HTML Studio)
# --------------------------------------------------------------------------- #
def _theme(bg, panel, fg, rx, tx, info, error, accent, group="scifi",
           accent2=None, entry_bg=None, entry_fg=None, select=None,
           border=None, button_bg=None, button_fg=None, tab_bg=None,
           tab_fg=None, tab_selected=None, tab_fg_sel=None):
    return {
        "group": group,
        "bg": bg, "panel": panel, "fg": fg,
        "entry_bg": entry_bg or panel, "entry_fg": entry_fg or fg,
        "rx": rx, "tx": tx, "info": info, "error": error,
        "accent": accent, "accent2": accent2 or rx,
        "select": select or border or panel,
        "border": border or panel,
        "button_bg": button_bg or panel, "button_fg": button_fg or fg,
        "tab_bg": tab_bg or panel, "tab_fg": tab_fg or fg,
        "tab_selected": tab_selected or bg, "tab_fg_sel": tab_fg_sel or accent,
    }


THEMES: dict[str, dict] = {
    # --- Sci-Fi Flagship ---
    "Cyberpunk": _theme("#0d0221", "#180a2b", "#e8e4ff", "#05ffa1", "#01cdfe",
                        "#fffb96", "#ff3864", "#ff2a6d", "scifi", "#01cdfe",
                        entry_bg="#231040", border="#3e1e64", select="#341d58",
                        tab_fg="#9a86c8", tab_fg_sel="#ff2a6d"),
    "Matrix": _theme("#000000", "#060e06", "#00ff41", "#00ff41", "#80ff9b",
                     "#ffd60a", "#ff0044", "#00ff41", "scifi", "#39ff14",
                     entry_bg="#0c1c0c", border="#0c4014", select="#0a4412",
                     tab_fg="#1b9e38", tab_fg_sel="#00ff41"),
    "Tron": _theme("#000814", "#001428", "#d6f2ff", "#00d4ff", "#ff9f1c",
                   "#ffcc00", "#ff3366", "#00d4ff", "scifi", "#7df9ff",
                   entry_bg="#00213e", border="#0d416b", select="#0d416b",
                   tab_fg="#4f88aa", tab_fg_sel="#00d4ff"),
    "Blade Runner": _theme("#050a0e", "#0a161d", "#d8e6e8", "#ffd89e", "#66d9e8",
                           "#ffb347", "#ff4e50", "#ff9e2c", "scifi", "#00d4aa",
                           entry_bg="#10222b", border="#1d3946", select="#1d3946",
                           tab_fg="#6a8a92", tab_fg_sel="#ff9e2c"),
    "Synthwave": _theme("#16002b", "#260047", "#ffe4ff", "#00ffcc", "#ffcc00",
                        "#ffcc00", "#ff3399", "#ff2ec4", "scifi", "#00ffcc",
                        entry_bg="#360061", border="#54127e", select="#54127e",
                        tab_fg="#aa66cc", tab_fg_sel="#ff2ec4"),
    "Neon": _theme("#100020", "#1a0033", "#f4e9ff", "#00ffff", "#ffff00",
                   "#ff00ff", "#ff3366", "#ff00ff", "scifi", "#00ffff",
                   entry_bg="#290050", border="#461d6e", select="#461d6e",
                   tab_fg="#9966bb", tab_fg_sel="#00ffff"),
    "Quantum Core": _theme("#07061a", "#100e2b", "#e0e7ff", "#67e8f9", "#c084fc",
                           "#facc15", "#fb7185", "#a855f7", "scifi", "#22d3ee",
                           entry_bg="#1a1742", border="#2e2a6d", select="#2e2a6d",
                           tab_fg="#7b82c4", tab_fg_sel="#22d3ee"),
    "Hologram": _theme("#020b14", "#061928", "#c9f2ff", "#7cefff", "#ffffff",
                       "#ffe066", "#ff5e7e", "#38e8ff", "scifi", "#78ffff",
                       entry_bg="#0b273c", border="#144463", select="#144463",
                       tab_fg="#4f90ad", tab_fg_sel="#78ffff"),
    "Event Horizon": _theme("#050406", "#0e0b10", "#f3e7dc", "#ffaa4d", "#d48cff",
                            "#ffb703", "#ff3b30", "#ff7b00", "scifi", "#b84dff",
                            entry_bg="#1a141f", border="#38293a", select="#38293a",
                            tab_fg="#998276", tab_fg_sel="#ff7b00"),
    "Hyperdrive": _theme("#020617", "#07112b", "#dbeafe", "#eff6ff", "#60a5fa",
                         "#fbbf24", "#f87171", "#3b82f6", "scifi", "#a5f3fc",
                         entry_bg="#0d1d47", border="#1c3670", select="#1c3670",
                         tab_fg="#607cb8", tab_fg_sel="#a5f3fc"),
    "Starship LCARS": _theme("#000000", "#0e0c14", "#ffdfaa", "#99ccff", "#ff9933",
                             "#ffcc66", "#ff6666", "#ff9933", "scifi", "#cc99ff",
                             entry_bg="#1a1524", border="#3d2d52", select="#3d2d52",
                             tab_fg="#a892c2", tab_fg_sel="#ffcc66"),
    "Cyber Samurai": _theme("#0a0709", "#160d11", "#f2e8eb", "#f2e8eb", "#ff5c7c",
                            "#ffd166", "#ff1f4b", "#ff1f4b", "scifi", "#ffd166",
                            entry_bg="#24141b", border="#47212f", select="#47212f",
                            tab_fg="#997480", tab_fg_sel="#ff1f4b"),
    "Cryo Lab": _theme("#071217", "#0d1e26", "#e2f7ff", "#9cf6ff", "#00f5d4",
                       "#fee440", "#ff595e", "#00f5d4", "scifi", "#4cc9f0",
                       entry_bg="#152e3a", border="#214759", select="#214759",
                       tab_fg="#6ea2b8", tab_fg_sel="#00f5d4"),
    "Reactor Core": _theme("#040a12", "#081524", "#dceeff", "#a8ff00", "#00c8ff",
                           "#ffcc00", "#ff3b3b", "#00a8ff", "scifi", "#a8ff00",
                           entry_bg="#0f233b", border="#183a5e", select="#183a5e",
                           tab_fg="#5a80a6", tab_fg_sel="#a8ff00"),
    "Nostromo": _theme("#060a05", "#0c140a", "#d4e6c4", "#c0e69a", "#ffd966",
                       "#ffcc33", "#ff5533", "#9dff20", "scifi", "#ffcc33",
                       entry_bg="#132110", border="#27461f", select="#27461f",
                       tab_fg="#7a9a62", tab_fg_sel="#9dff20"),
    "Nebula": _theme("#0b0514", "#150a24", "#e8dfff", "#e4d0ff", "#f0abfc",
                     "#facc15", "#fb7185", "#c084fc", "scifi", "#f472b6",
                     entry_bg="#201038", border="#382366", select="#382366",
                     tab_fg="#9a7ac0", tab_fg_sel="#c084fc"),
    "Mars Colony": _theme("#120806", "#1d0f0a", "#f2ddc9", "#ffd0a8", "#ffb86b",
                          "#ffcc33", "#ff4433", "#ff6b35", "scifi", "#ffb86b",
                          entry_bg="#2b160c", border="#4f2c1b", select="#4f2c1b",
                          tab_fg="#b08a6a", tab_fg_sel="#ff6b35"),
    "Ghost Protocol": _theme("#090b0d", "#12171b", "#e6f0f2", "#dfeef2", "#7ff0dd",
                             "#ffd166", "#ff5c7a", "#7ff0dd", "scifi", "#a0c8ff",
                             entry_bg="#1b2228", border="#2a3740", select="#2a3740",
                             tab_fg="#7a8a94", tab_fg_sel="#7ff0dd"),
    "Amber CRT": _theme("#160b00", "#241300", "#ffd27a", "#ffb000", "#ffe29a",
                        "#ffdd55", "#ff6a5e", "#ffb000", "scifi", "#ff8a3c",
                        entry_bg="#331a02", border="#4d2d0a", select="#6a3a00",
                        tab_fg="#b07a2a", tab_fg_sel="#ffb000"),
    "Void Signal": _theme("#040406", "#0b0b10", "#e8ffe0", "#c8ff00", "#00ffd5",
                          "#ffe600", "#ff2e63", "#c8ff00", "scifi", "#00ffd5",
                          entry_bg="#14141d", border="#262936", select="#263020",
                          tab_fg="#75827a", tab_fg_sel="#c8ff00"),
    # --- Classic Dev ---
    "Dracula": _theme("#282a36", "#21222c", "#f8f8f2", "#50fa7b", "#8be9fd",
                      "#f1fa8c", "#ff5555", "#bd93f9", "classic", "#ff79c6",
                      entry_bg="#343746", border="#44475a", select="#44475a",
                      tab_fg="#8b93b1", tab_fg_sel="#bd93f9"),
    "Tokyo Night": _theme("#1a1b26", "#16161e", "#c0caf5", "#9ece6a", "#7dcfff",
                          "#e0af68", "#f7768e", "#7aa2f7", "classic", "#bb9af7",
                          entry_bg="#292e42", border="#2f334d", select="#343b58",
                          tab_fg="#565f89", tab_fg_sel="#7aa2f7"),
    "Catppuccin": _theme("#1e1e2e", "#181825", "#cdd6f4", "#a6e3a1", "#89dceb",
                         "#f9e2af", "#f38ba8", "#cba6f7", "classic", "#89b4fa",
                         entry_bg="#313244", border="#45475a", select="#45475a",
                         tab_fg="#7f849c", tab_fg_sel="#cba6f7"),
    "Nord": _theme("#2e3440", "#353c4a", "#eceff4", "#a3be8c", "#88c0d0",
                   "#ebcb8b", "#bf616a", "#88c0d0", "classic", "#81a1c1",
                   entry_bg="#3b4252", border="#434c5e", select="#434c5e",
                   tab_fg="#a3b1c2", tab_fg_sel="#88c0d0"),
    "Monokai": _theme("#272822", "#1e1f1c", "#f8f8f2", "#a6e22e", "#66d9ef",
                      "#e6db74", "#f92672", "#a6e22e", "classic", "#fd971f",
                      entry_bg="#2f302a", border="#3e3d32", select="#49483e",
                      tab_fg="#a6a692", tab_fg_sel="#a6e22e"),
    "Gruvbox": _theme("#282828", "#1d2021", "#ebdbb2", "#b8bb26", "#83a598",
                      "#fabd2f", "#fb4934", "#fabd2f", "classic", "#83a598",
                      entry_bg="#3c3836", border="#504945", select="#504945",
                      tab_fg="#a89984", tab_fg_sel="#fabd2f"),
    "Solarized Dark": _theme("#002b36", "#073642", "#eee8d5", "#859900", "#268bd2",
                             "#b58900", "#dc322f", "#268bd2", "classic", "#2aa198",
                             entry_bg="#0a4553", border="#0e4a5a", select="#274642",
                             tab_fg="#586e75", tab_fg_sel="#268bd2"),
    "GitHub Dark": _theme("#0d1117", "#161b22", "#c9d1d9", "#7ee787", "#58a6ff",
                          "#d29922", "#f85149", "#58a6ff", "classic", "#d2a8ff",
                          entry_bg="#1f2630", border="#30363d", select="#1f4275",
                          tab_fg="#8b949e", tab_fg_sel="#58a6ff"),
    "High Contrast": _theme("#000000", "#000000", "#ffffff", "#6bff8f", "#66ffff",
                            "#ffff66", "#ff6b6b", "#ffff66", "classic", "#66ffff",
                            entry_bg="#141414", border="#666666", select="#555555",
                            tab_fg="#b3b3b3", tab_fg_sel="#ffff66"),
    "Gruvbox Light": _theme("#fbf1c7", "#ebdbb2", "#282828", "#79740e", "#076678",
                            "#b57614", "#9d0006", "#af3a03", "classic", "#076678",
                            entry_bg="#f2e5bc", border="#d5c4a1", select="#e3d5ad",
                            tab_fg="#6d654f", tab_fg_sel="#af3a03"),
    "Solarized Light": _theme("#fdf6e3", "#eee8d5", "#073642", "#586e75", "#268bd2",
                              "#b58900", "#dc322f", "#268bd2", "classic", "#d33682",
                              entry_bg="#e4ddcb", border="#d6cdb8", select="#dcd6c1",
                              tab_fg="#657b83", tab_fg_sel="#268bd2"),
    "Paper Light": _theme("#ffffff", "#f6f8fa", "#1f2328", "#0a7d00", "#0b57d0",
                          "#9a6700", "#cf222e", "#0969da", "classic", "#8250df",
                          entry_bg="#eef1f4", border="#d0d7de", select="#add6ff",
                          tab_fg="#59636e", tab_fg_sel="#0969da"),
}


# --------------------------------------------------------------------------- #
#  CONFIG
# --------------------------------------------------------------------------- #
DEFAULT_CONFIG = {
    "theme": "Cyberpunk",
    "custom_colors": {},
    "font_family": "Consolas",
    "font_size": 11,
    "max_lines": 5000,
    "timestamp_mode": "HH:MM:SS.mmm",
    "display_mode": "ASCII",
    "show_control": False,
    "show_tx": True,
    "autoscroll": True,
    "smart_autoscroll": True,
    "line_ending": "CRLF",
    "send_mode": "TEXT",
    "send_on_enter": True,
    "auto_reconnect": True,
    "clear_on_connect": False,
    "sidebar_open": True,
    "sidebar_tab": "Send",
    "view_mode": "tabs",
    "last_port": "SIM: Sensor Logger",
    "last_baud": "115200",
    "history": [],
    "highlight_rules": [
        {"pattern": r"(?i)\b(error|err|fail|fault|panic)\b", "color": "#ff3864", "bg": "", "bold": True},
        {"pattern": r"(?i)\bwarn(ing)?\b", "color": "#fffb96", "bg": "", "bold": False},
        {"pattern": r"(?i)\b(ok|ready|pass|done)\b", "color": "#05ffa1", "bg": "", "bold": False},
    ],
    "triggers": [
        {"pattern": r"(?i)\berr(or)?\b", "reply": "", "bell": True, "enabled": False},
    ],
    "macros": [
        {"name": "AT", "script": "send AT"},
        {"name": "Status", "script": "send ATI\ndelay 150\nsend AT+CSQ"},
        {"name": "Reset", "script": "sendhex 03\ndelay 200\nsend AT"},
        {"name": "Help", "script": "send help"},
    ],
}


def load_config() -> dict:
    cfg = copy.deepcopy(DEFAULT_CONFIG)
    try:
        with open(CONFIG_FILE, "r", encoding="utf-8") as fh:
            data = json.load(fh)
            cfg.update(data)
    except Exception:
        pass
    if cfg.get("theme") not in THEMES:
        cfg["theme"] = "Cyberpunk"
    return cfg


def save_config(cfg: dict) -> None:
    try:
        os.makedirs(CONFIG_DIR, exist_ok=True)
        with open(CONFIG_FILE, "w", encoding="utf-8") as fh:
            json.dump(cfg, fh, indent=2)
    except Exception:
        pass


# --------------------------------------------------------------------------- #
#  BYTE / CRC / FORMATTING HELPERS
# --------------------------------------------------------------------------- #
def parse_hex(text: str) -> bytes:
    text = text.strip()
    if not text:
        return b""
    tokens = re.split(r"[\s,;:]+", text)
    if all(re.fullmatch(r"(0[xX])?[0-9a-fA-F]{1,2}", tok) for tok in tokens if tok):
        return bytes(int(tok, 16) for tok in tokens if tok)
    clean = re.sub(r"[^0-9a-fA-F]", "", text)
    if len(clean) % 2:
        clean = "0" + clean
    try:
        return bytes.fromhex(clean)
    except ValueError:
        return b""


def parse_mixed(text: str) -> bytes:
    """Parse mixed input: e.g. \"AT\" 0x0D 0x0A \\r\\n 0b1010 65."""
    tokens = re.findall(r'"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'|\\[nrt0]|[^\s,;]+', text)
    out = bytearray()
    esc = {"n": 10, "r": 13, "t": 9, "0": 0}
    for t in tokens:
        if t[0] in ('"', "'") and len(t) >= 2:
            body = t[1:-1].encode("utf-8").decode("unicode_escape")
            out.extend(body.encode("latin-1", errors="ignore"))
        elif t.startswith("\\") and len(t) == 2 and t[1] in esc:
            out.append(esc[t[1]])
        elif re.fullmatch(r"0[xX][0-9a-fA-F]+", t):
            out.append(int(t, 16) & 0xFF)
        elif re.fullmatch(r"0[bB][01]+", t):
            out.append(int(t, 2) & 0xFF)
        elif t.isdigit():
            out.append(int(t) & 0xFF)
        else:
            out.extend(t.encode("utf-8"))
    return bytes(out)


def fmt_bytes(n: float) -> str:
    if n < 1024:
        return f"{int(n)} B"
    if n < 1048576:
        return f"{n / 1024:.1f} kB"
    return f"{n / 1048576:.2f} MB"


def crc8(data: bytes, poly=0x07, init=0x00) -> int:
    crc = init
    for b in data:
        crc ^= b
        for _ in range(8):
            crc = ((crc << 1) ^ poly) & 0xFF if (crc & 0x80) else (crc << 1) & 0xFF
    return crc


def crc16_modbus(data: bytes) -> int:
    crc = 0xFFFF
    for b in data:
        crc ^= b
        for _ in range(8):
            crc = ((crc >> 1) ^ 0xA001) if (crc & 1) else (crc >> 1)
    return crc & 0xFFFF


def crc16_ccitt(data: bytes) -> int:
    crc = 0xFFFF
    for b in data:
        crc ^= b << 8
        for _ in range(8):
            crc = ((crc << 1) ^ 0x1021) & 0xFFFF if (crc & 0x8000) else (crc << 1) & 0xFFFF
    return crc & 0xFFFF


def compute_checksums(data: bytes) -> list[tuple[str, str, str]]:
    import zlib
    s8 = sum(data) & 0xFF
    x8 = 0
    for b in data:
        x8 ^= b
    lrc = (-s8) & 0xFF
    c8 = crc8(data)
    c16m = crc16_modbus(data)
    c16c = crc16_ccitt(data)
    c32 = zlib.crc32(data) & 0xFFFFFFFF
    return [
        ("SUM8 raw", f"{s8:02X}", str(s8)),
        ("LRC / SUM8 comp", f"{lrc:02X}", str(lrc)),
        ("XOR8", f"{x8:02X}", str(x8)),
        ("CRC8 (0x07)", f"{c8:02X}", str(c8)),
        ("CRC16 Modbus", f"{c16m & 0xFF:02X} {c16m >> 8:02X}", f"0x{c16m:04X}"),
        ("CRC16 CCITT", f"{c16c >> 8:02X} {c16c & 0xFF:02X}", f"0x{c16c:04X}"),
        ("CRC32 IEEE", f"{c32:08X}", str(c32)),
    ]


def is_dark(hex_color: str) -> bool:
    h = hex_color.lstrip("#")
    if len(h) != 6:
        return True
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    return (0.2126 * r + 0.7152 * g + 0.0722 * b) < 140


def pick_best_font(families: list[str], preferred: str) -> str:
    fset = {f.lower(): f for f in families}
    if preferred and preferred.lower() in fset:
        return fset[preferred.lower()]
    for name in PREFERRED_FONTS:
        if name.lower() in fset:
            return fset[name.lower()]
    return "TkFixedFont"


def ordered_font_list() -> list[str]:
    all_f = sorted(set(tkfont.families()))
    fmap = {f.lower(): f for f in all_f}
    top = [fmap[n.lower()] for n in PREFERRED_FONTS if n.lower() in fmap]
    top_set = {t.lower() for t in top}
    rest = [f for f in all_f if f.lower() not in top_set]
    return top + rest


def apply_theme_style(root, style: ttk.Style, th: dict) -> None:
    root.configure(bg=th["bg"])
    style.theme_use("clam")
    fg_on_accent = "#050505" if not is_dark(th["accent"]) else "#ffffff"
    style.configure(".",
                    background=th["panel"], foreground=th["fg"],
                    fieldbackground=th["entry_bg"], bordercolor=th["border"],
                    troughcolor=th["bg"], focuscolor=th["accent"],
                    selectbackground=th["select"], selectforeground=th["fg"])
    style.configure("TFrame", background=th["panel"])
    style.configure("Dark.TFrame", background=th["bg"])
    style.configure("TLabel", background=th["panel"], foreground=th["fg"])
    style.configure("Accent.TLabel", background=th["panel"], foreground=th["accent"])
    style.configure("Muted.TLabel", background=th["panel"], foreground=th["tab_fg"])
    style.configure("TButton", background=th["button_bg"], foreground=th["button_fg"],
                    borderwidth=1, relief="flat", padding=(7, 4))
    style.map("TButton",
              background=[("active", th["accent"]), ("pressed", th["accent"])],
              foreground=[("active", fg_on_accent), ("pressed", fg_on_accent)])
    style.configure("Accent.TButton", background=th["accent"], foreground=fg_on_accent)
    style.map("Accent.TButton",
              background=[("active", th["accent2"])],
              foreground=[("active", "#050505" if not is_dark(th["accent2"]) else "#ffffff")])
    style.configure("TCheckbutton", background=th["panel"], foreground=th["fg"])
    style.map("TCheckbutton", background=[("active", th["panel"])])
    style.configure("TEntry", fieldbackground=th["entry_bg"],
                    foreground=th["entry_fg"], insertcolor=th["fg"])
    style.configure("TCombobox", fieldbackground=th["entry_bg"],
                    background=th["button_bg"], foreground=th["entry_fg"],
                    arrowcolor=th["accent"])
    style.map("TCombobox",
              fieldbackground=[("readonly", th["entry_bg"])],
              foreground=[("readonly", th["entry_fg"])])
    style.configure("TMenubutton", background=th["button_bg"], foreground=th["button_fg"])
    style.configure("Vertical.TScrollbar", background=th["button_bg"],
                    troughcolor=th["bg"], arrowcolor=th["accent"])
    style.configure("Horizontal.TScrollbar", background=th["button_bg"],
                    troughcolor=th["bg"], arrowcolor=th["accent"])
    style.configure("Treeview", background=th["entry_bg"], foreground=th["entry_fg"],
                    fieldbackground=th["entry_bg"], borderwidth=0)
    style.configure("Treeview.Heading", background=th["panel"], foreground=th["accent"])
    style.map("Treeview", background=[("selected", th["accent"])],
              foreground=[("selected", fg_on_accent)])
    root.option_add("*TCombobox*Listbox.background", th["entry_bg"])
    root.option_add("*TCombobox*Listbox.foreground", th["entry_fg"])
    root.option_add("*TCombobox*Listbox.selectBackground", th["accent"])
    root.option_add("*TCombobox*Listbox.selectForeground", fg_on_accent)


# --------------------------------------------------------------------------- #
#  BUILT-IN SIMULATED SERIAL DEVICE (works even without pyserial!)
# --------------------------------------------------------------------------- #
class SimSerial:
    """Drop-in minimal replacement for serial.Serial for testing & demos."""

    def __init__(self, kind: str):
        self.kind = kind
        self.is_open = True
        self.dtr = True
        self.rts = True
        self._buf = bytearray()
        self._lock = threading.Lock()
        self._temp = 22.4
        self._hum = 48.0
        self._press = 1013.2
        self._n = 0
        self._t0 = time.time()
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._gen_loop, daemon=True)
        self._thread.start()

    @property
    def in_waiting(self) -> int:
        with self._lock:
            return len(self._buf)

    def _push(self, s: str | bytes):
        data = s.encode("utf-8") if isinstance(s, str) else s
        with self._lock:
            self._buf.extend(data)

    def read(self, size: int = 1) -> bytes:
        deadline = time.time() + 0.05
        while self.is_open and time.time() < deadline:
            with self._lock:
                if self._buf:
                    out = bytes(self._buf[:size])
                    del self._buf[:size]
                    return out
            time.sleep(0.01)
        return b""

    def write(self, data: bytes) -> int:
        txt = data.decode("utf-8", errors="ignore").strip()
        if self.kind == "SIM: Loopback Echo":
            self._push(data)
        elif self.kind == "SIM: AT Modem":
            u = txt.upper()
            if not u or u in ("AT", "ATE0", "ATE1", "ATZ"):
                self._push("OK\r\n")
            elif u == "ATI":
                self._push("JSSerial Studio Modem\r\nModel: SIM-2026\r\nOK\r\n")
            elif u == "AT+CSQ":
                self._push(f"+CSQ: {random.randint(15, 29)},0\r\nOK\r\n")
            elif u == "AT+VERSION":
                self._push("FW v2.0.4-scifi\r\nOK\r\n")
            else:
                self._push("ERROR\r\n")
        elif self.kind == "SIM: Sensor Logger":
            c = txt.lower()
            if c == "help":
                self._push("commands: help | who | ping\r\n")
            elif c == "who":
                self._push("JSSerial SIM Sensor Node 0x5A17\r\n")
            elif c == "ping":
                self._push("PONG ok\r\n")
        return len(data)

    def _gen_loop(self):
        if self.kind == "SIM: Sensor Logger":
            self._push("JSSerial Studio · simulated sensor logger v2.0\r\n")
            self._push("Type 'help', 'who', or 'ping'\r\n")
        elif self.kind == "SIM: AT Modem":
            self._push("^READY\r\n")
        elif self.kind == "SIM: Loopback Echo":
            self._push("echo ready — send any text or hex\r\n")

        while not self._stop.is_set() and self.is_open:
            if self.kind == "SIM: Sensor Logger":
                self._temp = max(16.0, min(36.0, self._temp + random.uniform(-0.5, 0.55)))
                self._hum = max(25.0, min(92.0, self._hum + random.uniform(-1.4, 1.5)))
                self._press = max(995.0, min(1028.0, self._press + random.uniform(-0.3, 0.3)))
                self._n += 1
                if self._n % 18 == 0 and self._temp > 25.0:
                    self._push(f"WARN: temp high ({self._temp:.1f}C)\r\n")
                elif self._n % 42 == 0:
                    self._push("ERROR: sensor 3 timeout (0x2A)\r\n")
                else:
                    self._push(f"temp:{self._temp:.1f},hum:{self._hum:.1f},press:{self._press:.1f}\r\n")
                self._stop.wait(0.45)
            elif self.kind == "SIM: GPS NMEA":
                now = _dt.datetime.utcnow()
                tstr = now.strftime("%H%M%S.00")
                lat = 4807.038 + 0.002 * math.sin(time.time() * 0.2)
                lon = 1131.000 + 0.002 * math.cos(time.time() * 0.2)
                body = f"GPGGA,{tstr},{lat:08.3f},N,{lon:09.3f},E,1,09,0.9,545.4,M,46.9,M,,"
                ck = 0
                for ch in body:
                    ck ^= ord(ch)
                self._push(f"${body}*{ck:02X}\r\n")
                self._stop.wait(1.0)
            else:
                self._stop.wait(0.5)

    def send_break(self, duration=0.25):
        self._push(f"[sim break {int(duration * 1000)} ms]\r\n")

    def reset_input_buffer(self):
        with self._lock:
            self._buf.clear()

    def reset_output_buffer(self):
        pass

    def close(self):
        self.is_open = False
        self._stop.set()


# --------------------------------------------------------------------------- #
#  STYLED DIALOG BASE
# --------------------------------------------------------------------------- #
class StyledDialog(tk.Toplevel):
    def __init__(self, app, title: str, resizable: bool = False):
        super().__init__(app)
        self.app = app
        self._drag_x = self._drag_y = None
        self.transient(app)
        self.configure(bg=app.theme["panel"],
                       highlightbackground=app.theme["accent"],
                       highlightthickness=1)
        self.update_idletasks()
        if not remove_native_chrome(self):
            self.overrideredirect(True)

        self._accent_bar = tk.Frame(self, height=2, bg=app.theme["accent"])
        self._accent_bar.pack(fill="x", side="top")

        self._titlebar = tk.Frame(self, height=36, bg=app.theme["panel"])
        self._titlebar.pack(fill="x", side="top")
        self._titlebar.pack_propagate(False)

        self._title_lbl = tk.Label(
            self._titlebar, text=title,
            bg=app.theme["panel"], fg=app.theme["accent"],
            font=(app.cfg["font_family"], 11, "bold"))
        self._title_lbl.pack(side="left", padx=14)

        self._close_lbl = tk.Label(
            self._titlebar, text="✕", cursor="hand2",
            bg=app.theme["panel"], fg=app.theme["fg"],
            font=(app.cfg["font_family"], 11), padx=14)
        self._close_lbl.pack(side="right", fill="y")
        self._close_lbl.bind("<Button-1>", lambda e: self._close_dlg())
        self._close_lbl.bind("<Enter>", lambda e: self._close_lbl.configure(
            bg=app.theme["error"], fg="#ffffff"))
        self._close_lbl.bind("<Leave>", lambda e: self._close_lbl.configure(
            bg=app.theme["panel"], fg=app.theme["fg"]))

        for w in (self._titlebar, self._title_lbl):
            w.bind("<Button-1>", self._drag_start)
            w.bind("<B1-Motion>", self._drag_move)

        self._divider = tk.Frame(self, height=1, bg=app.theme["border"])
        self._divider.pack(fill="x", side="top")

        self.body = tk.Frame(self, bg=app.theme["panel"])
        self.body.pack(fill="both", expand=True)

        self.bind("<Escape>", lambda e: self._close_dlg())
        self.protocol("WM_DELETE_WINDOW", self._close_dlg)
        self.resizable(resizable, resizable)

    def _close_dlg(self):
        self.destroy()

    def _drag_start(self, event):
        self._drag_x = event.x_root - self.winfo_x()
        self._drag_y = event.y_root - self.winfo_y()

    def _drag_move(self, event):
        if self._drag_x is not None:
            self.geometry(f"+{event.x_root - self._drag_x}+{event.y_root - self._drag_y}")

    def center_on_parent(self):
        self.update_idletasks()
        app = self.app
        px, py = app.winfo_rootx(), app.winfo_rooty()
        pw, ph = app.winfo_width(), app.winfo_height()
        w, h = self.winfo_width(), self.winfo_height()
        self.geometry(f"+{max(0, px + (pw - w) // 2)}+{max(0, py + (ph - h) // 2)}")

    def _apply_titlebar_theme(self):
        th = self.app.theme
        fam = self.app.cfg["font_family"]
        self.configure(bg=th["panel"], highlightbackground=th["accent"])
        self._accent_bar.configure(bg=th["accent"])
        self._titlebar.configure(bg=th["panel"])
        self._title_lbl.configure(bg=th["panel"], fg=th["accent"], font=(fam, 11, "bold"))
        self._close_lbl.configure(bg=th["panel"], fg=th["fg"], font=(fam, 11))
        self._divider.configure(bg=th["border"])
        self.body.configure(bg=th["panel"])


# --------------------------------------------------------------------------- #
#  TITLE BAR (with neon accent stripe & double-click maximize)
# --------------------------------------------------------------------------- #
class TitleBar(tk.Frame):
    def __init__(self, master, app):
        super().__init__(master, height=42)
        self.app = app
        self.pack_propagate(False)
        self._build()
        self.apply_theme()

    def _build(self):
        self.accent_line = tk.Frame(self, height=2)
        self.accent_line.pack(side="top", fill="x")

        inner = self.inner = tk.Frame(self)
        inner.pack(fill="both", expand=True)

        self.logo = tk.Canvas(inner, width=34, height=34, highlightthickness=0, bd=0)
        self.logo.pack(side="left", padx=(10, 6), pady=3)

        self.name_js = tk.Label(inner, text="JS", anchor="w")
        self.name_js.pack(side="left")
        self.name_rest = tk.Label(inner, text="Serial Studio", anchor="w")
        self.name_rest.pack(side="left", padx=(0, 8))
        self.badge_ver = tk.Label(inner, text=f"v{APP_VERSION}", padx=5, pady=1)
        self.badge_ver.pack(side="left", padx=(0, 12))

        self.btn_close = tk.Label(inner, text="✕", cursor="hand2")
        self.btn_close.pack(side="right", padx=1)
        self.btn_close.bind("<Button-1>", lambda e: self.app._close())
        self.btn_close.bind("<Enter>", lambda e: self._hover_win(self.btn_close, "close", True))
        self.btn_close.bind("<Leave>", lambda e: self._hover_win(self.btn_close, "close", False))

        self.btn_max = tk.Label(inner, text="□", cursor="hand2")
        self.btn_max.pack(side="right", padx=1)
        self.btn_max.bind("<Button-1>", lambda e: self.app._toggle_max())
        self.btn_max.bind("<Enter>", lambda e: self._hover_win(self.btn_max, "normal", True))
        self.btn_max.bind("<Leave>", lambda e: self._hover_win(self.btn_max, "normal", False))

        self.btn_min = tk.Label(inner, text="─", cursor="hand2")
        self.btn_min.pack(side="right", padx=1)
        self.btn_min.bind("<Button-1>", lambda e: self.app._minimize())
        self.btn_min.bind("<Enter>", lambda e: self._hover_win(self.btn_min, "normal", True))
        self.btn_min.bind("<Leave>", lambda e: self._hover_win(self.btn_min, "normal", False))

        self._divider = tk.Frame(self, height=1)
        self._divider.pack(side="bottom", fill="x")

        for w in (self, inner, self.logo, self.name_js, self.name_rest, self.badge_ver):
            w.bind("<Button-1>", self._drag_start)
            w.bind("<B1-Motion>", self._drag_move)
            w.bind("<Double-Button-1>", lambda e: self.app._toggle_max())

    def _hover_win(self, widget, kind, on):
        th = self.app.theme
        if not on:
            widget.configure(bg=th["panel"], fg=th["fg"])
        elif kind == "close":
            widget.configure(bg=th["error"], fg="#ffffff")
        else:
            fg = "#050505" if not is_dark(th["accent"]) else "#ffffff"
            widget.configure(bg=th["accent"], fg=fg)

    def _drag_start(self, event):
        self.app._drag_x = event.x_root - self.app.winfo_x()
        self.app._drag_y = event.y_root - self.winfo_y()

    def _drag_move(self, event):
        if hasattr(self.app, "_drag_x"):
            self.app.geometry(f"+{event.x_root - self.app._drag_x}+{event.y_root - self.app._drag_y}")

    def _draw_logo(self):
        th = self.app.theme
        c = self.logo
        c.configure(bg=th["panel"])
        c.delete("all")
        cx, cy, r = 17, 17, 14
        pts = [(cx + r * math.cos(math.pi / 2 + i * math.pi / 3),
                cy + r * math.sin(math.pi / 2 + i * math.pi / 3)) for i in range(6)]
        c.create_polygon([v for p in pts for v in p], outline=th["accent"], fill=th["bg"], width=2)
        r2 = 9
        pts2 = [(cx + r2 * math.cos(math.pi / 2 + i * math.pi / 3),
                 cy + r2 * math.sin(math.pi / 2 + i * math.pi / 3)) for i in range(6)]
        c.create_polygon([v for p in pts2 for v in p], outline=th["accent2"], fill="", width=1)
        c.create_text(cx, cy + 1, text="JS", fill=th["rx"],
                      font=(self.app.cfg["font_family"], 8, "bold"))
        c.create_oval(25, 3, 29, 7, fill=th["info"], outline="")

    def apply_theme(self):
        th = self.app.theme
        fam = self.app.cfg["font_family"]
        self.configure(bg=th["panel"])
        self.inner.configure(bg=th["panel"])
        self.accent_line.configure(bg=th["accent"])
        self._divider.configure(bg=th["border"])
        self.name_js.configure(bg=th["panel"], fg=th["accent"], font=(fam, 13, "bold"))
        self.name_rest.configure(bg=th["panel"], fg=th["fg"], font=(fam, 13))
        self.badge_ver.configure(bg=th["entry_bg"], fg=th["accent2"], font=(fam, 8, "bold"))
        for w in (self.btn_close, self.btn_max, self.btn_min):
            w.configure(bg=th["panel"], fg=th["fg"], font=(fam, 11), padx=12, pady=6)
        self._draw_logo()


# --------------------------------------------------------------------------- #
#  ACTION BAR (with Theme, Font, HUD Panel, Palette & Split/Tabs toggles)
# --------------------------------------------------------------------------- #
class ActionBar(tk.Frame):
    def __init__(self, master, app):
        super().__init__(master)
        self.app = app
        self._menu_btns: list[tuple[tk.Label, tk.Menu]] = []
        self._action_btns: list[tk.Label] = []
        self._view_btns: list[tuple[tk.Label, str]] = []
        self._seps: list[tk.Frame] = []
        self._build()
        self.apply_theme()

    def _build(self):
        self.file_menu = self._mkmenu_file()
        self.view_menu = self._mkmenu_view()
        self.theme_menu = self._mkmenu_themes()
        self.font_menu = self._mkmenu_fonts()
        self.conn_menu = self._mkmenu_conn()
        self.tools_menu = self._mkmenu_tools()
        self.help_menu = self._mkmenu_help()

        for label, menu in (("File", self.file_menu),
                            ("View", self.view_menu),
                            ("Theme ▾", self.theme_menu),
                            ("Font ▾", self.font_menu),
                            ("Connection", self.conn_menu),
                            ("Tools", self.tools_menu),
                            ("Help", self.help_menu)):
            btn = tk.Label(self, text=label, cursor="hand2", padx=9, pady=5)
            btn.pack(side="left", padx=1)
            btn.bind("<Button-1>", lambda e, m=menu, b=btn: self._popup(m, b))
            btn.bind("<Enter>", lambda e, b=btn: self._hover(b, True))
            btn.bind("<Leave>", lambda e, b=btn: self._hover(b, False))
            self._menu_btns.append((btn, menu))

        self._spacer = tk.Frame(self)
        self._spacer.pack(side="left", expand=True, fill="x")

        for name, cmd in (("⚙", lambda: PreferencesDialog(self.app)),
                          ("HUD", self.app.toggle_sidebar),
                          ("⌘K", lambda: CommandPalette(self.app)),
                          ("Plot", self.app.ensure_plot_window),
                          ("Trig", lambda: TriggersDialog(self.app)),
                          ("Rules", lambda: RulesDialog(self.app)),
                          ("Macros", lambda: MacrosDialog(self.app))):
            self._mkaction(name, cmd)

        self._mksep()
        self._mkview("tabs", "▤")
        self._mkview("split", "◫")
        self._mksep()

        for name, cmd in (("⟳", self.app.refresh_ports),
                          ("Disconnect", self.app.disconnect_all),
                          ("Connect", self.app.connect_all),
                          ("＋ New", self.app.new_tab)):
            self._mkaction(name, cmd)

    def _hover(self, b, on):
        th = self.app.theme
        if on:
            fg = "#050505" if not is_dark(th["accent"]) else "#ffffff"
            b.configure(bg=th["accent"], fg=fg)
        else:
            b.configure(bg=th["panel"], fg=th["fg"])

    def _mksep(self):
        sep = tk.Frame(self, width=1)
        sep.pack(side="right", fill="y", padx=5, pady=6)
        self._seps.append(sep)

    def _mkaction(self, text, cmd):
        btn = tk.Label(self, text=text, cursor="hand2", padx=8, pady=5)
        btn.pack(side="right", padx=1)
        btn.bind("<Button-1>", lambda e: cmd())
        btn.bind("<Enter>", lambda e, b=btn: self._hover(b, True))
        btn.bind("<Leave>", lambda e, b=btn: self._hover(b, False))
        self._action_btns.append(btn)

    def _mkview(self, mode, icon):
        btn = tk.Label(self, text=icon, cursor="hand2", padx=10, pady=5)
        btn.pack(side="right", padx=1)
        btn.bind("<Button-1>", lambda e, m=mode: self.app.set_view_mode(m))
        btn.bind("<Enter>", lambda e, b=btn, m=mode: self._view_hover(b, m, True))
        btn.bind("<Leave>", lambda e, b=btn, m=mode: self._view_hover(b, m, False))
        self._view_btns.append((btn, mode))

    def _view_hover(self, btn, mode, on):
        th = self.app.theme
        active = (self.app.view_mode == mode)
        fg_acc = "#050505" if not is_dark(th["accent"]) else "#ffffff"
        if on or active:
            btn.configure(bg=th["accent"], fg=fg_acc)
        else:
            btn.configure(bg=th["panel"], fg=th["fg"])

    def refresh_view_buttons(self):
        for btn, mode in self._view_btns:
            self._view_hover(btn, mode, False)

    def _mkmenu_themes(self):
        m = tk.Menu(self.app, tearoff=0)
        scifi = tk.Menu(m, tearoff=0)
        classic = tk.Menu(m, tearoff=0)
        for name, data in THEMES.items():
            target = scifi if data["group"] == "scifi" else classic
            target.add_radiobutton(label=name, value=name,
                                   variable=self.app.theme_var,
                                   command=self.app._on_theme_change)
        m.add_cascade(label="Sci-Fi HUD Themes", menu=scifi)
        m.add_cascade(label="Classic Dev Themes", menu=classic)
        return m

    def _mkmenu_fonts(self):
        m = tk.Menu(self.app, tearoff=0)
        m.add_command(label="Increase Size  (Ctrl++)", command=lambda: self.app._nudge_font(+1))
        m.add_command(label="Decrease Size  (Ctrl+-)", command=lambda: self.app._nudge_font(-1))
        m.add_separator()
        for fam in ordered_font_list()[:18]:
            m.add_command(label=fam, command=lambda f=fam: self.app.set_font(f))
        m.add_separator()
        m.add_command(label="More Fonts in Preferences…", command=lambda: PreferencesDialog(self.app))
        return m

    def _mkmenu_file(self):
        m = tk.Menu(self.app, tearoff=0)
        m.add_command(label="New Tab", accelerator="Ctrl+T", command=self.app.new_tab)
        m.add_command(label="Close Tab", accelerator="Ctrl+W",
                      command=lambda: self.app.close_tab(self.app.current_tab()))
        m.add_separator()
        m.add_command(label="Save Console As…", command=lambda: self.app._with_tab(lambda t: t.save_log()))
        m.add_command(label="Export Config…", command=self.app.export_config)
        m.add_command(label="Import Config…", command=self.app.import_config)
        m.add_separator()
        m.add_command(label="Quit", command=self.app._close)
        return m

    def _mkmenu_view(self):
        m = tk.Menu(self.app, tearoff=0)
        m.add_command(label="Tabs view", command=lambda: self.app.set_view_mode("tabs"))
        m.add_command(label="Split view", command=lambda: self.app.set_view_mode("split"))
        m.add_separator()
        m.add_command(label="Toggle HUD Side Panel", accelerator="Ctrl+B", command=self.app.toggle_sidebar)
        m.add_command(label="Command Palette", accelerator="Ctrl+K", command=lambda: CommandPalette(self.app))
        return m

    def _mkmenu_conn(self):
        m = tk.Menu(self.app, tearoff=0)
        m.add_command(label="Refresh Ports", command=self.app.refresh_ports)
        m.add_separator()
        m.add_command(label="Connect All", command=self.app.connect_all)
        m.add_command(label="Disconnect All", command=self.app.disconnect_all)
        return m

    def _mkmenu_tools(self):
        m = tk.Menu(self.app, tearoff=0)
        m.add_command(label="HUD Side Panel (CRC / Stats / Send)", accelerator="Ctrl+B", command=self.app.toggle_sidebar)
        m.add_command(label="Command Palette…", accelerator="Ctrl+K", command=lambda: CommandPalette(self.app))
        m.add_separator()
        m.add_command(label="Macros…", command=lambda: MacrosDialog(self.app))
        m.add_command(label="Highlight Rules…", command=lambda: RulesDialog(self.app))
        m.add_command(label="Triggers (Auto-Reply)…", command=lambda: TriggersDialog(self.app))
        m.add_command(label="Live Data Plot…", command=self.app.ensure_plot_window)
        m.add_separator()
        m.add_command(label="Preferences…", command=lambda: PreferencesDialog(self.app))
        return m

    def _mkmenu_help(self):
        m = tk.Menu(self.app, tearoff=0)
        m.add_command(label="Keyboard Shortcuts", command=self.app._show_shortcuts)
        m.add_command(label="About", command=self.app._show_about)
        return m

    def _popup(self, menu, button):
        self._style_menu(menu)
        menu.tk_popup(button.winfo_rootx(), button.winfo_rooty() + button.winfo_height() + 2)

    def _style_menu(self, menu):
        th = self.app.theme
        fam = self.app.cfg["font_family"]
        fg_acc = "#050505" if not is_dark(th["accent"]) else "#ffffff"
        menu.configure(bg=th["panel"], fg=th["fg"],
                       activebackground=th["accent"], activeforeground=fg_acc,
                       selectcolor=th["accent"], borderwidth=1, relief="flat",
                       font=(fam, 9), disabledforeground=th["tab_fg"])
        end = menu.index("end")
        if end is not None:
            for i in range(end + 1):
                try:
                    if menu.type(i) == "cascade":
                        sub = menu.entrycget(i, "menu")
                        if sub:
                            self._style_menu(self.nametowidget(sub))
                except Exception:
                    pass

    def apply_theme(self):
        th = self.app.theme
        fam = self.app.cfg["font_family"]
        self.configure(bg=th["panel"])
        self._spacer.configure(bg=th["panel"])
        for sep in self._seps:
            sep.configure(bg=th["border"])
        for btn, menu in self._menu_btns:
            btn.configure(bg=th["panel"], fg=th["fg"], font=(fam, 9))
            self._style_menu(menu)
        for btn in self._action_btns:
            btn.configure(bg=th["panel"], fg=th["fg"], font=(fam, 9))
        self.refresh_view_buttons()


# --------------------------------------------------------------------------- #
#  TAB STRIP (fixed dynamic hover theme colors + live status LED dots!)
# --------------------------------------------------------------------------- #
class TabStrip(tk.Frame):
    def __init__(self, master, app):
        super().__init__(master)
        self.app = app
        self.tabs: list[dict] = []
        self.active = None
        self._build()
        self.apply_theme()

    def _build(self):
        self.inner = tk.Frame(self)
        self.inner.pack(fill="x", padx=6, pady=2)
        self.add_btn = tk.Label(self.inner, text="＋", padx=9, pady=3, cursor="hand2")
        self.add_btn.pack(side="left")
        self.add_btn.bind("<Button-1>", lambda e: self.app.new_tab())
        self.strip = tk.Frame(self.inner)
        self.strip.pack(side="left", fill="x", expand=True)

    def add(self, tab, name):
        frame = tk.Frame(self.strip, cursor="hand2")
        frame.pack(side="left", padx=2, pady=2)
        stripe = tk.Frame(frame, height=2)
        stripe.pack(fill="x", side="top")
        row = tk.Frame(frame)
        row.pack(fill="x")
        dot = tk.Label(row, text="●", padx=5)
        dot.pack(side="left")
        name_lbl = tk.Label(row, text=name, padx=4, pady=4)
        name_lbl.pack(side="left")
        close_lbl = tk.Label(row, text="×", padx=6, pady=4, cursor="hand2")
        close_lbl.pack(side="left")
        entry = {"tab": tab, "frame": frame, "stripe": stripe, "row": row,
                 "dot": dot, "name_lbl": name_lbl, "close_lbl": close_lbl}
        self.tabs.append(entry)
        for w in (frame, row, dot, name_lbl):
            w.bind("<Button-1>", lambda e, t=tab: self.app.select_tab(t))
            w.bind("<Button-3>", lambda e, t=tab: self._context(e, t))
        close_lbl.bind("<Button-1>", lambda e, t=tab: self.app.close_tab(t))
        # FIX: Dynamic theme lookup instead of stale closure!
        close_lbl.bind("<Enter>", lambda e, l=close_lbl: l.configure(fg=self.app.theme["error"]))
        close_lbl.bind("<Leave>", lambda e: self._refresh())
        self._refresh()

    def remove(self, tab):
        for i, entry in enumerate(self.tabs):
            if entry["tab"] is tab:
                entry["frame"].destroy()
                del self.tabs[i]
                break
        self._refresh()

    def set_active(self, tab):
        self.active = tab
        self._refresh()

    def set_name(self, tab, name):
        for entry in self.tabs:
            if entry["tab"] is tab:
                entry["name_lbl"].configure(text=name)
                break

    def update_led(self, tab):
        th = self.app.theme
        for entry in self.tabs:
            if entry["tab"] is tab:
                col = th["rx"] if tab.running else th["tab_fg"]
                entry["dot"].configure(fg=col)
                break

    def _refresh(self):
        th = self.app.theme
        fam = self.app.cfg["font_family"]
        for entry in self.tabs:
            tab = entry["tab"]
            is_active = (tab is self.active)
            bg = th["tab_selected"] if is_active else th["tab_bg"]
            fg = th["tab_fg_sel"] if is_active else th["tab_fg"]
            entry["frame"].configure(bg=bg)
            entry["row"].configure(bg=bg)
            entry["stripe"].configure(bg=th["accent"] if is_active else bg)
            entry["dot"].configure(bg=bg, fg=th["rx"] if tab.running else th["tab_fg"],
                                   font=(fam, 8))
            entry["name_lbl"].configure(bg=bg, fg=fg,
                                        font=(fam, 9, "bold" if is_active else "normal"))
            entry["close_lbl"].configure(bg=bg, fg=fg, font=(fam, 10))

    def _context(self, event, tab):
        menu = tk.Menu(self, tearoff=0)
        menu.add_command(label="Rename…", command=lambda: self.app.rename_tab(tab))
        menu.add_command(label="Duplicate", command=lambda: self.app.duplicate_tab(tab))
        menu.add_separator()
        menu.add_command(label="Close", command=lambda: self.app.close_tab(tab))
        menu.add_command(label="Close Others", command=lambda: self.app.close_others(tab))
        menu.add_command(label="Close All", command=self.app.close_all)
        try:
            menu.tk_popup(event.x_root, event.y_root)
        finally:
            menu.grab_release()

    def apply_theme(self):
        th = self.app.theme
        fam = self.app.cfg["font_family"]
        self.configure(bg=th["panel"])
        self.inner.configure(bg=th["panel"])
        self.strip.configure(bg=th["panel"])
        self.add_btn.configure(bg=th["panel"], fg=th["accent"], font=(fam, 12, "bold"))
        self._refresh()


# --------------------------------------------------------------------------- #
#  SCI-FI HUD SIDEBAR (Send / Stats + Sparkline / CRC Tools / Notes)
# --------------------------------------------------------------------------- #
class HudSidebar(tk.Frame):
    TABS = ["Send", "Stats", "Tools", "Notes"]

    def __init__(self, master, app):
        super().__init__(master, width=320)
        self.app = app
        self.pack_propagate(False)
        self.active_tab = app.cfg.get("sidebar_tab", "Send")
        if self.active_tab not in self.TABS:
            self.active_tab = "Send"
        self._tab_btns: dict[str, tk.Label] = {}
        self._frames: dict[str, tk.Frame] = {}
        self._build()
        self.apply_theme()
        self.after(600, self._tick)

    def _build(self):
        self.tab_bar = tk.Frame(self)
        self.tab_bar.pack(fill="x", side="top")
        for name in self.TABS:
            b = tk.Label(self.tab_bar, text=name, cursor="hand2", padx=10, pady=6)
            b.pack(side="left")
            b.bind("<Button-1>", lambda e, n=name: self.show_tab(n))
            self._tab_btns[name] = b

        self.sep = tk.Frame(self, height=1)
        self.sep.pack(fill="x", side="top")

        self.container = tk.Frame(self)
        self.container.pack(fill="both", expand=True, padx=8, pady=8)

        self._build_send()
        self._build_stats()
        self._build_tools()
        self._build_notes()
        self.show_tab(self.active_tab)

    def _build_send(self):
        f = ttk.Frame(self.container)
        self._frames["Send"] = f
        ttk.Label(f, text="CONTROL BYTES", style="Accent.TLabel").pack(anchor="w", pady=(0, 4))
        grid = ttk.Frame(f)
        grid.pack(fill="x", pady=(0, 10))
        for idx, (label, payload) in enumerate(CTRL_BYTES):
            b = ttk.Button(grid, text=label, width=7,
                           command=lambda p=payload: self._send_ctrl(p))
            b.grid(row=idx // 3, column=idx % 3, padx=2, pady=2, sticky="ew")
        for c in range(3):
            grid.columnconfigure(c, weight=1)

        ttk.Label(f, text="MACROS", style="Accent.TLabel").pack(anchor="w", pady=(4, 4))
        self.macro_box = ttk.Frame(f)
        self.macro_box.pack(fill="x", pady=(0, 8))
        self.refresh_macros()
        ttk.Button(f, text="Edit Macros…", command=lambda: MacrosDialog(self.app)).pack(anchor="w")

        ttk.Separator(f, orient="horizontal").pack(fill="x", pady=10)
        ttk.Label(f, text="QUICK MULTI-LINE", style="Accent.TLabel").pack(anchor="w", pady=(0, 4))
        self.ml_text = tk.Text(f, height=6, wrap="none", font=self.app.small_font,
                               relief="flat", highlightthickness=1)
        self.ml_text.pack(fill="x", pady=(0, 4))
        ttk.Button(f, text="Send All Lines", style="Accent.TButton",
                   command=self._send_multiline).pack(anchor="w")

    def _build_stats(self):
        f = ttk.Frame(self.container)
        self._frames["Stats"] = f
        ttk.Label(f, text="LIVE TELEMETRY", style="Accent.TLabel").pack(anchor="w", pady=(0, 4))
        self.stat_labels: dict[str, ttk.Label] = {}
        grid = ttk.Frame(f)
        grid.pack(fill="x", pady=(0, 8))
        items = [("rx", "RX Bytes"), ("tx", "TX Bytes"), ("rate", "RX Rate"), ("peak", "RX Peak"), ("lines", "RX Lines"), ("state", "Status")]
        for i, (k, title) in enumerate(items):
            ttk.Label(grid, text=title, style="Muted.TLabel").grid(row=i, column=0, sticky="w", pady=2)
            lbl = ttk.Label(grid, text="—")
            lbl.grid(row=i, column=1, sticky="e", pady=2)
            self.stat_labels[k] = lbl
        grid.columnconfigure(1, weight=1)

        ttk.Label(f, text="THROUGHPUT SPARKLINE (B/s)", style="Accent.TLabel").pack(anchor="w", pady=(6, 4))
        self.spark = tk.Canvas(f, height=110, highlightthickness=1)
        self.spark.pack(fill="x", pady=(0, 10))

        ttk.Label(f, text="MODEM CONTROL", style="Accent.TLabel").pack(anchor="w", pady=(2, 4))
        row = ttk.Frame(f)
        row.pack(fill="x")
        ttk.Button(row, text="DTR", width=5, command=lambda: self.app._with_tab(lambda t: t.flip_dtr())).pack(side="left", padx=2)
        ttk.Button(row, text="RTS", width=5, command=lambda: self.app._with_tab(lambda t: t.flip_rts())).pack(side="left", padx=2)
        ttk.Button(row, text="Break", width=6, command=lambda: self.app._with_tab(lambda t: t.send_break())).pack(side="left", padx=2)
        ttk.Button(row, text="Reset", width=6, command=lambda: self.app._with_tab(lambda t: t.reset_counters())).pack(side="right", padx=2)

    def _build_tools(self):
        f = ttk.Frame(self.container)
        self._frames["Tools"] = f
        ttk.Label(f, text="CHECKSUM / CRC CALCULATOR", style="Accent.TLabel").pack(anchor="w", pady=(0, 4))
        self.crc_mode = tk.StringVar(value="HEX")
        mrow = ttk.Frame(f)
        mrow.pack(fill="x", pady=(0, 4))
        ttk.Radiobutton(mrow, text="HEX", value="HEX", variable=self.crc_mode, command=self._calc_crc).pack(side="left", padx=4)
        ttk.Radiobutton(mrow, text="TEXT", value="TEXT", variable=self.crc_mode, command=self._calc_crc).pack(side="left", padx=4)

        self.crc_in = tk.StringVar(value="01 03 00 00 00 0A")
        ent = ttk.Entry(f, textvariable=self.crc_in)
        ent.pack(fill="x", pady=(0, 4))
        ent.bind("<KeyRelease>", lambda e: self._calc_crc())

        self.crc_tree = ttk.Treeview(f, columns=("alg", "hex", "val"), show="headings", height=7)
        for col, w, title in (("alg", 120, "Algorithm"), ("hex", 90, "Hex"), ("val", 80, "Value")):
            self.crc_tree.heading(col, text=title)
            self.crc_tree.column(col, width=w, anchor="w")
        self.crc_tree.pack(fill="x", pady=(0, 10))
        self._calc_crc()

        ttk.Label(f, text="BASE CONVERTER", style="Accent.TLabel").pack(anchor="w", pady=(4, 4))
        self.base_in = tk.StringVar(value="255")
        bent = ttk.Entry(f, textvariable=self.base_in)
        bent.pack(fill="x", pady=(0, 4))
        bent.bind("<KeyRelease>", lambda e: self._calc_base())
        self.base_out = tk.Label(f, text="", justify="left", anchor="w", font=self.app.small_font)
        self.base_out.pack(fill="x")
        self._calc_base()

    def _build_notes(self):
        f = ttk.Frame(self.container)
        self._frames["Notes"] = f
        ttk.Label(f, text="SESSION NOTES", style="Accent.TLabel").pack(anchor="w", pady=(0, 4))
        self.notes_text = tk.Text(f, wrap="word", font=self.app.small_font, relief="flat", highlightthickness=1)
        self.notes_text.pack(fill="both", expand=True)

    def show_tab(self, name: str):
        self.active_tab = name
        self.app.cfg["sidebar_tab"] = name
        for n, frame in self._frames.items():
            if n == name:
                frame.pack(fill="both", expand=True)
            else:
                frame.pack_forget()
        self._refresh_tabs()

    def _refresh_tabs(self):
        th = self.app.theme
        fam = self.app.cfg["font_family"]
        for n, b in self._tab_btns.items():
            active = (n == self.active_tab)
            b.configure(bg=th["bg"] if active else th["panel"],
                        fg=th["accent"] if active else th["tab_fg"],
                        font=(fam, 9, "bold" if active else "normal"))

    def refresh_macros(self):
        for w in self.macro_box.winfo_children():
            w.destroy()
        for m in self.app.cfg.get("macros", []):
            ttk.Button(self.macro_box, text=m.get("name", "?"),
                       command=lambda s=m.get("script", ""): self.app._with_tab(lambda t, sc=s: t.run_macro(sc))).pack(fill="x", pady=1)

    def _send_ctrl(self, payload: bytes):
        self.app._with_tab(lambda t: t._enqueue(payload))

    def _send_multiline(self):
        raw = self.ml_text.get("1.0", "end-1c")
        lines = [ln for ln in raw.splitlines() if ln]
        tab = self.app.current_tab()
        if not tab or not tab.running:
            return
        eol = LINE_ENDINGS.get(tab.eol_var.get(), b"")
        for ln in lines:
            tab._enqueue(ln.encode("utf-8") + eol)

    def _calc_crc(self):
        raw = self.crc_in.get()
        data = parse_hex(raw) if self.crc_mode.get() == "HEX" else raw.encode("utf-8")
        self.crc_tree.delete(*self.crc_tree.get_children())
        for alg, hx, val in compute_checksums(data):
            self.crc_tree.insert("", "end", values=(alg, hx, val))

    def _calc_base(self):
        t = self.base_in.get().strip()
        if not t:
            self.base_out.configure(text="")
            return
        try:
            n = int(t, 0)
            if n < 0:
                raise ValueError()
            hx = f"0x{n:X}"
            bn = bin(n)[2:]
            bn = bn.zfill(((len(bn) + 7) // 8) * 8)
            asc = chr(n) if 32 <= n <= 126 else "—"
            self.base_out.configure(text=f"DEC  {n}\nHEX  {hx}\nBIN  {bn}\nOCT  0o{n:o}\nASC  {asc}")
        except ValueError:
            self.base_out.configure(text="Enter int / 0x / 0b / 0o")

    def _tick(self):
        if self.winfo_exists() and self.active_tab == "Stats":
            tab = self.app.current_tab()
            if tab:
                self.stat_labels["rx"].configure(text=fmt_bytes(tab.rx_bytes))
                self.stat_labels["tx"].configure(text=fmt_bytes(tab.tx_bytes))
                self.stat_labels["rate"].configure(text=f"{tab.rate:.0f} B/s")
                self.stat_labels["peak"].configure(text=f"{tab.peak_rate:.0f} B/s")
                self.stat_labels["lines"].configure(text=str(tab.rx_lines))
                self.stat_labels["state"].configure(text="ONLINE" if tab.running else "OFFLINE")
                self._draw_sparkline(tab.rate_hist)
        self.after(600, self._tick)

    def _draw_sparkline(self, hist: list[float]):
        c = self.spark
        th = self.app.theme
        c.delete("all")
        w, h = c.winfo_width(), c.winfo_height()
        if w < 20 or h < 20:
            return
        for i in range(1, 4):
            y = h * i / 4
            c.create_line(0, y, w, y, fill=th["border"])
        if len(hist) < 2:
            return
        vmax = max(10.0, max(hist))
        pts = []
        n = len(hist)
        for i, v in enumerate(hist):
            x = w * i / max(1, n - 1)
            y = h - 6 - (h - 14) * (v / vmax)
            pts.extend((x, y))
        c.create_line(*pts, fill=th["accent"], width=2)
        c.create_text(6, 4, text=f"max {vmax:.0f} B/s", anchor="nw",
                      fill=th["tab_fg"], font=self.app.small_font)

    def apply_theme(self):
        th = self.app.theme
        self.configure(bg=th["panel"])
        self.tab_bar.configure(bg=th["panel"])
        self.sep.configure(bg=th["border"])
        self.container.configure(bg=th["panel"])
        self.spark.configure(bg=th["bg"], highlightbackground=th["border"])
        self.base_out.configure(bg=th["panel"], fg=th["rx"], font=self.app.small_font)
        for tw in (self.ml_text, self.notes_text):
            tw.configure(bg=th["entry_bg"], fg=th["entry_fg"], insertbackground=th["fg"],
                         highlightbackground=th["border"], highlightcolor=th["accent"],
                         font=self.app.small_font)
        self._refresh_tabs()


# --------------------------------------------------------------------------- #
#  SERIAL TAB (Batched pump = 10x faster + Filter + MIX mode + Triggers!)
# --------------------------------------------------------------------------- #
class SerialTab(ttk.Frame):
    def __init__(self, master, app, port: str = "", baud: str = None):
        super().__init__(master)
        self.app = app
        self.cfg = app.cfg
        self.theme = app.theme
        self.name = "Port"
        self._compact = False

        self.ser = None
        self.running = False
        self.alive = True
        self._user_closed = True

        self.rxq: "queue.Queue" = queue.Queue()
        self.txq: "queue.Queue" = queue.Queue()

        self.rx_bytes = self.tx_bytes = self.rx_lines = 0
        self.rate = self.peak_rate = 0.0
        self.rate_hist: list[float] = []
        self._rate_bytes = 0
        self._rate_t = time.time()

        self._pending = bytearray()
        self._plot_buf = ""
        self._last_rx_t = 0.0
        self._last_line_t = None

        self._find_pos = "1.0"
        self._rules: list[dict] = []
        self._log_file = None
        self._repeat_on = False
        self._hist_idx = None
        self._status_msg = "Disconnected"
        self.history = self.app.cfg["history"]
        self._filter_re = None

        self._build()
        if port:
            self.port_var.set(port)
        if baud:
            self.baud_var.set(str(baud))
        self.apply_theme(self.theme)
        self._set_status("Disconnected")
        self.after(20, self._pump)

    def _build(self):
        self.columnconfigure(0, weight=1)
        self.rowconfigure(2, weight=1)

        self.conn_frame = conn = ttk.Frame(self)
        conn.grid(row=0, column=0, sticky="ew", padx=4, pady=(4, 2))

        ttk.Label(conn, text="Port").pack(side="left")
        self.port_var = tk.StringVar(value=self.cfg.get("last_port", "SIM: Sensor Logger"))
        self.port_cb = ttk.Combobox(conn, textvariable=self.port_var, width=18,
                                    state="readonly", values=SIM_PORTS)
        self.port_cb.pack(side="left", padx=(2, 3))
        ttk.Button(conn, text="⟳", width=3, command=self.app.refresh_ports).pack(side="left", padx=(0, 6))

        ttk.Label(conn, text="Baud").pack(side="left")
        self.baud_var = tk.StringVar(value=str(self.cfg.get("last_baud", "115200")))
        ttk.Combobox(conn, textvariable=self.baud_var, width=9, values=BAUD_RATES).pack(side="left", padx=(2, 6))

        ttk.Label(conn, text="Data").pack(side="left")
        self.db_var = tk.StringVar(value="8")
        ttk.Combobox(conn, textvariable=self.db_var, width=3, state="readonly", values=DATA_BITS).pack(side="left", padx=(2, 4))

        ttk.Label(conn, text="Par").pack(side="left")
        self.par_var = tk.StringVar(value="None")
        ttk.Combobox(conn, textvariable=self.par_var, width=6, state="readonly", values=PARITIES).pack(side="left", padx=(2, 4))

        ttk.Label(conn, text="Stop").pack(side="left")
        self.sb_var = tk.StringVar(value="1")
        ttk.Combobox(conn, textvariable=self.sb_var, width=4, state="readonly", values=STOP_BITS).pack(side="left", padx=(2, 4))

        ttk.Label(conn, text="Flow").pack(side="left")
        self.flow_var = tk.StringVar(value="None")
        ttk.Combobox(conn, textvariable=self.flow_var, width=9, state="readonly", values=FLOWS).pack(side="left", padx=(2, 6))

        self.conn_btn = ttk.Button(conn, text="Connect", style="Accent.TButton", command=self.toggle_connect)
        self.conn_btn.pack(side="left", padx=(2, 4))

        self.dtr_var = tk.BooleanVar(value=True)
        self.rts_var = tk.BooleanVar(value=True)
        more = ttk.Menubutton(conn, text="More ▾")
        m = tk.Menu(more, tearoff=0)
        m.add_checkbutton(label="DTR", variable=self.dtr_var, command=self._apply_dtr)
        m.add_checkbutton(label="RTS", variable=self.rts_var, command=self._apply_rts)
        m.add_separator()
        m.add_command(label="Send Break (250 ms)", command=self.send_break)
        m.add_command(label="Reset Input Buffer", command=self._reset_input)
        m.add_command(label="Reset Output Buffer", command=self._reset_output)
        more["menu"] = m
        more.pack(side="left", padx=(0, 6))

        self.led = tk.Label(conn, text="●", font=("Arial", 13))
        self.led.pack(side="left")

        self.disp_frame = disp = ttk.Frame(self)
        disp.grid(row=1, column=0, sticky="ew", padx=4, pady=2)

        ttk.Label(disp, text="View").pack(side="left")
        self.display_var = tk.StringVar(value=self.cfg["display_mode"])
        ttk.Combobox(disp, textvariable=self.display_var, width=11, state="readonly", values=DISPLAY_MODES).pack(side="left", padx=(2, 5))

        ttk.Label(disp, text="Time").pack(side="left")
        self.ts_var = tk.StringVar(value=self.cfg["timestamp_mode"])
        ttk.Combobox(disp, textvariable=self.ts_var, width=12, state="readonly", values=TS_MODES).pack(side="left", padx=(2, 5))

        self.show_tx_var = tk.BooleanVar(value=self.cfg["show_tx"])
        ttk.Checkbutton(disp, text="TX", variable=self.show_tx_var).pack(side="left", padx=2)
        self._autoscroll = tk.BooleanVar(value=self.cfg["autoscroll"])
        ttk.Checkbutton(disp, text="Scroll", variable=self._autoscroll).pack(side="left", padx=2)
        self.pause_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(disp, text="Pause", variable=self.pause_var, command=self._on_pause).pack(side="left", padx=2)
        self.log_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(disp, text="Log", variable=self.log_var, command=self._toggle_log).pack(side="left", padx=2)
        self.plot_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(disp, text="Plot", variable=self.plot_var, command=self._toggle_plot).pack(side="left", padx=2)

        ttk.Button(disp, text="Clear", width=6, command=self.clear).pack(side="left", padx=(6, 2))
        ttk.Button(disp, text="Save", width=5, command=self.save_log).pack(side="left", padx=2)

        ttk.Label(disp, text="Filter").pack(side="left", padx=(6, 2))
        self.filter_var = tk.StringVar()
        flt = ttk.Entry(disp, textvariable=self.filter_var, width=11)
        flt.pack(side="left")
        flt.bind("<KeyRelease>", lambda e: self._update_filter())

        ttk.Label(disp, text="Find").pack(side="left", padx=(6, 2))
        self.find_var = tk.StringVar()
        self.find_entry = ttk.Entry(disp, textvariable=self.find_var, width=12)
        self.find_entry.pack(side="left")
        self.find_entry.bind("<Return>", lambda e: self.find_next())
        self.find_entry.bind("<KeyRelease>", lambda e: setattr(self, "_find_pos", "1.0"))
        ttk.Button(disp, text="▶", width=2, command=self.find_next).pack(side="left", padx=2)

        tf = ttk.Frame(self)
        tf.grid(row=2, column=0, sticky="nsew", padx=4, pady=2)
        tf.columnconfigure(0, weight=1)
        tf.rowconfigure(0, weight=1)

        self.text = tk.Text(tf, wrap="none", state="disabled", undo=False,
                            font=self.app.mono_font, relief="flat",
                            borderwidth=1, highlightthickness=1)
        self.text.grid(row=0, column=0, sticky="nsew")
        vsb = ttk.Scrollbar(tf, orient="vertical", command=self.text.yview)
        vsb.grid(row=0, column=1, sticky="ns")
        hsb = ttk.Scrollbar(tf, orient="horizontal", command=self.text.xview)
        hsb.grid(row=1, column=0, sticky="ew")
        self.text.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)

        self.text.bind("<Button-3>", self._context_menu)
        self.text.bind("<MouseWheel>", self._on_wheel)
        self.text.bind("<Button-4>", self._on_wheel)
        self.text.bind("<Button-5>", self._on_wheel)
        self.text.bind("<Control-a>", lambda e: (self.text.tag_add("sel", "1.0", "end"), "break")[1])
        self.text.bind("<Control-c>", lambda e: self._copy_selection())

        send = ttk.Frame(self)
        send.grid(row=3, column=0, sticky="ew", padx=4, pady=3)
        send.columnconfigure(1, weight=1)

        self.send_mode_var = tk.StringVar(value=self.cfg.get("send_mode", "TEXT"))
        ttk.Combobox(send, textvariable=self.send_mode_var, values=SEND_MODES,
                     width=5, state="readonly").grid(row=0, column=0, padx=(0, 4))

        self.send_var = tk.StringVar()
        self.send_entry = ttk.Entry(send, textvariable=self.send_var)
        self.send_entry.grid(row=0, column=1, sticky="ew")
        self.send_entry.bind("<Return>", self._on_enter)
        self.send_entry.bind("<Up>", self._hist_up)
        self.send_entry.bind("<Down>", self._hist_down)

        self.eol_var = tk.StringVar(value=self.cfg["line_ending"])
        ttk.Combobox(send, textvariable=self.eol_var, values=list(LINE_ENDINGS),
                     width=5, state="readonly").grid(row=0, column=2, padx=3)

        ttk.Button(send, text="Send", style="Accent.TButton", command=self.send).grid(row=0, column=3, padx=2)

        self.repeat_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(send, text="Rep", variable=self.repeat_var, command=self._toggle_repeat).grid(row=0, column=4, padx=2)
        self.repeat_ms_var = tk.StringVar(value="1000")
        ttk.Entry(send, textvariable=self.repeat_ms_var, width=5).grid(row=0, column=5, padx=2)
        ttk.Label(send, text="ms").grid(row=0, column=6)

        self.status = ttk.Label(self, text="", anchor="w", style="Muted.TLabel")
        self.status.grid(row=4, column=0, sticky="ew", padx=6, pady=(0, 3))

    def _update_filter(self):
        raw = self.filter_var.get().strip()
        if not raw:
            self._filter_re = None
            return
        try:
            self._filter_re = re.compile(raw, re.IGNORECASE)
        except re.error:
            self._filter_re = re.compile(re.escape(raw), re.IGNORECASE)

    def focus_find(self):
        self.find_entry.focus_set()
        self.find_entry.selection_range(0, "end")

    def set_compact(self, compact: bool):
        if self._compact == compact:
            return
        self._compact = compact
        if compact:
            self.conn_frame.grid_remove()
            self.disp_frame.grid_remove()
        else:
            self.conn_frame.grid()
            self.disp_frame.grid()

    def apply_theme(self, th: dict):
        self.theme = th
        self.text.configure(
            background=th["bg"], foreground=th["fg"],
            insertbackground=th["accent"],
            selectbackground=th["select"], selectforeground=th["fg"],
            highlightbackground=th["border"], highlightcolor=th["accent"],
            font=self.app.mono_font)
        self.text.tag_configure("rx", foreground=th["rx"])
        self.text.tag_configure("tx", foreground=th["tx"])
        self.text.tag_configure("info", foreground=th["info"])
        self.text.tag_configure("error", foreground=th["error"])
        self.text.tag_configure("find", background=th["accent"],
                                foreground="#050505" if not is_dark(th["accent"]) else "#ffffff")
        self.reload_rules()
        self.led.configure(bg=th["panel"], foreground=th["rx"] if self.running else th["error"])

    def reload_rules(self):
        self._rules = []
        for i, rule in enumerate(self.cfg.get("highlight_rules", [])):
            try:
                rx = re.compile(rule["pattern"])
            except re.error:
                continue
            tag = f"rule{i}"
            fg = rule.get("color") or self.theme["fg"]
            bg = rule.get("bg") or self.theme["bg"]
            fnt = self.app.mono_bold if rule.get("bold") else self.app.mono_font
            self.text.tag_configure(tag, foreground=fg, background=bg, font=fnt)
            self._rules.append({"_re": rx, "tag": tag})

    def update_ports(self, ports):
        cur = self.port_var.get()
        all_ports = list(ports) + SIM_PORTS
        self.port_cb.configure(values=all_ports)
        if not cur and all_ports:
            self.port_var.set(all_ports[0])

    def toggle_connect(self):
        self.disconnect() if self.running else self.connect()

    def connect(self, quiet=False):
        if self.running:
            return
        port = self.port_var.get().strip()
        if not port:
            if not quiet:
                messagebox.showwarning(APP_NAME, "Select a serial port or SIM device first.")
            return
        try:
            if port.startswith("SIM:"):
                self.ser = SimSerial(port)
            else:
                if not HAVE_SERIAL:
                    raise RuntimeError("pyserial is not installed.\nRun: pip install pyserial\n(Or select a SIM: port!)")
                baud = int(self.baud_var.get())
                self.ser = serial.Serial(
                    port=port, baudrate=baud,
                    bytesize=int(self.db_var.get()),
                    parity=PARITY_MAP.get(self.par_var.get(), "N"),
                    stopbits=float(self.sb_var.get()),
                    timeout=0.05, write_timeout=1.0,
                    xonxoff=("XON" in self.flow_var.get()),
                    rtscts=("RTS" in self.flow_var.get()),
                    dsrdtr=("DSR" in self.flow_var.get()))
        except Exception as exc:
            self._set_status(f"Open failed: {exc}")
            if not quiet:
                messagebox.showerror(APP_NAME, f"Could not open {port}:\n{exc}")
            return
        try:
            self.ser.dtr = self.dtr_var.get()
            self.ser.rts = self.rts_var.get()
        except Exception:
            pass
        self._user_closed = False
        self.running = True
        if self.cfg.get("clear_on_connect"):
            self.clear()

        threading.Thread(target=self._read_loop, daemon=True).start()
        threading.Thread(target=self._write_loop, daemon=True).start()
        self.cfg["last_port"] = port
        self.cfg["last_baud"] = self.baud_var.get()
        self._update_conn_ui()
        self._append_batch([(f"[connected · {port} @ {self.baud_var.get()}]\n", "info")])

    def disconnect(self):
        self._user_closed = True
        self.running = False
        self.txq.put(None)  # wake writer thread cleanly
        ser, self.ser = self.ser, None
        if ser is not None:
            try:
                ser.close()
            except Exception:
                pass
        self._update_conn_ui()
        self._append_batch([("[disconnected]\n", "info")])

    def _update_conn_ui(self):
        connected = self.running and self.ser is not None
        try:
            self.conn_btn.configure(text="Disconnect" if connected else "Connect")
            self.led.configure(foreground=self.theme["rx"] if connected else self.theme["error"])
            self.app.tab_strip.update_led(self)
        except Exception:
            pass
        self._set_status(f"ONLINE · {self.port_var.get()} @ {self.baud_var.get()}"
                         if connected else "OFFLINE")

    def _read_loop(self):
        while self.running:
            ser = self.ser
            if ser is None:
                break
            try:
                n = ser.in_waiting
                data = ser.read(n if n else 1)
            except Exception as exc:
                if self.running:
                    self.rxq.put(("error", f"Read error: {exc}"))
                    self.running = False
                break
            if data:
                self.rxq.put(("rx", data))
        self.rxq.put(("closed", None))

    def _write_loop(self):
        while self.running:
            ser = self.ser
            if ser is None:
                break
            try:
                data = self.txq.get(timeout=0.1)
            except queue.Empty:
                continue
            if data is None:
                break
            try:
                ser.write(data)
                self.rxq.put(("tx", data))
            except Exception as exc:
                self.rxq.put(("error", f"Write error: {exc}"))

    def _macro_thread(self, script: str, eol: bytes):
        for raw_line in script.splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#"):
                continue
            parts = line.split(None, 1)
            cmd = parts[0].lower()
            arg = parts[1].strip() if len(parts) > 1 else ""
            if cmd in ("delay", "sleep"):
                try:
                    time.sleep(float(arg) / 1000.0)
                except ValueError:
                    pass
            elif cmd == "send":
                self._enqueue(arg.encode("utf-8") + eol)
            elif cmd == "sendraw":
                self._enqueue(arg.encode("utf-8"))
            elif cmd == "sendhex":
                self._enqueue(parse_hex(arg))
            elif cmd == "note":
                self.rxq.put(("info", arg))

    def _enqueue(self, data: bytes):
        if data and self.ser is not None and self.running:
            self.txq.put(data)

    # PERFORMANCE FIX: Batch all events within a 12ms budget into ONE Text update!
    def _pump(self):
        if not self.alive:
            return
        batch: list[tuple[str, str]] = []
        deadline = time.time() + 0.012
        try:
            while time.time() < deadline:
                try:
                    kind, payload = self.rxq.get_nowait()
                except queue.Empty:
                    break
                if kind == "rx":
                    self._process_rx(payload, batch)
                elif kind == "tx":
                    self._process_tx(payload, batch)
                elif kind == "error":
                    batch.append((f"[ERROR] {payload}\n", "error"))
                elif kind == "info":
                    batch.append((f"[{payload}]\n", "info"))
                elif kind == "closed":
                    self._handle_closed()
        except Exception:
            pass

        if self._pending and (time.time() - self._last_rx_t) > 0.08:
            self._drain_pending(batch, final=True)

        if batch:
            self._append_batch(batch)

        now = time.time()
        if now - self._rate_t >= 1.0:
            self.rate = self._rate_bytes / (now - self._rate_t)
            if self.rate > self.peak_rate:
                self.peak_rate = self.rate
            self.rate_hist.append(self.rate)
            if len(self.rate_hist) > 60:
                self.rate_hist.pop(0)
            self._rate_bytes = 0
            self._rate_t = now
            self._set_status()

        try:
            self.after(20, self._pump)
        except Exception:
            pass

    def _handle_closed(self):
        was_user = self._user_closed
        self.running = False
        self.ser = None
        self._update_conn_ui()
        if not was_user and self.cfg.get("auto_reconnect", True) and not self.port_var.get().startswith("SIM:"):
            self._append_batch([("[connection lost — reconnecting in 2 s]\n", "info")])
            self.after(2000, lambda: self.connect(quiet=True) if self.alive and not self.running and not self._user_closed else None)

    def _process_rx(self, data: bytes, batch: list[tuple[str, str]]):
        self.rx_bytes += len(data)
        self._rate_bytes += len(data)
        self._last_rx_t = time.time()
        if self.plot_var.get():
            self._feed_plot(data)
        if self._log_file:
            self._log_write("RX", data)
        if self.pause_var.get():
            return
        self._pending.extend(data)
        self._drain_pending(batch, final=False)

    def _drain_pending(self, batch: list[tuple[str, str]], final=False):
        mode = self.display_var.get()
        while True:
            idx = self._pending.find(b"\n")
            if idx < 0:
                break
            chunk = bytes(self._pending[:idx + 1])
            del self._pending[:idx + 1]
            self.rx_lines += 1
            decoded = self._decode(chunk).rstrip("\r\n")
            self._check_triggers(decoded)
            if self._filter_re and not self._filter_re.search(decoded):
                continue
            body = decoded if mode == "ASCII" else self._fmt_hex(chunk.rstrip(b"\r\n"))
            batch.append((self._ts_prefix() + body + "\n", "rx"))
        if final and self._pending:
            chunk = bytes(self._pending)
            self._pending.clear()
            body = self._decode(chunk) if mode == "ASCII" else self._fmt_hex(chunk)
            if not self._filter_re or self._filter_re.search(body):
                batch.append((self._ts_prefix() + body, "rx"))

    def _check_triggers(self, line: str):
        for tr in self.cfg.get("triggers", []):
            if not tr.get("enabled") or not tr.get("pattern"):
                continue
            try:
                if re.search(tr["pattern"], line):
                    if tr.get("bell"):
                        self.bell()
                    reply = tr.get("reply", "").strip()
                    if reply:
                        self._enqueue(reply.encode("utf-8") + LINE_ENDINGS.get(self.eol_var.get(), b""))
            except re.error:
                pass

    def _process_tx(self, data: bytes, batch: list[tuple[str, str]]):
        self.tx_bytes += len(data)
        if self._log_file:
            self._log_write("TX", data)
        if not self.show_tx_var.get():
            return
        body = self._decode(data) if self.display_var.get() == "ASCII" else (self._fmt_hex(data) + "\n")
        batch.append((body, "tx"))

    def _append_batch(self, batch: list[tuple[str, str]]):
        if not batch or not self.alive:
            return
        t = self.text
        try:
            t.configure(state="normal")
            for text, tag in batch:
                if not text:
                    continue
                idx = t.index("end-1c")
                t.insert("end", text, (tag,))
                if tag == "rx" and self._rules and len(text) <= 2000:
                    for rule in self._rules:
                        for m in rule["_re"].finditer(text):
                            if m.start() != m.end():
                                t.tag_add(rule["tag"], f"{idx} + {m.start()} chars", f"{idx} + {m.end()} chars")
            limit = int(self.cfg.get("max_lines", 5000))
            total = int(t.index("end-1c").split(".")[0])
            if total > limit + 100:
                t.delete("1.0", f"{total - limit + 1}.0")
            t.configure(state="disabled")
            if self._autoscroll.get():
                t.see("end")
        except Exception:
            pass

    def _decode(self, data: bytes) -> str:
        try:
            s = data.decode("utf-8")
        except UnicodeDecodeError:
            s = data.decode("latin-1")
        if not self.cfg.get("show_control"):
            s = "".join(ch if (ch in "\r\n\t" or ord(ch) >= 32) else "·" for ch in s)
        return s

    def _fmt_hex(self, data: bytes) -> str:
        if not data:
            return ""
        h = " ".join(f"{b:02X}" for b in data)
        if self.display_var.get() == "HEX + ASCII":
            asc = "".join(chr(b) if 32 <= b < 127 else "." for b in data)
            return f"{h:<48} | {asc}"
        return h

    def _ts_prefix(self) -> str:
        mode = self.ts_var.get()
        if mode == "None":
            return ""
        now = _dt.datetime.now()
        if mode == "Delta (ms)":
            delta = 0.0 if self._last_line_t is None else (now - self._last_line_t).total_seconds() * 1000
            self._last_line_t = now
            return f"[+{delta:7.1f}ms] "
        self._last_line_t = now
        if mode == "Epoch (s)":
            return f"[{time.time():.3f}] "
        if mode == "HH:MM:SS":
            return now.strftime("[%H:%M:%S] ")
        return now.strftime("[%H:%M:%S.") + f"{now.microsecond // 1000:03d}] "

    # BUG FIX: Line-buffer incoming data before extracting numbers so floats aren't split!
    def _feed_plot(self, data: bytes):
        if self.app.plot_window is None:
            return
        try:
            self._plot_buf += data.decode("utf-8", errors="ignore").replace("\r", "\n")
        except Exception:
            return
        while "\n" in self._plot_buf:
            line, self._plot_buf = self._plot_buf.split("\n", 1)
            line = line.strip()
            if not line:
                continue
            vals = []
            for tok in re.split(r"[,;\s]+", line):
                m = re.match(r"^(?:[A-Za-z_]\w*[:=])?(-?\d+(?:\.\d+)?)$", tok)
                if m:
                    try:
                        vals.append(float(m.group(1)))
                    except ValueError:
                        pass
            if vals:
                self.app.plot_window.push(vals)

    def clear(self):
        self.text.configure(state="normal")
        self.text.delete("1.0", "end")
        self.text.configure(state="disabled")
        self._pending.clear()
        self._plot_buf = ""
        self._find_pos = "1.0"

    def reset_counters(self):
        self.rx_bytes = self.tx_bytes = self.rx_lines = 0
        self.peak_rate = 0.0
        self.rate_hist.clear()
        self._set_status()

    def flip_dtr(self):
        self.dtr_var.set(not self.dtr_var.get())
        self._apply_dtr()

    def flip_rts(self):
        self.rts_var.set(not self.rts_var.get())
        self._apply_rts()

    def _copy_selection(self):
        try:
            self.clipboard_clear()
            self.clipboard_append(self.text.get("sel.first", "sel.last"))
        except tk.TclError:
            pass
        return "break"

    def _context_menu(self, event):
        menu = tk.Menu(self, tearoff=0)
        menu.add_command(label="Copy", command=self._copy_selection)
        menu.add_command(label="Select All", command=lambda: self.text.tag_add("sel", "1.0", "end"))
        menu.add_separator()
        menu.add_command(label="Clear", command=self.clear)
        menu.add_command(label="Save Log…", command=self.save_log)
        try:
            menu.tk_popup(event.x_root, event.y_root)
        finally:
            menu.grab_release()

    def _on_wheel(self, event):
        self.after(60, self._check_scroll)

    def _check_scroll(self):
        try:
            _, bottom = self.text.yview()
            if bottom >= 0.999:
                self._autoscroll.set(True)
            elif self.cfg.get("smart_autoscroll", True):
                self._autoscroll.set(False)
        except Exception:
            pass

    def find_next(self):
        needle = self.find_var.get()
        if not needle:
            return
        t = self.text
        pos = t.search(needle, self._find_pos, nocase=True, stopindex="end")
        if not pos:
            self._find_pos = "1.0"
            pos = t.search(needle, "1.0", nocase=True, stopindex="end")
        if pos:
            end = f"{pos} + {len(needle)} chars"
            t.tag_remove("find", "1.0", "end")
            t.tag_add("find", pos, end)
            t.see(pos)
            self._find_pos = end
        else:
            self.bell()
            self._find_pos = "1.0"

    def _toggle_log(self):
        if self.log_var.get():
            path = filedialog.asksaveasfilename(title="Log to file", defaultextension=".log",
                                                filetypes=[("Log files", "*.log"), ("Text", "*.txt"), ("All", "*.*")])
            if not path:
                self.log_var.set(False)
                return
            try:
                self._log_file = open(path, "a", encoding="utf-8")
                self._append_batch([("[logging started]\n", "info")])
            except Exception as exc:
                messagebox.showerror(APP_NAME, f"Could not open log file:\n{exc}")
                self.log_var.set(False)
        else:
            if self._log_file:
                self._log_file.close()
                self._log_file = None
            self._append_batch([("[logging stopped]\n", "info")])

    def _log_write(self, direction, data):
        try:
            stamp = _dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]
            body = self._decode(data).replace("\r", "\\r").replace("\n", "\\n") if self.display_var.get() == "ASCII" else " ".join(f"{b:02X}" for b in data)
            self._log_file.write(f"{stamp} {direction} {body}\n")
            self._log_file.flush()
        except Exception:
            pass

    def save_log(self):
        path = filedialog.asksaveasfilename(title="Save console", defaultextension=".log",
                                            filetypes=[("Log files", "*.log"), ("Text", "*.txt"), ("All", "*.*")])
        if not path:
            return
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(self.text.get("1.0", "end"))
        self._append_batch([(f"[saved to {path}]\n", "info")])

    def _payload(self) -> bytes:
        raw = self.send_var.get()
        mode = self.send_mode_var.get()
        if mode == "HEX":
            return parse_hex(raw)
        if mode == "MIX":
            return parse_mixed(raw)
        return raw.encode("utf-8") + LINE_ENDINGS.get(self.eol_var.get(), b"")

    def send(self):
        if not (self.ser is not None and self.running):
            self._set_status("Not connected")
            return
        data = self._payload()
        if data:
            self.txq.put(data)
            self._push_history(self.send_var.get())

    def _on_enter(self, event=None):
        if self.cfg.get("send_on_enter", True):
            self.send()
            return "break"

    def _push_history(self, text):
        if text and (not self.history or self.history[-1] != text):
            self.history.append(text)
            if len(self.history) > 100:
                self.history.pop(0)
        self._hist_idx = None

    def _hist_up(self, event=None):
        if not self.history:
            return "break"
        if self._hist_idx is None:
            self._hist_idx = len(self.history)
        if self._hist_idx > 0:
            self._hist_idx -= 1
            self.send_var.set(self.history[self._hist_idx])
            self.send_entry.icursor("end")
        return "break"

    def _hist_down(self, event=None):
        if not self.history or self._hist_idx is None:
            return "break"
        self._hist_idx += 1
        if self._hist_idx >= len(self.history):
            self._hist_idx = None
            self.send_var.set("")
        else:
            self.send_var.set(self.history[self._hist_idx])
        return "break"

    def _toggle_repeat(self):
        self._repeat_on = self.repeat_var.get()
        if self._repeat_on:
            self._repeat_tick()

    def _repeat_tick(self):
        if not self._repeat_on or not self.alive:
            return
        if self.running:
            self.send()
        try:
            ms = max(20, int(self.repeat_ms_var.get()))
        except ValueError:
            ms = 1000
        self.after(ms, self._repeat_tick)

    def run_macro(self, script):
        if not (self.ser is not None and self.running):
            self._set_status("Not connected")
            return
        eol = LINE_ENDINGS.get(self.eol_var.get(), b"")
        threading.Thread(target=self._macro_thread, args=(script, eol), daemon=True).start()

    def _apply_dtr(self):
        if self.ser:
            try:
                self.ser.dtr = self.dtr_var.get()
            except Exception:
                pass

    def _apply_rts(self):
        if self.ser:
            try:
                self.ser.rts = self.rts_var.get()
            except Exception:
                pass

    def send_break(self):
        if self.ser:
            threading.Thread(target=lambda: self.ser and self.ser.send_break(0.25), daemon=True).start()

    def _reset_input(self):
        if self.ser:
            try:
                self.ser.reset_input_buffer()
            except Exception:
                pass

    def _reset_output(self):
        if self.ser:
            try:
                self.ser.reset_output_buffer()
            except Exception:
                pass

    def _on_pause(self):
        if not self.pause_var.get() and self._autoscroll.get():
            self.text.see("end")

    def _toggle_plot(self):
        if self.plot_var.get():
            self.app.ensure_plot_window()

    def _set_status(self, msg: str = None):
        if msg is not None:
            self._status_msg = msg
        try:
            self.status.configure(
                text=f"{self._status_msg}   |   RX {fmt_bytes(self.rx_bytes)}   TX {fmt_bytes(self.tx_bytes)}   {self.rate:.0f} B/s")
        except Exception:
            pass

    def destroy(self):
        self.alive = False
        self._repeat_on = False
        if self._log_file:
            try:
                self._log_file.close()
            except Exception:
                pass
        super().destroy()


# --------------------------------------------------------------------------- #
#  SCI-FI LIVE PLOT WINDOW (theme-matched colors + CSV export!)
# --------------------------------------------------------------------------- #
class PlotWindow(StyledDialog):
    def __init__(self, app):
        super().__init__(app, "Live Telemetry Plot", resizable=True)
        self.geometry("920x480")
        self.max_points = 500
        self.series: list[list[float]] = []
        self.paused = False

        bar = ttk.Frame(self.body)
        bar.pack(fill="x", padx=6, pady=4)
        ttk.Label(bar, text="Sci-Fi Telemetry Oscilloscope (CSV / space / key:val)", style="Accent.TLabel").pack(side="left")
        ttk.Button(bar, text="Export CSV", command=self.export_csv).pack(side="right", padx=2)
        ttk.Button(bar, text="Clear", command=self.clear).pack(side="right", padx=2)
        self.pause_btn = ttk.Button(bar, text="Pause", command=self.toggle_pause)
        self.pause_btn.pack(side="right", padx=2)

        self.canvas = tk.Canvas(self.body, highlightthickness=0)
        self.canvas.pack(fill="both", expand=True, padx=6, pady=(0, 6))
        self.apply_theme()
        self.after(60, self._redraw)

    def apply_theme(self):
        th = self.app.theme
        self._apply_titlebar_theme()
        self.canvas.configure(bg=th["bg"])

    def _close_dlg(self):
        self.app.plot_window = None
        self.destroy()

    def toggle_pause(self):
        self.paused = not self.paused
        self.pause_btn.configure(text="Resume" if self.paused else "Pause")

    def clear(self):
        self.series.clear()

    def export_csv(self):
        if not self.series:
            return
        path = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV", "*.csv")], parent=self)
        if not path:
            return
        rows = max(len(s) for s in self.series)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(",".join(f"ch{i}" for i in range(len(self.series))) + "\n")
            for r in range(rows):
                fh.write(",".join(str(s[r]) if r < len(s) else "" for s in self.series) + "\n")

    def push(self, values):
        if self.paused:
            return
        while len(self.series) < len(values):
            self.series.append([])
        for i, v in enumerate(values):
            buf = self.series[i]
            buf.append(v)
            if len(buf) > self.max_points:
                buf.pop(0)

    def _redraw(self):
        if not self.winfo_exists():
            return
        th = self.app.theme
        colors = [th["accent"], th["accent2"], th["rx"], th["info"], th["tx"], th["error"]]
        c = self.canvas
        c.delete("all")
        w, h = c.winfo_width(), c.winfo_height()
        if w > 30 and h > 30 and any(self.series):
            allv = [v for s in self.series for v in s]
            vmin, vmax = min(allv), max(allv)
            if vmax - vmin < 1e-9:
                vmax = vmin + 1.0
            pad = (vmax - vmin) * 0.08
            vmin -= pad
            vmax += pad
            ml, mr, mt, mb = 60, 14, 16, 22
            pw, ph = w - ml - mr, h - mt - mb
            for i in range(5):
                y = mt + ph * i / 4
                c.create_line(ml, y, w - mr, y, fill=th["border"])
                val = vmax - (vmax - vmin) * i / 4
                c.create_text(ml - 8, y, text=f"{val:.3g}", anchor="e",
                              fill=th["fg"], font=self.app.small_font)
            for idx, buf in enumerate(self.series):
                if len(buf) < 2:
                    continue
                col = colors[idx % len(colors)]
                pts = []
                for j, v in enumerate(buf):
                    x = ml + pw * j / max(1, self.max_points - 1)
                    y = mt + ph - ph * (v - vmin) / (vmax - vmin)
                    pts.extend((x, y))
                c.create_line(*pts, fill=col, width=2)
                c.create_text(ml + 10 + idx * 105, 6, text=f"ch{idx}: {buf[-1]:.2f}",
                              anchor="nw", fill=col, font=self.app.small_font)
        self.after(60, self._redraw)


# --------------------------------------------------------------------------- #
#  COMMAND PALETTE (Ctrl+K / Ctrl+Shift+P)
# --------------------------------------------------------------------------- #
class CommandPalette(StyledDialog):
    def __init__(self, app):
        super().__init__(app, "Command Palette")
        self.geometry("500x420")
        self.items: list[tuple[str, str, object]] = []
        for name, data in THEMES.items():
            tag = "SCI-FI" if data["group"] == "scifi" else "THEME"
            self.items.append((tag, f"Theme: {name}", lambda n=name: self.app.set_theme(n)))
        for fam in ordered_font_list()[:20]:
            self.items.append(("FONT", f"Font: {fam}", lambda f=fam: self.app.set_font(f)))
        self.items.extend([
            ("VIEW", "Toggle Split / Tabs View", self.app.toggle_view_mode),
            ("VIEW", "Toggle HUD Side Panel", self.app.toggle_sidebar),
            ("TOOLS", "Open Live Plot", self.app.ensure_plot_window),
            ("TOOLS", "Open Triggers Dialog", lambda: TriggersDialog(self.app)),
            ("TOOLS", "Open Highlight Rules", lambda: RulesDialog(self.app)),
            ("TOOLS", "Open Macros", lambda: MacrosDialog(self.app)),
            ("TOOLS", "Open Preferences", lambda: PreferencesDialog(self.app)),
        ])

        frm = ttk.Frame(self.body, padding=8)
        frm.pack(fill="both", expand=True)
        self.q_var = tk.StringVar()
        ent = ttk.Entry(frm, textvariable=self.q_var)
        ent.pack(fill="x", pady=(0, 6))
        ent.bind("<KeyRelease>", lambda e: self._refresh())
        ent.bind("<Return>", lambda e: self._run())

        self.lb = tk.Listbox(frm, bg=app.theme["entry_bg"], fg=app.theme["entry_fg"],
                             selectbackground=app.theme["accent"],
                             selectforeground="#050505" if not is_dark(app.theme["accent"]) else "#ffffff",
                             highlightthickness=0, font=app.mono_font)
        self.lb.pack(fill="both", expand=True)
        self.lb.bind("<Double-Button-1>", lambda e: self._run())
        self.lb.bind("<Return>", lambda e: self._run())

        self._shown: list[tuple[str, str, object]] = []
        self._refresh()
        self.center_on_parent()
        ent.focus_set()

    def _refresh(self):
        q = self.q_var.get().strip().lower()
        self._shown = [it for it in self.items if not q or q in it[1].lower() or q in it[0].lower()]
        self.lb.delete(0, "end")
        for tag, lbl, _ in self._shown:
            self.lb.insert("end", f"[{tag:6}]  {lbl}")
        if self._shown:
            self.lb.selection_set(0)

    def _run(self):
        sel = self.lb.curselection()
        if not sel:
            return
        fn = self._shown[sel[0]][2]
        self.destroy()
        fn()


# --------------------------------------------------------------------------- #
#  TRIGGERS DIALOG (Auto-reply / Bell on regex match)
# --------------------------------------------------------------------------- #
class TriggersDialog(StyledDialog):
    def __init__(self, app):
        super().__init__(app, "Triggers (Auto-Response & Alerts)")
        self.geometry("620x420")
        self.triggers = copy.deepcopy(app.cfg.get("triggers", []))
        frm = ttk.Frame(self.body, padding=8)
        frm.pack(fill="both", expand=True)

        self.tree = ttk.Treeview(frm, columns=("pat", "reply", "bell", "on"), show="headings", height=9)
        for c, w, t in (("pat", 220, "Regex Pattern"), ("reply", 180, "Auto-Reply"), ("bell", 60, "Bell"), ("on", 60, "Active")):
            self.tree.heading(c, text=t)
            self.tree.column(c, width=w)
        self.tree.pack(fill="both", expand=True)

        form = ttk.LabelFrame(frm, text="Add Trigger", padding=8)
        form.pack(fill="x", pady=8)
        self.pat_var = tk.StringVar()
        self.rep_var = tk.StringVar()
        self.bell_var = tk.BooleanVar(value=True)
        ttk.Label(form, text="Pattern").grid(row=0, column=0, sticky="w")
        ttk.Entry(form, textvariable=self.pat_var, width=28).grid(row=0, column=1, padx=4)
        ttk.Label(form, text="Reply").grid(row=0, column=2, sticky="w")
        ttk.Entry(form, textvariable=self.rep_var, width=20).grid(row=0, column=3, padx=4)
        ttk.Checkbutton(form, text="Bell", variable=self.bell_var).grid(row=0, column=4, padx=4)

        btns = ttk.Frame(frm)
        btns.pack(fill="x")
        ttk.Button(btns, text="Add", style="Accent.TButton", command=self._add).pack(side="left", padx=2)
        ttk.Button(btns, text="Delete", command=self._del).pack(side="left", padx=2)
        ttk.Button(btns, text="Save & Close", command=self._save).pack(side="right", padx=2)
        self._refresh()
        self.center_on_parent()

    def _refresh(self):
        self.tree.delete(*self.tree.get_children())
        for i, tr in enumerate(self.triggers):
            self.tree.insert("", "end", iid=str(i), values=(
                tr.get("pattern", ""), tr.get("reply", ""),
                "yes" if tr.get("bell") else "no", "yes" if tr.get("enabled") else "no"))

    def _add(self):
        pat = self.pat_var.get().strip()
        if not pat:
            return
        try:
            re.compile(pat)
        except re.error as exc:
            messagebox.showerror(APP_NAME, f"Invalid regex:\n{exc}", parent=self)
            return
        self.triggers.append({"pattern": pat, "reply": self.rep_var.get(), "bell": self.bell_var.get(), "enabled": True})
        self._refresh()

    def _del(self):
        sel = self.tree.selection()
        if sel:
            del self.triggers[int(sel[0])]
            self._refresh()

    def _save(self):
        self.app.cfg["triggers"] = self.triggers
        save_config(self.app.cfg)
        self.destroy()


# --------------------------------------------------------------------------- #
#  PREFERENCES / RULES / MACROS DIALOGS
# --------------------------------------------------------------------------- #
class PreferencesDialog(StyledDialog):
    def __init__(self, app):
        super().__init__(app, "Preferences — Themes & Fonts")
        self.geometry("480x580")
        self.cfg = app.cfg
        frm = ttk.Frame(self.body, padding=12)
        frm.pack(fill="both", expand=True)
        row = 0

        def add(label, widget):
            nonlocal row
            ttk.Label(frm, text=label).grid(row=row, column=0, sticky="w", pady=4, padx=(0, 10))
            widget.grid(row=row, column=1, sticky="ew", pady=4)
            row += 1

        self.theme_var = tk.StringVar(value=self.cfg["theme"])
        add("Theme (32 presets)", ttk.Combobox(frm, textvariable=self.theme_var, state="readonly",
                                               values=list(THEMES), width=26))
        self.font_var = tk.StringVar(value=self.cfg["font_family"])
        add("Font family", ttk.Combobox(frm, textvariable=self.font_var,
                                        values=ordered_font_list(), width=26))
        self.size_var = tk.StringVar(value=str(self.cfg["font_size"]))
        add("Font size", ttk.Spinbox(frm, from_=7, to=32, textvariable=self.size_var, width=8))
        self.lines_var = tk.StringVar(value=str(self.cfg["max_lines"]))
        add("Max console lines", ttk.Spinbox(frm, from_=200, to=200000, increment=100, textvariable=self.lines_var, width=10))
        self.ts_var = tk.StringVar(value=self.cfg["timestamp_mode"])
        add("Timestamp", ttk.Combobox(frm, textvariable=self.ts_var, state="readonly", values=TS_MODES, width=18))
        self.disp_var = tk.StringVar(value=self.cfg["display_mode"])
        add("Display mode", ttk.Combobox(frm, textvariable=self.disp_var, state="readonly", values=DISPLAY_MODES, width=18))
        self.eol_var = tk.StringVar(value=self.cfg["line_ending"])
        add("Line ending", ttk.Combobox(frm, textvariable=self.eol_var, state="readonly", values=list(LINE_ENDINGS), width=10))
        self.ctrl_var = tk.BooleanVar(value=self.cfg["show_control"])
        add("Show control chars", ttk.Checkbutton(frm, variable=self.ctrl_var))
        self.enter_var = tk.BooleanVar(value=self.cfg["send_on_enter"])
        add("Send on Enter", ttk.Checkbutton(frm, variable=self.enter_var))
        self.reconn_var = tk.BooleanVar(value=self.cfg["auto_reconnect"])
        add("Auto-reconnect", ttk.Checkbutton(frm, variable=self.reconn_var))
        self.clear_var = tk.BooleanVar(value=self.cfg["clear_on_connect"])
        add("Clear on connect", ttk.Checkbutton(frm, variable=self.clear_var))

        ttk.Separator(frm, orient="horizontal").grid(row=row, column=0, columnspan=2, sticky="ew", pady=8)
        row += 1
        self.colors = dict(self.cfg.get("custom_colors", {}))
        for key, label in [("bg", "Background"), ("fg", "Foreground"), ("rx", "RX text"), ("tx", "TX text"), ("accent", "Accent")]:
            ttk.Label(frm, text=label).grid(row=row, column=0, sticky="w", pady=2)
            btn = ttk.Button(frm, text=self.colors.get(key, "(theme)"), command=lambda k=key: self._pick(k))
            btn.grid(row=row, column=1, sticky="w", pady=2)
            setattr(self, f"_btn_{key}", btn)
            row += 1
        ttk.Button(frm, text="Reset custom colors", command=self._reset_colors).grid(row=row, column=1, sticky="w", pady=4)
        row += 1
        btns = ttk.Frame(frm)
        btns.grid(row=row, column=0, columnspan=2, sticky="e", pady=(10, 0))
        ttk.Button(btns, text="Cancel", command=self._close_dlg).pack(side="left", padx=4)
        ttk.Button(btns, text="Save & Apply", style="Accent.TButton", command=self._save).pack(side="left")
        self.center_on_parent()

    def _pick(self, key):
        res = colorchooser.askcolor(color=self.colors.get(key, self.app.theme.get(key, "#ffffff")), parent=self)
        if res and res[1]:
            self.colors[key] = res[1]
            getattr(self, f"_btn_{key}").configure(text=res[1])

    def _reset_colors(self):
        self.colors = {}
        for k in ("bg", "fg", "rx", "tx", "accent"):
            getattr(self, f"_btn_{k}").configure(text="(theme)")

    def _save(self):
        c = self.cfg
        c["theme"] = self.theme_var.get()
        c["font_family"] = self.font_var.get()
        try:
            c["font_size"] = max(7, min(32, int(self.size_var.get())))
        except ValueError:
            pass
        try:
            c["max_lines"] = max(200, int(self.lines_var.get()))
        except ValueError:
            pass
        c["timestamp_mode"] = self.ts_var.get()
        c["display_mode"] = self.disp_var.get()
        c["line_ending"] = self.eol_var.get()
        c["show_control"] = self.ctrl_var.get()
        c["send_on_enter"] = self.enter_var.get()
        c["auto_reconnect"] = self.reconn_var.get()
        c["clear_on_connect"] = self.clear_var.get()
        c["custom_colors"] = dict(self.colors)
        save_config(c)
        self.app.theme_var.set(c["theme"])
        self.app.reload_fonts()
        self.destroy()


class RulesDialog(StyledDialog):
    def __init__(self, app):
        super().__init__(app, "Highlight Rules")
        self.geometry("680x500")
        self.rules = copy.deepcopy(app.cfg.get("highlight_rules", []))
        self.edit_index = None
        self.fg = self.bg = ""
        top = ttk.Frame(self.body, padding=8)
        top.pack(fill="both", expand=True)
        self.tree = ttk.Treeview(top, columns=("pattern", "color", "bg", "bold"), show="headings", height=10)
        for c, w in zip(("pattern", "color", "bg", "bold"), (320, 90, 90, 60)):
            self.tree.heading(c, text=c.title())
            self.tree.column(c, width=w, anchor="w")
        self.tree.pack(fill="both", expand=True)
        self.tree.bind("<<TreeviewSelect>>", self._on_select)
        form = ttk.LabelFrame(top, text="Rule", padding=8)
        form.pack(fill="x", pady=8)
        self.pat_var = tk.StringVar()
        ttk.Label(form, text="Regex").grid(row=0, column=0, sticky="w")
        ttk.Entry(form, textvariable=self.pat_var, width=52).grid(row=0, column=1, columnspan=3, sticky="ew", padx=4)
        self.fg_btn = ttk.Button(form, text="FG (none)", command=self._pick_fg)
        self.fg_btn.grid(row=1, column=1, sticky="w", padx=4, pady=4)
        self.bg_btn = ttk.Button(form, text="BG (none)", command=self._pick_bg)
        self.bg_btn.grid(row=1, column=2, sticky="w", padx=4, pady=4)
        self.bold_var = tk.BooleanVar()
        ttk.Checkbutton(form, text="Bold", variable=self.bold_var).grid(row=1, column=3, sticky="w")
        btns = ttk.Frame(top)
        btns.pack(fill="x")
        ttk.Button(btns, text="Add / Update", style="Accent.TButton", command=self._add_update).pack(side="left", padx=2)
        ttk.Button(btns, text="Delete", command=self._delete).pack(side="left", padx=2)
        ttk.Button(btns, text="Apply & Close", command=self._close).pack(side="right", padx=2)
        self._refresh()
        self.center_on_parent()

    def _refresh(self):
        self.tree.delete(*self.tree.get_children())
        for i, r in enumerate(self.rules):
            self.tree.insert("", "end", iid=str(i), values=(r.get("pattern", ""), r.get("color", ""), r.get("bg", ""), "yes" if r.get("bold") else ""))

    def _on_select(self, _=None):
        sel = self.tree.selection()
        if not sel:
            return
        i = int(sel[0])
        r = self.rules[i]
        self.edit_index = i
        self.pat_var.set(r.get("pattern", ""))
        self.fg, self.bg = r.get("color", ""), r.get("bg", "")
        self.bold_var.set(bool(r.get("bold")))
        self.fg_btn.configure(text=self.fg or "FG (none)")
        self.bg_btn.configure(text=self.bg or "BG (none)")

    def _pick_fg(self):
        res = colorchooser.askcolor(color=self.fg or "#ffffff", parent=self)
        if res and res[1]:
            self.fg = res[1]
            self.fg_btn.configure(text=self.fg)

    def _pick_bg(self):
        res = colorchooser.askcolor(color=self.bg or "#000000", parent=self)
        if res and res[1]:
            self.bg = res[1]
            self.bg_btn.configure(text=self.bg)

    def _add_update(self):
        pat = self.pat_var.get().strip()
        if not pat:
            return
        try:
            re.compile(pat)
        except re.error as exc:
            messagebox.showerror(APP_NAME, f"Invalid regex:\n{exc}", parent=self)
            return
        rule = {"pattern": pat, "color": self.fg, "bg": self.bg, "bold": bool(self.bold_var.get())}
        if self.edit_index is None:
            self.rules.append(rule)
        else:
            self.rules[self.edit_index] = rule
        self._refresh()

    def _delete(self):
        sel = self.tree.selection()
        if sel:
            del self.rules[int(sel[0])]
            self.edit_index = None
            self._refresh()

    def _close(self):
        self.app.cfg["highlight_rules"] = copy.deepcopy(self.rules)
        save_config(self.app.cfg)
        for tab in self.app.tabs:
            tab.reload_rules()
        self.destroy()


class MacrosDialog(StyledDialog):
    def __init__(self, app):
        super().__init__(app, "Macros")
        self.geometry("760x480")
        self.macros = copy.deepcopy(app.cfg.get("macros", []))
        self.current = None
        outer = ttk.Frame(self.body, padding=8)
        outer.pack(fill="both", expand=True)
        left = ttk.Frame(outer)
        left.pack(side="left", fill="y", padx=(0, 8))
        self.listbox = tk.Listbox(left, width=22, exportselection=False,
                                  bg=app.theme["entry_bg"], fg=app.theme["entry_fg"],
                                  selectbackground=app.theme["accent"], highlightthickness=0)
        self.listbox.pack(fill="y", expand=True)
        self.listbox.bind("<<ListboxSelect>>", self._on_select)
        bf = ttk.Frame(left)
        bf.pack(fill="x", pady=4)
        ttk.Button(bf, text="New", width=6, command=self._new).pack(side="left")
        ttk.Button(bf, text="Delete", width=7, command=self._delete).pack(side="left", padx=2)
        right = ttk.Frame(outer)
        right.pack(side="left", fill="both", expand=True)
        ttk.Label(right, text="Name").pack(anchor="w")
        self.name_var = tk.StringVar()
        ttk.Entry(right, textvariable=self.name_var).pack(fill="x", pady=(0, 6))
        ttk.Label(right, text="Script (send / sendraw / sendhex / delay ms / note)").pack(anchor="w")
        self.text = tk.Text(right, height=14, bg=app.theme["entry_bg"], fg=app.theme["entry_fg"],
                            insertbackground=app.theme["fg"], font=app.mono_font, relief="flat")
        self.text.pack(fill="both", expand=True)
        btns = ttk.Frame(self.body, padding=(8, 0, 8, 8))
        btns.pack(fill="x")
        ttk.Button(btns, text="Run in Active Tab", command=self._run).pack(side="left")
        ttk.Button(btns, text="Save & Close", style="Accent.TButton", command=self._close).pack(side="right")
        self._refresh_list()
        self.center_on_parent()

    def _refresh_list(self):
        self.listbox.delete(0, "end")
        for m in self.macros:
            self.listbox.insert("end", m.get("name", "?"))

    def _commit(self):
        if self.current is not None and 0 <= self.current < len(self.macros):
            self.macros[self.current]["name"] = self.name_var.get().strip() or f"macro{self.current + 1}"
            self.macros[self.current]["script"] = self.text.get("1.0", "end-1c")

    def _on_select(self, _=None):
        sel = self.listbox.curselection()
        if not sel:
            return
        self._commit()
        self.current = sel[0]
        m = self.macros[self.current]
        self.name_var.set(m.get("name", ""))
        self.text.delete("1.0", "end")
        self.text.insert("1.0", m.get("script", ""))

    def _new(self):
        self._commit()
        self.macros.append({"name": f"macro{len(self.macros) + 1}", "script": "send AT"})
        self.current = len(self.macros) - 1
        self._refresh_list()
        self.listbox.selection_set(self.current)
        self.name_var.set(self.macros[self.current]["name"])
        self.text.delete("1.0", "end")
        self.text.insert("1.0", "send AT")

    def _delete(self):
        if self.current is not None:
            del self.macros[self.current]
            self.current = None
            self.name_var.set("")
            self.text.delete("1.0", "end")
            self._refresh_list()

    def _run(self):
        self._commit()
        tab = self.app.current_tab()
        if tab and self.current is not None:
            tab.run_macro(self.macros[self.current].get("script", ""))

    def _close(self):
        self._commit()
        self.app.cfg["macros"] = copy.deepcopy(self.macros)
        save_config(self.app.cfg)
        if self.app.sidebar:
            self.app.sidebar.refresh_macros()
        self.destroy()


# --------------------------------------------------------------------------- #
#  MAIN APPLICATION
# --------------------------------------------------------------------------- #
class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(APP_NAME)
        self.geometry("1420x880+60+50")
        self.minsize(980, 620)

        self.cfg = load_config()
        resolved = pick_best_font(list(tkfont.families()), self.cfg["font_family"])
        self.cfg["font_family"] = resolved

        self.theme = dict(THEMES.get(self.cfg["theme"], THEMES["Cyberpunk"]))
        self.theme_var = tk.StringVar(value=self.cfg["theme"])
        self.style = ttk.Style(self)

        self.tabs: list[SerialTab] = []
        self._tab_seq = 0
        self.active_tab: SerialTab | None = None
        self.plot_window: PlotWindow | None = None
        self.view_mode = self.cfg.get("view_mode", "tabs")
        self.sidebar_open = self.cfg.get("sidebar_open", True)
        self.port_list: list[str] = []
        self._is_maximized = False
        self._normal_geom = ""

        self.mono_font = tkfont.Font(family=self.cfg["font_family"], size=self.cfg["font_size"])
        self.mono_bold = tkfont.Font(family=self.cfg["font_family"], size=self.cfg["font_size"], weight="bold")
        self.small_font = tkfont.Font(family=self.cfg["font_family"], size=max(8, self.cfg["font_size"] - 2))

        self.update_idletasks()
        if not remove_native_chrome(self):
            self.overrideredirect(True)

        self._build_ui()
        self.apply_theme()
        self.refresh_ports()
        self._bind_keys()
        self.after(2000, self._port_watch)
        self.protocol("WM_DELETE_WINDOW", self._close)

        # Open first tab ready with Sensor Simulator or last port
        tab = self.new_tab(port=self.cfg.get("last_port", "SIM: Sensor Logger"),
                           baud=self.cfg.get("last_baud", "115200"))
        if tab.port_var.get().startswith("SIM:"):
            tab.connect(quiet=True)

    def _close(self):
        self.on_close()

    def _minimize(self):
        try:
            self.iconify()
        except Exception:
            self.withdraw()

    def _toggle_max(self):
        if self._is_maximized:
            if self._normal_geom:
                self.geometry(self._normal_geom)
            self._is_maximized = False
        else:
            self._normal_geom = self.geometry()
            try:
                self.state("zoomed")
            except Exception:
                self.geometry(f"{self.winfo_screenwidth()}x{self.winfo_screenheight() - 40}+0+0")
            self._is_maximized = True

    def _build_ui(self):
        self.outer = tk.Frame(self, bg=self.theme["bg"],
                              highlightbackground=self.theme["accent"],
                              highlightthickness=1)
        self.outer.pack(fill="both", expand=True)

        self.titlebar = TitleBar(self.outer, self)
        self.titlebar.pack(fill="x", side="top")

        self.actionbar = ActionBar(self.outer, self)
        self.actionbar.pack(fill="x", side="top")

        self.tab_strip = TabStrip(self.outer, self)
        self.tab_strip.pack(fill="x", side="top")

        self.workspace = tk.Frame(self.outer, bg=self.theme["bg"])
        self.workspace.pack(fill="both", expand=True, padx=4, pady=4)

        self.content = tk.Frame(self.workspace, bg=self.theme["bg"])
        self.content.pack(side="left", fill="both", expand=True)

        self.sidebar = HudSidebar(self.workspace, self)
        if self.sidebar_open:
            self.sidebar.pack(side="right", fill="y", padx=(4, 0))

        bar = tk.Frame(self.outer)
        bar.pack(fill="x", side="bottom")
        self._status_wrap = bar
        self.status_bar = tk.Label(bar, anchor="w", padx=10, pady=3, font=self.small_font)
        self.status_bar.pack(side="left", fill="x", expand=True)
        self.grip = ttk.Sizegrip(bar)
        self.grip.pack(side="right")

    def _bind_keys(self):
        self.bind_all("<Control-t>", lambda e: (self.new_tab(), "break")[1])
        self.bind_all("<Control-w>", lambda e: (self.close_tab(self.current_tab()), "break")[1])
        self.bind_all("<Control-l>", lambda e: (self._with_tab(lambda t: t.clear()), "break")[1])
        self.bind_all("<Control-f>", lambda e: (self._with_tab(lambda t: t.focus_find()), "break")[1])
        self.bind_all("<Control-b>", lambda e: (self.toggle_sidebar(), "break")[1])
        self.bind_all("<Control-k>", lambda e: (CommandPalette(self), "break")[1])
        self.bind_all("<Control-Shift-P>", lambda e: (CommandPalette(self), "break")[1])
        self.bind_all("<Control-Shift-S>", lambda e: (self.toggle_view_mode(), "break")[1])
        self.bind_all("<Control-plus>", lambda e: (self._nudge_font(+1), "break")[1])
        self.bind_all("<Control-equal>", lambda e: (self._nudge_font(+1), "break")[1])
        self.bind_all("<Control-minus>", lambda e: (self._nudge_font(-1), "break")[1])
        self.bind_all("<F11>", lambda e: (self._toggle_max(), "break")[1])

    def apply_theme(self):
        th = dict(THEMES.get(self.cfg["theme"], THEMES["Cyberpunk"]))
        th.update(self.cfg.get("custom_colors", {}))
        self.theme = th
        apply_theme_style(self, self.style, th)
        self.configure(bg=th["bg"])
        self.outer.configure(bg=th["bg"], highlightbackground=th["border"])
        self.workspace.configure(bg=th["bg"])
        self.content.configure(bg=th["bg"])
        self.titlebar.apply_theme()
        self.actionbar.apply_theme()
        self.tab_strip.apply_theme()
        self.sidebar.apply_theme()
        self._status_wrap.configure(bg=th["panel"])
        self.status_bar.configure(background=th["panel"], foreground=th["accent"])
        for tab in self.tabs:
            tab.apply_theme(th)
        if self.plot_window is not None and self.plot_window.winfo_exists():
            self.plot_window.apply_theme()
        self._update_status_bar()

    def set_theme(self, name: str):
        if name not in THEMES:
            return
        self.cfg["theme"] = name
        self.theme_var.set(name)
        save_config(self.cfg)
        self.apply_theme()

    def set_font(self, fam: str):
        self.cfg["font_family"] = fam
        save_config(self.cfg)
        self.reload_fonts()

    def _on_theme_change(self):
        self.set_theme(self.theme_var.get())

    def reload_fonts(self):
        fam, size = self.cfg["font_family"], self.cfg["font_size"]
        self.mono_font.configure(family=fam, size=size)
        self.mono_bold.configure(family=fam, size=size, weight="bold")
        self.small_font.configure(family=fam, size=max(8, size - 2))
        self.apply_theme()

    def _nudge_font(self, delta):
        self.cfg["font_size"] = max(7, min(32, self.cfg["font_size"] + delta))
        save_config(self.cfg)
        self.reload_fonts()

    def toggle_sidebar(self):
        self.sidebar_open = not self.sidebar_open
        self.cfg["sidebar_open"] = self.sidebar_open
        save_config(self.cfg)
        if self.sidebar_open:
            self.sidebar.pack(side="right", fill="y", padx=(4, 0))
        else:
            self.sidebar.pack_forget()

    def new_tab(self, port: str = "", baud: str = None) -> SerialTab:
        self._tab_seq += 1
        tab = SerialTab(self.content, self,
                        port=port or self.cfg.get("last_port", "SIM: Sensor Logger"),
                        baud=baud or self.cfg.get("last_baud", "115200"))
        tab.update_ports(self.port_list)
        tab.name = f"Port {self._tab_seq}"
        self.tabs.append(tab)
        self.tab_strip.add(tab, tab.name)
        self.active_tab = tab
        self.tab_strip.set_active(tab)
        tab.apply_theme(self.theme)
        self._relayout()
        self._update_status_bar()
        return tab

    def select_tab(self, tab: SerialTab):
        if tab not in self.tabs:
            return
        self.active_tab = tab
        self.tab_strip.set_active(tab)
        if self.view_mode == "tabs":
            self._relayout()

    def current_tab(self):
        return self.active_tab

    def _with_tab(self, fn):
        t = self.current_tab()
        if t is not None:
            fn(t)

    def close_tab(self, tab: SerialTab):
        if tab is None or tab not in self.tabs:
            return
        tab.alive = False
        tab.disconnect()
        self.tabs.remove(tab)
        self.tab_strip.remove(tab)
        if self.active_tab is tab:
            self.active_tab = self.tabs[-1] if self.tabs else None
            if self.active_tab:
                self.tab_strip.set_active(self.active_tab)
        tab.destroy()
        self._relayout()
        self._update_status_bar()

    def rename_tab(self, tab: SerialTab):
        new = simpledialog.askstring("Rename tab", "Tab name:", initialvalue=tab.name, parent=self)
        if new:
            tab.name = new
            self.tab_strip.set_name(tab, new)

    def duplicate_tab(self, tab: SerialTab):
        self.new_tab(port=tab.port_var.get(), baud=tab.baud_var.get())

    def close_others(self, keep: SerialTab):
        for t in list(self.tabs):
            if t is not keep:
                self.close_tab(t)

    def close_all(self):
        for t in list(self.tabs):
            self.close_tab(t)

    def toggle_view_mode(self):
        self.set_view_mode("split" if self.view_mode == "tabs" else "tabs")

    def set_view_mode(self, mode: str):
        if mode == self.view_mode:
            return
        self.view_mode = mode
        self.cfg["view_mode"] = mode
        save_config(self.cfg)
        self._relayout()
        self.actionbar.refresh_view_buttons()
        self._update_status_bar()

    def _relayout(self):
        for i in range(12):
            self.content.columnconfigure(i, weight=0, uniform="", minsize=0)
            self.content.rowconfigure(i, weight=0, uniform="", minsize=0)
        for t in self.tabs:
            t.grid_forget()
        if not self.tabs:
            return
        if self.view_mode == "tabs" or len(self.tabs) == 1:
            for t in self.tabs:
                t.set_compact(False)
            active = self.active_tab or self.tabs[0]
            self.active_tab = active
            self.content.columnconfigure(0, weight=1)
            self.content.rowconfigure(0, weight=1)
            active.grid(row=0, column=0, sticky="nsew")
            return
        n = len(self.tabs)
        cols = math.ceil(math.sqrt(n))
        rows = math.ceil(n / cols)
        for c in range(cols):
            self.content.columnconfigure(c, weight=1, uniform="pane")
        for r in range(rows):
            self.content.rowconfigure(r, weight=1, uniform="pane")
        for idx, t in enumerate(self.tabs):
            t.set_compact(True)
            t.grid(row=idx // cols, column=idx % cols, sticky="nsew", padx=3, pady=3)

    def _update_status_bar(self):
        mode = "SPLIT" if self.view_mode == "split" else "TABS"
        ser_txt = "pyserial OK" if HAVE_SERIAL else "SIM mode (pip install pyserial for COM ports)"
        self.status_bar.configure(
            text=f" {len(self.tabs)} port(s)  |  {mode}  |  {self.cfg['theme']}  |  {self.cfg['font_family']} {self.cfg['font_size']}pt  |  {ser_txt}")

    def refresh_ports(self):
        ports = []
        if HAVE_SERIAL:
            try:
                ports = sorted(p.device for p in list_ports.comports())
            except Exception:
                ports = []
        self.port_list = ports
        for tab in self.tabs:
            tab.update_ports(ports)

    def _port_watch(self):
        self.refresh_ports()
        self.after(2500, self._port_watch)

    def connect_all(self):
        for tab in self.tabs:
            if not tab.running:
                tab.connect(quiet=True)

    def disconnect_all(self):
        for tab in self.tabs:
            if tab.running:
                tab.disconnect()

    def ensure_plot_window(self):
        if self.plot_window is None or not self.plot_window.winfo_exists():
            self.plot_window = PlotWindow(self)

    def export_config(self):
        path = filedialog.asksaveasfilename(defaultextension=".json", filetypes=[("JSON", "*.json")])
        if not path:
            return
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(self.cfg, fh, indent=2)
        messagebox.showinfo(APP_NAME, "Config exported.")

    def import_config(self):
        path = filedialog.askopenfilename(filetypes=[("JSON", "*.json")])
        if not path:
            return
        with open(path, "r", encoding="utf-8") as fh:
            self.cfg.update(json.load(fh))
        save_config(self.cfg)
        self.theme_var.set(self.cfg["theme"])
        self.reload_fonts()

    def _show_shortcuts(self):
        messagebox.showinfo(APP_NAME,
            "Ctrl+T          New tab\n"
            "Ctrl+W          Close tab\n"
            "Ctrl+L          Clear console\n"
            "Ctrl+F          Focus Find box\n"
            "Ctrl+B          Toggle HUD Side Panel\n"
            "Ctrl+K          Command Palette (Themes/Fonts/Tools)\n"
            "Ctrl+Shift+S    Toggle Split / Tabs view\n"
            "Ctrl++ / Ctrl+- Zoom font size\n"
            "F11             Maximize / restore\n"
            "Enter           Send message\n"
            "↑ / ↓           Command history\n")

    def _show_about(self):
        messagebox.showinfo(APP_NAME,
            f"{APP_NAME} v{APP_VERSION}\n\n"
            "Sci-fi multi-port serial monitor with 32 themes,\n"
            "smart fonts, HUD side panel (CRC, converter, sparkline),\n"
            "live filter, triggers, simulators, split view & plotter.")

    def on_close(self):
        for tab in list(self.tabs):
            tab.alive = False
            tab.disconnect()
        save_config(self.cfg)
        self.destroy()


def main():
    App().mainloop()


if __name__ == "__main__":
    main()
