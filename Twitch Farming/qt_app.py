import array
import ctypes
import hashlib
import html
import io
import json
import logging
import math
import random
import re
import sys
import time
import urllib.request
import wave
from urllib.parse import urlsplit, urlunsplit
import weakref
from datetime import datetime

import qrcode
from pathlib import Path

try:
    import winsound
except ImportError:
    winsound = None

from PySide6.QtCore import QByteArray, QEvent, QEasingCurve, QPoint, QPointF, QRect, QRectF, QPropertyAnimation, Property, QRunnable, QSize, Qt, QThreadPool, QTimer, Signal, QObject, QUrl
from PySide6.QtGui import QAction, QColor, QCursor, QDesktopServices, QGuiApplication, QPainter, QPainterPath, QPen, QPolygonF, QPixmap, QIcon, QIconEngine
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import QApplication, QButtonGroup, QCheckBox, QComboBox as QtComboBox, QFrame, QGraphicsOpacityEffect, QGridLayout, QHBoxLayout, QLabel as QtLabel, QLineEdit as QtLineEdit, QMainWindow, QMenu, QProgressBar, QPushButton as QtPushButton, QScrollArea, QScrollBar, QSizePolicy, QSlider, QStackedWidget, QSystemTrayIcon, QTextEdit, QToolTip, QVBoxLayout, QWidget

from backend import APP_DIR, APP_VERSION, DEFAULT_APP_SETTINGS, DEFAULT_BET_SETTINGS, DEFAULT_OPTIONS, FILTER_KEYS, ICON_FILE, OPTION_NAMES, STRATEGIES, TwitchFarmingApi
from i18n import get_language, set_language, translate_text
from generate_ui_sounds import generate_sounds as generate_ui_sounds


APP_TITLE = "Twitch Farming"
REPOSITORY_URL = "https://github.com/gamooda/KICK-FARMING"
DROP_REWARD_CACHE_FILE = APP_DIR / "drop_reward_cache.json"
RESOURCE_ROOT = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
UI_ICON_ATLAS = RESOURCE_ROOT / "assets" / "ui_icons.png"
UI_ICON_CELLS = {"logo": 0, "channels": 1, "drops": 2, "bonuses": 3, "rewards": 4, "predictions": 5, "irc": 6, "events": 7, "settings": 8}
APP_ICON_FILE = RESOURCE_ROOT / "assets" / "app.ico"
UI_PREFERENCES_FILE = APP_DIR / "ui_preferences.json"
UI_SOUND_FILES = {
    "tap": "kenney_click1.wav",
    "nav": "kenney_mouserelease1.wav",
    "card": "kenney_click2.wav",
    "action": "kenney_click3.wav",
    "toggle_on": "kenney_switch1.wav",
    "toggle_off": "kenney_switch2.wav",
    "select": "kenney_rollover1.wav",
    "notification": "kenney_rollover2.wav",
    "success": "kenney_click3.wav",
    "error": "kenney_click2.wav",
}
UI_SOUND_DEFAULT_VOLUME = 15
UI_SOUND_DURATIONS = {
    "tap": 103,
    "nav": 86,
    "card": 57,
    "action": 89,
    "toggle_on": 324,
    "toggle_off": 318,
    "select": 237,
    "notification": 62,
    "success": 89,
    "error": 57,
}
UI_BUTTON_SOUND_MAP = {
    "navButton": "nav",
    "primaryButton": "action",
    "secondaryButton": "tap",
    "dangerButton": "tap",
    "cardAction": "card",
    "dropAddButton": "action",
    "followerAddButton": "action",
    "followerAddedButton": "tap",
    "softButton": "card",
    "windowControl": "nav",
    "dropsFocusClearButton": "card",
}
_INSTANCE_MUTEX_HANDLE = None
_UI_SOUND_PLAYER = None


class WaveFormatEx(ctypes.Structure):
    _fields_ = [
        ("wFormatTag", ctypes.c_ushort),
        ("nChannels", ctypes.c_ushort),
        ("nSamplesPerSec", ctypes.c_uint),
        ("nAvgBytesPerSec", ctypes.c_uint),
        ("nBlockAlign", ctypes.c_ushort),
        ("wBitsPerSample", ctypes.c_ushort),
        ("cbSize", ctypes.c_ushort),
    ]


class WaveHeader(ctypes.Structure):
    _fields_ = [
        ("lpData", ctypes.c_void_p),
        ("dwBufferLength", ctypes.c_uint),
        ("dwBytesRecorded", ctypes.c_uint),
        ("dwUser", ctypes.c_size_t),
        ("dwFlags", ctypes.c_uint),
        ("dwLoops", ctypes.c_uint),
        ("lpNext", ctypes.c_void_p),
        ("reserved", ctypes.c_size_t),
    ]


class UISoundPlayer:
    def __init__(self, enabled=True, volume=UI_SOUND_DEFAULT_VOLUME):
        self.enabled = bool(enabled)
        self.volume = max(0, min(100, int(volume)))
        self.directory = RESOURCE_ROOT / "assets" / "sounds"
        self._voices = {}
        self._next_voice_id = 0
        self._pcm_cache = {}
        self._winmm = None
        self.timer = QTimer()
        self.timer.setInterval(25)
        self.timer.timeout.connect(self._cleanup_finished)
        self._initialize_wave_output()

    def _initialize_wave_output(self):
        if sys.platform != "win32":
            return
        try:
            winmm = ctypes.WinDLL("winmm", use_last_error=True)
            winmm.waveOutOpen.argtypes = [
                ctypes.POINTER(ctypes.c_void_p),
                ctypes.c_uint,
                ctypes.POINTER(WaveFormatEx),
                ctypes.c_size_t,
                ctypes.c_size_t,
                ctypes.c_uint,
            ]
            winmm.waveOutOpen.restype = ctypes.c_uint
            winmm.waveOutPrepareHeader.argtypes = [ctypes.c_void_p, ctypes.POINTER(WaveHeader), ctypes.c_uint]
            winmm.waveOutPrepareHeader.restype = ctypes.c_uint
            winmm.waveOutWrite.argtypes = [ctypes.c_void_p, ctypes.POINTER(WaveHeader), ctypes.c_uint]
            winmm.waveOutWrite.restype = ctypes.c_uint
            winmm.waveOutUnprepareHeader.argtypes = [ctypes.c_void_p, ctypes.POINTER(WaveHeader), ctypes.c_uint]
            winmm.waveOutUnprepareHeader.restype = ctypes.c_uint
            winmm.waveOutReset.argtypes = [ctypes.c_void_p]
            winmm.waveOutReset.restype = ctypes.c_uint
            winmm.waveOutClose.argtypes = [ctypes.c_void_p]
            winmm.waveOutClose.restype = ctypes.c_uint
            self._winmm = winmm
        except (AttributeError, OSError, TypeError):
            self._winmm = None

    def set_volume(self, value):
        self.volume = max(0, min(100, int(value)))
        self._pcm_cache.clear()

    def _load_pcm(self, sound):
        key = (sound, self.volume)
        cached = self._pcm_cache.get(key)
        if cached is not None:
            return cached
        path = self.directory / UI_SOUND_FILES[sound]
        if not path.is_file() or self.volume <= 0:
            return None
        try:
            with wave.open(str(path), "rb") as source:
                channels = source.getnchannels()
                sample_rate = source.getframerate()
                sample_width = source.getsampwidth()
                frame_count = source.getnframes()
                if (
                    source.getcomptype() != "NONE"
                    or sample_width != 2
                    or channels not in (1, 2)
                    or sample_rate <= 0
                    or frame_count <= 0
                ):
                    return None
                samples = array.array("h")
                samples.frombytes(source.readframes(frame_count))
            if samples.itemsize != 2 or len(samples) != frame_count * channels:
                return None
            if sys.byteorder != "little":
                samples.byteswap()
            gain = self.volume / 100.0
            fade_frames = min(max(1, int(sample_rate * 0.004)), max(1, frame_count // 2))
            for frame in range(frame_count):
                envelope = min(1.0, (frame + 1) / fade_frames, (frame_count - frame) / fade_frames)
                multiplier = gain * envelope
                offset = frame * channels
                for channel in range(channels):
                    index = offset + channel
                    value = int(round(samples[index] * multiplier))
                    samples[index] = max(-32768, min(32767, value))
            if sys.byteorder != "little":
                samples.byteswap()
            pcm = samples.tobytes()
            result = (channels, sample_rate, pcm)
            self._pcm_cache[key] = result
            return result
        except (OSError, EOFError, wave.Error, OverflowError, ValueError):
            return None

    def play(self, name):
        sound = str(name or "")
        if not self.enabled or self.volume <= 0 or self._winmm is None or sound not in UI_SOUND_FILES:
            return False
        if len(self._voices) >= 24:
            self._cleanup_finished()
        if len(self._voices) >= 24:
            return False
        audio = self._load_pcm(sound)
        if audio is None:
            return False
        channels, sample_rate, pcm = audio
        wave_format = WaveFormatEx(1, channels, sample_rate, sample_rate * channels * 2, channels * 2, 16, 0)
        handle = ctypes.c_void_p()
        result = self._winmm.waveOutOpen(
            ctypes.byref(handle),
            0xFFFFFFFF,
            ctypes.byref(wave_format),
            0,
            0,
            0,
        )
        if result != 0 or not handle.value:
            return False
        buffer = ctypes.create_string_buffer(pcm)
        header = WaveHeader()
        header.lpData = ctypes.cast(buffer, ctypes.c_void_p)
        header.dwBufferLength = len(pcm)
        header.dwBytesRecorded = 0
        header.dwUser = 0
        header.dwFlags = 0
        header.dwLoops = 0
        header.lpNext = None
        header.reserved = 0
        header_size = ctypes.sizeof(WaveHeader)
        prepared = self._winmm.waveOutPrepareHeader(handle, ctypes.byref(header), header_size) == 0
        if not prepared:
            self._winmm.waveOutClose(handle)
            return False
        if self._winmm.waveOutWrite(handle, ctypes.byref(header), header_size) != 0:
            self._winmm.waveOutUnprepareHeader(handle, ctypes.byref(header), header_size)
            self._winmm.waveOutClose(handle)
            return False
        self._next_voice_id += 1
        self._voices[self._next_voice_id] = (handle, buffer, header)
        if not self.timer.isActive():
            self.timer.start()
        return True

    def _cleanup_finished(self):
        if self._winmm is None:
            self._voices.clear()
            self.timer.stop()
            return
        header_size = ctypes.sizeof(WaveHeader)
        for voice_id, (handle, buffer, header) in tuple(self._voices.items()):
            if not header.dwFlags & 1:
                continue
            if self._winmm.waveOutUnprepareHeader(handle, ctypes.byref(header), header_size) == 0:
                self._winmm.waveOutClose(handle)
                self._voices.pop(voice_id, None)
        if not self._voices:
            self.timer.stop()

    def shutdown(self):
        self.timer.stop()
        if self._winmm is None:
            self._voices.clear()
            return
        header_size = ctypes.sizeof(WaveHeader)
        for handle, buffer, header in tuple(self._voices.values()):
            self._winmm.waveOutReset(handle)
            self._winmm.waveOutUnprepareHeader(handle, ctypes.byref(header), header_size)
            self._winmm.waveOutClose(handle)
        self._voices.clear()


def _play_ui_sound(name):
    if _UI_SOUND_PLAYER is not None:
        _UI_SOUND_PLAYER.play(name)


class QLabel(QtLabel):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._i18n_source_text = None
        if args and isinstance(args[0], str):
            self._i18n_source_text = args[0]
            QtLabel.setText(self, translate_text(args[0]))

    def setText(self, value):
        self._i18n_source_text = str(value or "")
        QtLabel.setText(self, translate_text(self._i18n_source_text))

    def setToolTip(self, value):
        self._i18n_source_tooltip = str(value or "")
        QtLabel.setToolTip(self, translate_text(self._i18n_source_tooltip))


class QLineEdit(QtLineEdit):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._i18n_source_text = None
        if args and isinstance(args[0], str):
            self._i18n_source_text = args[0]
            QtLineEdit.setText(self, translate_text(args[0]))

    def setText(self, value):
        self._i18n_source_text = str(value or "")
        QtLineEdit.setText(self, translate_text(self._i18n_source_text))

    def setPlaceholderText(self, value):
        self._i18n_source_placeholder = str(value or "")
        QtLineEdit.setPlaceholderText(self, translate_text(self._i18n_source_placeholder))

    def setToolTip(self, value):
        self._i18n_source_tooltip = str(value or "")
        QtLineEdit.setToolTip(self, translate_text(self._i18n_source_tooltip))


class QComboBox(QtComboBox):
    def __init__(self, *args, **kwargs):
        self._i18n_item_sources = []
        super().__init__(*args, **kwargs)
        self.activated.connect(lambda index: _play_ui_sound("select"))

    def addItem(self, *args, **kwargs):
        values = list(args)
        source = None
        if values and isinstance(values[0], str):
            source = values[0]
            values[0] = translate_text(source)
        elif len(values) > 1 and isinstance(values[1], str):
            source = values[1]
            values[1] = translate_text(source)
        self._i18n_item_sources.append(source)
        super().addItem(*values, **kwargs)

    def addItems(self, values):
        sources = [str(value) for value in values]
        self._i18n_item_sources.extend(sources)
        super().addItems([translate_text(value) for value in sources])

    def insertItem(self, index, *args, **kwargs):
        values = list(args)
        source = None
        if values and isinstance(values[0], str):
            source = values[0]
            values[0] = translate_text(source)
        elif len(values) > 1 and isinstance(values[1], str):
            source = values[1]
            values[1] = translate_text(source)
        self._i18n_item_sources.insert(index, source)
        super().insertItem(index, *values, **kwargs)

    def setItemText(self, index, value):
        source = str(value or "")
        while len(self._i18n_item_sources) <= index:
            self._i18n_item_sources.append(None)
        self._i18n_item_sources[index] = source
        super().setItemText(index, translate_text(source))

    def currentText(self):
        index = self.currentIndex()
        if 0 <= index < len(self._i18n_item_sources):
            source = self._i18n_item_sources[index]
            if source is not None:
                return source
        return super().currentText()

    def findText(self, value, *args, **kwargs):
        return super().findText(translate_text(str(value or "")), *args, **kwargs)

    def setCurrentText(self, value):
        super().setCurrentText(translate_text(str(value or "")))

    def clear(self):
        self._i18n_item_sources.clear()
        super().clear()

    def setToolTip(self, value):
        self._i18n_source_tooltip = str(value or "")
        QtComboBox.setToolTip(self, translate_text(self._i18n_source_tooltip))


def acquire_single_instance():
    global _INSTANCE_MUTEX_HANDLE
    if sys.platform != "win32":
        return True
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    create_mutex = kernel32.CreateMutexW
    create_mutex.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_wchar_p]
    create_mutex.restype = ctypes.c_void_p
    ctypes.set_last_error(0)
    handle = create_mutex(None, 1, "Local\\TwitchFarmingQt6SingleInstance")
    error = ctypes.get_last_error()
    if not handle:
        raise OSError(error, "Не удалось создать mutex экземпляра приложения.")
    if error == 183:
        kernel32.CloseHandle(handle)
        return False
    _INSTANCE_MUTEX_HANDLE = handle
    return True


SVG_ICON_PATHS = {
    "external": '<path d="M14 4h6v6"/><path d="M20 4 10 14"/><path d="M17 13v6a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V8a1 1 0 0 1 1-1h6"/>',
    "swap": '<path d="M4 8h15"/><path d="m15 4 4 4-4 4"/><path d="M20 16H5"/><path d="m9 12-4 4 4 4"/>',
    "settings": "<circle cx=\"12\" cy=\"12\" r=\"3\"/><path d=\"M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 0 1 0 2.83 2 2 0 0 1-2.83 0l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-2 2 2 2 0 0 1-2-2v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 0 1-2.83 0 2 2 0 0 1 0-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1-2-2 2 2 0 0 1 2-2h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 0 1 0-2.83 2 2 0 0 1 2.83 0l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 2-2 2 2 0 0 1 2 2v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 0 1 2.83 0 2 2 0 0 1 0 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 0 1 2 2 2 2 0 0 1-2 2h-.09a1.65 1.65 0 0 0-1.51 1z\"/>",
    "trash": '<path d="M4 7h16"/><path d="M10 11v6M14 11v6"/><path d="m6 7 1 13h10l1-13"/><path d="M9 7V4h6v3"/>',
    "minimize": '<path d="M5 18h14"/>',
    "maximize": '<rect x="5" y="5" width="14" height="14" rx="1.5"/>',
    "restore": '<rect x="8" y="4" width="12" height="12" rx="1.5"/><path d="M16 16v3a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V9a1 1 0 0 1 1-1h3"/>',
    "close": '<path d="m6 6 12 12M18 6 6 18"/>',
    "plus": "<rect x=\"3\" y=\"3\" width=\"18\" height=\"18\" rx=\"4\"/><line x1=\"12\" y1=\"8\" x2=\"12\" y2=\"16\"/><line x1=\"8\" y1=\"12\" x2=\"16\" y2=\"12\"/>",
    "play": '<path d="m8 5 11 7-11 7V5Z"/>',
    "stop": '<rect x="6" y="4" width="4" height="16" rx="1.5"/><rect x="14" y="4" width="4" height="16" rx="1.5"/>',
    "refresh": "<path d=\"M3 12a9 9 0 0 1 9-9 9.75 9.75 0 0 1 6.74 2.74L21 8\"/><path d=\"M21 3v5h-5\"/><path d=\"M21 12a9 9 0 0 1-9 9 9.75 9.75 0 0 1-6.74-2.74L3 16\"/><path d=\"M8 16H3v5\"/>",
    "folder": '<path d="M3.5 7.5h6l2 2h9v9a1.5 1.5 0 0 1-1.5 1.5h-14A1.5 1.5 0 0 1 3.5 18.5v-11Z"/><path d="M3.5 9.5V6.8A1.8 1.8 0 0 1 5.3 5h4.2l2 2H18"/>',
    "save": '<path d="M5 4h12l3 3v13H4V4h1Z"/><path d="M8 4v6h8V4M8 20v-6h8v6"/>',
    "logout": '<path d="M10 5H5a1 1 0 0 0-1 1v12a1 1 0 0 0 1 1h5"/><path d="M14 8l4 4-4 4M18 12H9"/>',
    "login": '<path d="M14 5h5a1 1 0 0 1 1 1v12a1 1 0 0 1-1 1h-5"/><path d="m10 8-4 4 4 4M6 12h10"/>',
    "download": '<path d="M12 3v12"/><path d="m7 10 5 5 5-5"/><path d="M4 19v2h16v-2"/>',
    "palette": '<path d="M12 3a9 9 0 1 0 0 18h1.2a1.8 1.8 0 0 0 1.4-3c-.9-1.1-.1-2.7 1.3-2.7H18a3 3 0 0 0 3-3A9 9 0 0 0 12 3Z"/><circle cx="7.5" cy="11" r="1"/><circle cx="10" cy="7.5" r="1"/><circle cx="15" cy="7.5" r="1"/><circle cx="17" cy="11" r="1"/>',
    "image": '<rect x="3.5" y="4.5" width="17" height="15" rx="2"/><circle cx="9" cy="10" r="1.5"/><path d="m5 17 5-5 3.5 3.5 2.5-2.5 3 3"/>',
    "github": '<path d="M9 19c-4 .9-4-2-5-2.5M14 21v-3.1a2.7 2.7 0 0 0-.8-2.1c2.7-.3 5.5-1.3 5.5-6A4.7 4.7 0 0 0 17.4 6.5 4.3 4.3 0 0 0 17.3 3S16.3 2.7 14 4.2a12.4 12.4 0 0 0-5 0C6.7 2.7 5.7 3 5.7 3a4.3 4.3 0 0 0-.1 3.5 4.7 4.7 0 0 0-1.3 3.3c0 4.7 2.8 5.7 5.5 6A2.7 2.7 0 0 0 9 18v3"/>',
    "channels": '<rect x="3.5" y="4" width="7" height="7" rx="1.4"/><rect x="13.5" y="4" width="7" height="7" rx="1.4"/><rect x="3.5" y="14" width="7" height="7" rx="1.4"/><rect x="13.5" y="14" width="7" height="7" rx="1.4"/>',
    "drops": '<path d="M12 3.5c2.6 3.3 6.5 7.3 6.5 11.1a6.5 6.5 0 0 1-13 0C5.5 10.8 9.4 6.8 12 3.5Z"/><path d="M9 15.5a3 3 0 0 0 3 3"/>',
    "followers": '<circle cx="9" cy="8" r="3"/><path d="M3.5 19a5.5 5.5 0 0 1 11 0"/><path d="M16 5.5a3 3 0 0 1 0 5.8M17 14a4.5 4.5 0 0 1 3.5 4.4"/>',
    "bets": '<path d="M4 19V5M4 19h16"/><path d="m6.5 15 4-4 3 2 5-6"/><path d="M15.5 7H19v3.5"/>',
    "events": '<path d="M5 4h14v16H5z"/><path d="M8 8h8M8 12h8M8 16h5"/>',
    "about": '<circle cx="12" cy="12" r="9"/><path d="M12 11v5M12 7.5h.01"/>',
    "list": '<path d="M9 6h11M9 12h11M9 18h11"/><path d="M4 6h.01M4 12h.01M4 18h.01"/>',
    "inventory": '<path d="m4 8 8-4 8 4-8 4-8-4Z"/><path d="M4 8v8l8 4 8-4V8M12 12v8"/>',
    "gift": '<path d="M4 10h16v10H4zM3 7h18v3H3z"/><path d="M12 7v13"/><path d="M12 7H8.5a2 2 0 1 1 2-2c0 1.1 1.5 2 1.5 2ZM12 7h3.5a2 2 0 1 0-2-2c0 1.1-1.5 2-1.5 2Z"/>',
    "check": '<path d="m5 12 4.5 4.5L19 7"/>',
    "power": '<path d="M12 3v9"/><path d="M6.3 6.8a8 8 0 1 0 11.4 0"/>',
    "coin": '<ellipse cx="12" cy="7" rx="8" ry="3.5"/><path d="M4 7v10c0 1.9 3.6 3.5 8 3.5s8-1.6 8-3.5V7M4 12c0 1.9 3.6 3.5 8 3.5s8-1.6 8-3.5"/>'
}
_SVG_ICON_STROKE_WIDTHS = {"refresh": 2.0, "settings": 1.9, "plus": 2.0, "stop": 2.0}
_SVG_ICON_CACHE = {}
_SVG_ICON_RENDERERS = {}
_BUTTON_ANIMATION_MANAGER = None


def _svg_icon_renderer(name, color):
    key = (str(name), str(color))
    renderer = _SVG_ICON_RENDERERS.get(key)
    if renderer is not None:
        return renderer
    path = SVG_ICON_PATHS.get(str(name))
    if not path:
        return None
    stroke_width = _SVG_ICON_STROKE_WIDTHS.get(str(name), 1.8)
    document = (
        '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" color="' +
        str(color) + '" stroke="currentColor" stroke-width="' + str(stroke_width) +
        '" stroke-linecap="round" stroke-linejoin="round">' + path + '</svg>'
    )
    renderer = QSvgRenderer(QByteArray(document.encode("utf-8")))
    if not renderer.isValid():
        return None
    _SVG_ICON_RENDERERS[key] = renderer
    return renderer


class AnimatedSvgIconEngine(QIconEngine):
    def __init__(self, button):
        super().__init__()
        self.button_ref = weakref.ref(button) if button is not None else lambda: None

    def key(self):
        return "TwitchFarmingAnimatedSvgIcon"

    def clone(self):
        return AnimatedSvgIconEngine(self.button_ref())

    def actualSize(self, size, mode, state):
        return size

    def pixmap(self, size, mode, state):
        pixmap = QPixmap(size)
        pixmap.fill(Qt.GlobalColor.transparent)
        painter = QPainter(pixmap)
        self.paint(painter, QRectF(0, 0, size.width(), size.height()), mode, state)
        painter.end()
        return pixmap

    def paint(self, painter, rect, mode, state):
        button = self.button_ref()
        if button is None or not button._svg_icon_name:
            return
        renderer = _svg_icon_renderer(button._svg_icon_name, button._svg_icon_color)
        if renderer is None:
            return
        angle, scale_x, scale_y, shift_x, shift_y = button._icon_transform()
        center = rect.center()
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.translate(center.x() + shift_x, center.y() + shift_y)
        painter.rotate(angle)
        painter.scale(scale_x, scale_y)
        painter.translate(-center.x(), -center.y())
        renderer.render(painter, QRectF(rect))
        painter.restore()


class ButtonAnimationManager(QObject):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._buttons = weakref.WeakSet()
        self._timer = QTimer(self)
        self._timer.setInterval(16)
        self._timer.timeout.connect(self._tick)

    def activate(self, button):
        self._buttons.add(button)
        if not self._timer.isActive():
            self._timer.start()

    def _tick(self):
        now = time.monotonic()
        active = False
        for button in tuple(self._buttons):
            try:
                button._ripple_waves = [
                    wave for wave in button._ripple_waves
                    if now - wave[2] < 0.38
                ]
                icon_active = bool(
                    button._icon_animation_started
                    and now - button._icon_animation_started < button._icon_animation_duration
                )
                if not icon_active:
                    button._icon_animation_started = 0.0
                if button._ripple_waves or icon_active:
                    button.update()
                    active = True
                else:
                    self._buttons.discard(button)
            except RuntimeError:
                self._buttons.discard(button)
        if not active:
            self._timer.stop()


def _button_animation_manager():
    global _BUTTON_ANIMATION_MANAGER
    if _BUTTON_ANIMATION_MANAGER is None:
        _BUTTON_ANIMATION_MANAGER = ButtonAnimationManager(QApplication.instance())
    return _BUTTON_ANIMATION_MANAGER



def _svg_icon_pixmap(name, color, size, device_pixel_ratio=1.0):
    dpr = max(1.0, float(device_pixel_ratio or 1.0))
    key = (str(name), str(color), int(size), round(dpr, 3))
    cached = _SVG_ICON_CACHE.get(key)
    if cached is not None:
        return cached
    path = SVG_ICON_PATHS.get(str(name))
    if not path:
        return QPixmap()
    stroke_width = _SVG_ICON_STROKE_WIDTHS.get(str(name), 1.8)
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" color="' +
           str(color) + '" stroke="currentColor" stroke-width="' + str(stroke_width) +
           '" stroke-linecap="round" stroke-linejoin="round">' + path + '</svg>')
    renderer = QSvgRenderer(QByteArray(svg.encode("utf-8")))
    if not renderer.isValid():
        return QPixmap()
    physical_size = max(1, int(round(int(size) * dpr)))
    pixmap = QPixmap(physical_size, physical_size)
    pixmap.setDevicePixelRatio(dpr)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
    renderer.render(painter, QRectF(0, 0, int(size), int(size)))
    painter.end()
    _SVG_ICON_CACHE[key] = pixmap
    return pixmap


class QPushButton(QtPushButton):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.clicked.connect(lambda checked=False: self._play_button_sound(checked))
        self._i18n_source_text = None
        if args and isinstance(args[0], str):
            self._i18n_source_text = args[0]
            QtPushButton.setText(self, translate_text(args[0]))
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self._svg_icon_name = ""
        self._svg_icon_size = 16
        self._svg_icon_danger = False
        self._svg_icon_hovered = False
        self._svg_icon_dpr = 0.0
        self._svg_icon_color = "#A1A1AA"
        self._icon_animation_started = 0.0
        self._icon_animation_duration = 0.28
        self._ripple_waves = []

    def _play_button_sound(self, checked=False):
        if self.isCheckable():
            _play_ui_sound("toggle_on" if checked else "toggle_off")
            return
        _play_ui_sound(UI_BUTTON_SOUND_MAP.get(self.objectName(), "tap"))

    def setText(self, value):
        self._i18n_source_text = str(value or "")
        QtPushButton.setText(self, translate_text(self._i18n_source_text))

    def setToolTip(self, value):
        self._i18n_source_tooltip = str(value or "")
        QtPushButton.setToolTip(self, translate_text(self._i18n_source_tooltip))

    def setObjectName(self, name):
        super().setObjectName(name)
        if getattr(self, "_svg_icon_name", ""):
            self._refreshSvgIcon()

    def setSvgIcon(self, name, size=16, danger=False):
        self._svg_icon_name = str(name or "")
        self._svg_icon_size = max(8, int(size))
        self._svg_icon_danger = bool(danger)
        self._refreshSvgIcon()

    def _refreshSvgIcon(self):
        if not self._svg_icon_name:
            return
        dpr = float(self.devicePixelRatioF())
        accent = self.objectName() == "primaryButton"
        color = "#EF4444" if self._svg_icon_danger and self._svg_icon_hovered else (
            "#FFFFFF" if accent or self._svg_icon_hovered else "#A1A1AA"
        )
        if not self.isEnabled():
            color = "#777181" if accent else "#666671"
        self._svg_icon_dpr = dpr
        if color == self._svg_icon_color and not self.icon().isNull():
            return
        self._svg_icon_color = color
        self.setIcon(QIcon(AnimatedSvgIconEngine(self)))
        self.setIconSize(QSize(self._svg_icon_size, self._svg_icon_size))

    def _icon_transform(self):
        if not self._icon_animation_started:
            return 0.0, 1.0, 1.0, 0.0, 0.0
        progress = (time.monotonic() - self._icon_animation_started) / self._icon_animation_duration
        progress = max(0.0, min(1.0, progress))
        peak = math.sin(math.pi * progress)
        name = self._svg_icon_name
        angle = 0.0
        scale_x = 1.0
        scale_y = 1.0
        shift_x = 0.0
        shift_y = 0.0
        if name == "refresh":
            angle = 360.0 * progress
        elif name == "settings":
            angle = 60.0 * peak
        elif name in ("plus", "close"):
            angle = 90.0 * peak
            scale_x = scale_y = 1.0 + 0.12 * peak
        elif name in ("stop", "play", "power", "check"):
            if progress < 0.4:
                scale = 0.82 + 0.26 * (progress / 0.4)
            else:
                scale = 1.08 - 0.08 * ((progress - 0.4) / 0.6)
            scale_x = scale_y = scale
        elif name in ("external", "login"):
            shift_x = 3.0 * peak
            shift_y = -3.0 * peak if name == "external" else 0.0
        elif name == "logout":
            shift_x = -3.0 * peak
        elif name == "swap":
            shift_x = 2.5 * math.sin(progress * math.pi * 2.0)
        elif name in ("trash", "folder", "palette"):
            angle = (
                -12.0 + 18.0 * min(1.0, progress / 0.45)
                if progress < 0.45 else 6.0 * (1.0 - (progress - 0.45) / 0.55)
            )
        elif name in ("drops", "gift", "coin", "download", "bets"):
            shift_y = -3.0 * peak
        else:
            if progress < 0.45:
                scale = 0.86 + 0.20 * (progress / 0.45)
            else:
                scale = 1.06 - 0.06 * ((progress - 0.45) / 0.55)
            scale_x = scale_y = scale
        return angle, scale_x, scale_y, shift_x, shift_y

    def _ripple_corner_radius(self):
        radii = {
            "windowControl": 6.0,
            "navButton": 9.0,
            "cardAction": 6.0,
            "followerAddButton": 7.0,
            "followerAddedButton": 7.0,
            "dropsFilter": 7.0,
            "smallDanger": 6.0
        }
        return radii.get(self.objectName(), 7.0)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and self.isEnabled():
            position = event.position()
            now = time.monotonic()
            self._ripple_waves.append((float(position.x()), float(position.y()), now))
            self._ripple_waves = self._ripple_waves[-4:]
            if self._svg_icon_name:
                self._icon_animation_started = now
            _button_animation_manager().activate(self)
        super().mousePressEvent(event)

    def paintEvent(self, event):
        super().paintEvent(event)
        if not self._ripple_waves:
            return
        now = time.monotonic()
        accent = self.objectName() == "primaryButton" or (
            self.objectName() == "navButton" and self.isChecked()
        )
        color = QColor(255, 255, 255, 0) if accent else QColor(167, 139, 250, 0)
        max_radius = math.hypot(float(self.width()), float(self.height()))
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        clip = QPainterPath()
        radius = self._ripple_corner_radius()
        clip.addRoundedRect(QRectF(self.rect()), radius, radius)
        painter.setClipPath(clip)
        painter.setPen(Qt.PenStyle.NoPen)
        for x, y, started in self._ripple_waves:
            progress = max(0.0, min(1.0, (now - started) / 0.38))
            eased = 1.0 - (1.0 - progress) ** 3
            alpha = max(0, min(255, int(round(255.0 * 0.24 * (1.0 - progress)))))
            color.setAlpha(alpha)
            painter.setBrush(color)
            painter.drawEllipse(QPointF(x, y), max_radius * eased, max_radius * eased)
        painter.end()

    def enterEvent(self, event):
        self._svg_icon_hovered = True
        super().enterEvent(event)
        self._refreshSvgIcon()

    def leaveEvent(self, event):
        self._svg_icon_hovered = False
        super().leaveEvent(event)
        self._refreshSvgIcon()

    def changeEvent(self, event):
        super().changeEvent(event)
        if event.type() == QEvent.Type.EnabledChange:
            self._refreshSvgIcon()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if self._svg_icon_name and abs(float(self.devicePixelRatioF()) - self._svg_icon_dpr) > 0.01:
            self._refreshSvgIcon()


class SvgIconLabel(QLabel):
    def __init__(self, name, size=16, color="#D9C4FF", parent=None):
        super().__init__(parent)
        self.icon_name = str(name or "")
        self.icon_size = max(8, int(size))
        self.icon_color = str(color)
        self.setFixedSize(self.icon_size, self.icon_size)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.refresh()

    def refresh(self):
        pixmap = _svg_icon_pixmap(self.icon_name, self.icon_color, self.icon_size, self.devicePixelRatioF())
        if not pixmap.isNull():
            self.setPixmap(pixmap)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.refresh()


class TaskSignals(QObject):
    finished = Signal(str, object, str)


class ApiTask(QRunnable):
    def __init__(self, token, function, args=()):
        super().__init__()
        self.token = token
        self.function = function
        self.args = args
        self.signals = TaskSignals()

    def run(self):
        try:
            result = self.function(*self.args)
            self.signals.finished.emit(self.token, result, "")
        except BaseException as error:
            self.signals.finished.emit(self.token, None, str(error) or error.__class__.__name__)


class ImageSignals(QObject):
    finished = Signal(str, bytes, str)


def _normalize_kick_reward_image_url(value):
    value = str(value or "").strip()
    if value.startswith("//"):
        value = "https:" + value
    try:
        parsed = urlsplit(value)
        if (
            parsed.scheme.lower() == "https"
            and (parsed.hostname or "").lower() == "files.kick.com"
            and parsed.path.lower().startswith("/drops/reward-image/")
        ):
            return urlunsplit(("https", "ext.cdn.kick.com", parsed.path, parsed.query, parsed.fragment))
    except (TypeError, ValueError):
        return value
    return value


class ImageTask(QRunnable):
    def __init__(self, url, cache_path, image_fetcher=None):
        super().__init__()
        self.url = _normalize_kick_reward_image_url(url)
        self.cache_path = cache_path
        self.image_fetcher = image_fetcher
        self.signals = ImageSignals()

    def run(self):
        try:
            if self.cache_path.is_file():
                data = self.cache_path.read_bytes()
            else:
                if self.url.startswith(("https://files.kick.com/", "https://ext.cdn.kick.com/")):
                    data = self.image_fetcher(self.url) if callable(self.image_fetcher) else None
                    if data is None:
                        from curl_cffi import requests as curl_requests
                        response = curl_requests.get(
                            self.url,
                            headers={
                                "Accept": "image/avif,image/webp,image/apng,image/svg+xml,image/*,*/*;q=0.8",
                                "Accept-Language": "en-US,en;q=0.9",
                                "Origin": "https://kick.com",
                                "Referer": "https://kick.com/",
                                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/138.0.0.0 Safari/537.36",
                                "Sec-Fetch-Dest": "image",
                                "Sec-Fetch-Mode": "no-cors",
                                "Sec-Fetch-Site": "cross-site",
                            },
                            timeout=12,
                            impersonate="chrome",
                            allow_redirects=True,
                        )
                        if response.status_code != 200:
                            raise RuntimeError(f"HTTP Error {response.status_code}: {response.reason}")
                        data = response.content[:4 * 1024 * 1024 + 1]
                else:
                    request = urllib.request.Request(self.url, headers={"User-Agent": "Twitch-Farming/Qt"})
                    with urllib.request.urlopen(request, timeout=12) as response:
                        data = response.read(4 * 1024 * 1024 + 1)
                if not data or len(data) > 4 * 1024 * 1024:
                    raise RuntimeError("Изображение пустое или слишком большое.")
                self.cache_path.parent.mkdir(parents=True, exist_ok=True)
                self.cache_path.write_bytes(data)
            self.signals.finished.emit(self.url, data, "")
        except Exception as error:
            self.signals.finished.emit(self.url, b"", str(error))


class ImageCache(QObject):
    def __init__(self, pool, parent=None, image_fetcher=None):
        super().__init__(parent)
        self.pool = pool
        self.image_fetcher = image_fetcher
        self.data = {}
        self.pending = set()
        self.waiting = {}

    def request(self, label, url, circular=False, cache_group="currency"):
        value = _normalize_kick_reward_image_url(url)
        if not value.startswith("https://"):
            return
        try:
            label.setProperty("imageUrl", value)
            if value in self.data:
                self._set_label(label, self.data[value], circular)
                return
            self.waiting.setdefault(value, []).append((weakref.ref(label), circular))
            if value in self.pending:
                return
            self.pending.add(value)
            suffix = Path(value.split("?", 1)[0]).suffix.lower()
            if suffix not in (".png", ".webp", ".jpg", ".jpeg", ".svg", ".gif"):
                suffix = ".img"
            key = hashlib.sha256(value.encode("utf-8")).hexdigest()
            folder = "avatars" if circular else str(cache_group or "currency")
            cache_path = APP_DIR / "image_cache" / folder / (key + suffix)
            task = ImageTask(value, cache_path, self.image_fetcher)
            task.signals.finished.connect(self._image_ready)
            self.pool.start(task)
        except Exception as error:
            self.pending.discard(value)
            self.waiting.pop(value, None)
            _log_ui_exception("загрузка иконки " + value[:120], error)

    def _image_ready(self, url, data, error):
        self.pending.discard(url)
        if error:
            _log_ui_exception("загрузка иконки " + str(url)[:120], RuntimeError(str(error)))
        if data:
            self.data[url] = data
        targets = self.waiting.pop(url, [])
        for reference, circular in targets:
            try:
                label = reference()
                if label is not None and label.property("imageUrl") == url and data:
                    self._set_label(label, data, circular)
            except Exception as render_error:
                _log_ui_exception("отрисовка загруженной иконки " + str(url)[:120], render_error)

    def _set_label(self, label, data, circular):
        pixmap = QPixmap()
        if data.lstrip().startswith(b"<svg") or b"<svg" in data[:500]:
            renderer = QSvgRenderer(QByteArray(data))
            if renderer.isValid():
                pixmap = QPixmap(256, 256)
                pixmap.fill(Qt.GlobalColor.transparent)
                painter = QPainter(pixmap)
                renderer.render(painter)
                painter.end()
        else:
            pixmap.loadFromData(data)
        if pixmap.isNull():
            return
        width = max(1, label.width() or label.minimumWidth() or label.sizeHint().width())
        height = max(1, label.height() or label.minimumHeight() or label.sizeHint().height())
        edge = max(1, min(width, height))
        if circular:
            scaled = pixmap.scaled(edge, edge, Qt.AspectRatioMode.KeepAspectRatioByExpanding, Qt.TransformationMode.SmoothTransformation)
            result = QPixmap(edge, edge)
            result.fill(Qt.GlobalColor.transparent)
            painter = QPainter(result)
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            path = QPainterPath()
            path.addEllipse(0, 0, edge, edge)
            painter.setClipPath(path)
            source_rect = QRect(max(0, (scaled.width() - edge) // 2), max(0, (scaled.height() - edge) // 2), edge, edge)
            painter.drawPixmap(QRect(0, 0, edge, edge), scaled, source_rect)
            painter.end()
            pixmap = result
        else:
            pixmap = pixmap.scaled(width, height, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
        label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        label.setPixmap(pixmap)


class TwitchLogo(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(52, 52)
        self.setMouseTracking(True)
        self._hovered = False
        self._look_x = 0.0
        self._look_y = 0.0
        self._target_x = 0.0
        self._target_y = 0.0
        self._eye_height = 4.8
        self._target_eye_height = 4.8
        self._action_until = 0.0
        self._blink_until = 0.0
        self._blink_phase = 0
        self._next_action = time.monotonic() + random.uniform(2.2, 4.0)
        self.eye_timer = QTimer(self)
        self.eye_timer.timeout.connect(self._tick)
        self.eye_timer.start(30)

    def _set_gaze_from_position(self, position):
        width = max(1.0, float(self.width()))
        height = max(1.0, float(self.height()))
        self._target_x = max(-1.5, min(1.5, (float(position.x()) / width - 0.5) * 3.0))
        self._target_y = max(-0.8, min(0.8, (float(position.y()) / height - 0.5) * 1.6))

    def enterEvent(self, event):
        self._hovered = True
        self._set_gaze_from_position(self.mapFromGlobal(QCursor.pos()))
        super().enterEvent(event)

    def leaveEvent(self, event):
        self._hovered = False
        self._target_x = 0.0
        self._target_y = 0.0
        self._target_eye_height = 4.8
        self._action_until = 0.0
        self._blink_until = 0.0
        self._blink_phase = 0
        self._next_action = time.monotonic() + random.uniform(2.2, 4.0)
        super().leaveEvent(event)

    def mouseMoveEvent(self, event):
        if self._hovered:
            self._set_gaze_from_position(event.position())
        super().mouseMoveEvent(event)

    def _tick(self):
        now = time.monotonic()
        if self._hovered:
            self._blink_phase = 0
            self._target_eye_height = 3.2
            self._eye_height += (self._target_eye_height - self._eye_height) * 0.28
        elif self._blink_phase == 1:
            self._eye_height += (0.3 - self._eye_height) * 0.82
            if self._eye_height <= 0.55:
                self._eye_height = 0.3
                self._blink_phase = 2
                self._blink_until = now + 0.12
        elif self._blink_phase == 2:
            self._eye_height = 0.3
            if now >= self._blink_until:
                self._blink_phase = 3
        elif self._blink_phase == 3:
            self._eye_height += (4.8 - self._eye_height) * 0.38
            if self._eye_height >= 4.55:
                self._eye_height = 4.8
                self._blink_phase = 0
        else:
            if now >= self._action_until:
                self._target_x = 0.0
                self._target_y = 0.0
                self._target_eye_height = 4.8
                if now >= self._next_action:
                    action = random.choice(("look", "squint", "blink"))
                    self._next_action = now + random.uniform(2.2, 4.0)
                    if action == "look":
                        self._action_until = now + random.uniform(0.65, 1.2)
                        self._target_x = random.uniform(-1.5, 1.5)
                        self._target_y = random.uniform(-0.8, 0.8)
                    elif action == "squint":
                        self._action_until = now + random.uniform(0.65, 1.2)
                        self._target_eye_height = 2.2
                    else:
                        self._blink_phase = 1
            self._eye_height += (self._target_eye_height - self._eye_height) * 0.28
        self._look_x += (self._target_x - self._look_x) * 0.2
        self._look_y += (self._target_y - self._look_y) * 0.2
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.scale(self.width() / 24.0, self.height() / 24.0)
        parallax_x = self._look_x * 0.35
        parallax_y = self._look_y * 0.35
        extrusion = QPolygonF([
            QPointF(4 - 1.6, 2 + 1.6),
            QPointF(21 - 1.6, 2 + 1.6),
            QPointF(21 - 1.6, 14 + 1.6),
            QPointF(16 - 1.6, 19 + 1.6),
            QPointF(11 - 1.6, 19 + 1.6),
            QPointF(8 - 1.6, 22 + 1.6),
            QPointF(8 - 1.6, 19 + 1.6),
            QPointF(4 - 1.6, 19 + 1.6)
        ])
        painter.setBrush(QColor("#5B21B6"))
        painter.drawPolygon(extrusion)
        body = QPolygonF([
            QPointF(5 + parallax_x, 1.5 + parallax_y),
            QPointF(22 + parallax_x, 1.5 + parallax_y),
            QPointF(22 + parallax_x, 13.5 + parallax_y),
            QPointF(17 + parallax_x, 18.5 + parallax_y),
            QPointF(12 + parallax_x, 18.5 + parallax_y),
            QPointF(9 + parallax_x, 21.5 + parallax_y),
            QPointF(9 + parallax_x, 18.5 + parallax_y),
            QPointF(5 + parallax_x, 18.5 + parallax_y)
        ])
        painter.setBrush(QColor("#8B5CF6"))
        painter.drawPolygon(body)
        screen = QPolygonF([
            QPointF(7.5 + parallax_x, 4 + parallax_y),
            QPointF(19.5 + parallax_x, 4 + parallax_y),
            QPointF(19.5 + parallax_x, 12.5 + parallax_y),
            QPointF(16.2 + parallax_x, 15.8 + parallax_y),
            QPointF(12.2 + parallax_x, 15.8 + parallax_y),
            QPointF(10.2 + parallax_x, 17.8 + parallax_y),
            QPointF(10.2 + parallax_x, 15.8 + parallax_y),
            QPointF(7.5 + parallax_x, 15.8 + parallax_y)
        ])
        painter.setBrush(QColor("#F8FAFC"))
        painter.drawPolygon(screen)
        eye_y = 7.2 + (4.8 - self._eye_height) / 2.0 + parallax_y + self._look_y
        eye_x = parallax_x + self._look_x
        painter.setBrush(QColor("#1E1B2E"))
        painter.drawRoundedRect(QRectF(10.6 + eye_x, eye_y, 2.0, self._eye_height), 0.6, 0.6)
        painter.drawRoundedRect(QRectF(15.2 + eye_x, eye_y, 2.0, self._eye_height), 0.6, 0.6)
        painter.end()

class TitleBar(QFrame):
    minimizeRequested = Signal()
    maximizeRequested = Signal()
    closeRequested = Signal()
    searchChanged = Signal(str)
    languageChanged = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("titleBar")
        self.setFixedHeight(46)
        self.drag_offset = None
        row = QHBoxLayout(self)
        row.setContentsMargins(14, 0, 8, 0)
        row.setSpacing(9)
        self.search = QLineEdit()
        self.search.setObjectName("titleSearch")
        self.search.setPlaceholderText("⌕   Поиск каналов...")
        self.search.setClearButtonEnabled(True)
        self.search.setMaximumWidth(340)
        self.search.setMinimumWidth(210)
        self.search.setFixedHeight(28)
        self.search.setContextMenuPolicy(Qt.ContextMenuPolicy.NoContextMenu)
        self.search.textChanged.connect(self.searchChanged.emit)
        row.addWidget(self.search)
        row.addStretch()
        self.status = QLabel("● НЕ ЗАПУЩЕН")
        self.status.setObjectName("titleStatus")
        self.status.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.status.setMinimumWidth(92)
        self.status.setMaximumWidth(150)
        self.status.setFixedHeight(23)
        row.addWidget(self.status)
        points_holder = QWidget()
        points_row = QHBoxLayout(points_holder)
        points_row.setContentsMargins(4, 0, 4, 0)
        points_row.setSpacing(5)
        self.points_icon = SvgIconLabel("coin", 15, "#D9C4FF")
        points_row.addWidget(self.points_icon)
        self.points = QLabel("+0 очков")
        self.points.setObjectName("sessionPoints")
        self.points.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.points.setMinimumWidth(78)
        self.points.setFixedHeight(24)
        points_row.addWidget(self.points)
        points_holder.setMinimumWidth(104)
        row.addWidget(points_holder)
        self.timer = QLabel("00:00:00")
        self.timer.setObjectName("sessionTimer")
        self.timer.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.timer.setFixedHeight(24)
        row.addWidget(self.timer)
        self.language_combo = QComboBox()
        self.language_combo.setObjectName("languageCombo")
        self.language_combo.addItem("RU", "ru")
        self.language_combo.addItem("EN", "en")
        self.language_combo.setFixedSize(74, 28)
        self.language_combo.setMinimumContentsLength(2)
        self.language_combo.setToolTip("Язык интерфейса / Interface language")
        self.language_combo.currentIndexChanged.connect(lambda index: self.languageChanged.emit(str(self.language_combo.itemData(index) or "ru")))
        row.addWidget(self.language_combo)
        for icon_name, signal in (("minimize", self.minimizeRequested), ("maximize", self.maximizeRequested), ("close", self.closeRequested)):
            button = QPushButton()
            button.setObjectName("windowControl")
            button.setSvgIcon(icon_name, 16)
            button.setFixedSize(30, 28)
            button.clicked.connect(signal.emit)
            row.addWidget(button)
            if icon_name == "maximize":
                self.maximize_button = button

    def set_status(self, text, color):
        value = str(text or "НЕ ЗАПУЩЕН").replace("●", "").strip()
        aliases = (
            ("РАБОТАЕТ", "РАБОТАЕТ"),
            ("НЕ ЗАПУЩЕН", "НЕ ЗАПУЩЕН"),
            ("ПОДКЛЮЧ", "ПОДКЛЮЧЁН"),
            ("ОШИБ", "ОШИБКА"),
            ("НЕТ ДОСТУПНЫХ", "НЕТ КАНАЛОВ"),
            ("СИНХРОНИЗАЦИЯ", "СИНХРОНИЗАЦИЯ")
        )
        for marker, label in aliases:
            if marker in value.upper():
                value = label
                break
        self.status.setText(translate_text("● {status}").format(status=value[:18]))
        self.status.setStyleSheet("color:" + str(color or "#A9A2B4"))

    def set_timer(self, value):
        self.timer.setText(value)

    def set_maximized(self, maximized):
        if hasattr(self, "maximize_button"):
            self.maximize_button.setSvgIcon("restore" if maximized else "maximize", 16)

    def set_gained_total(self, value):
        try:
            amount = max(0, int(value or 0))
        except (TypeError, ValueError):
            amount = 0
        self.points.setText(translate_text("+{points} очков").format(points=f"{amount:,}".replace(",", " ")))

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.drag_offset = event.globalPosition().toPoint() - self.window().frameGeometry().topLeft()
            event.accept()

    def mouseMoveEvent(self, event):
        if self.drag_offset is not None and event.buttons() & Qt.MouseButton.LeftButton:
            self.window().move(event.globalPosition().toPoint() - self.drag_offset)
            event.accept()

    def mouseReleaseEvent(self, event):
        self.drag_offset = None

    def mouseDoubleClickEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.maximizeRequested.emit()


class SwitchCheckBox(QCheckBox):
    def __init__(self, text="", parent=None):
        self._i18n_source_text = str(text or "")
        super().__init__(translate_text(self._i18n_source_text), parent)
        self.clicked.connect(lambda checked=False: _play_ui_sound("toggle_on" if checked else "toggle_off"))
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setMinimumHeight(28)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

    def setText(self, value):
        self._i18n_source_text = str(value or "")
        super().setText(translate_text(self._i18n_source_text))

    def sizeHint(self):
        return QSize(self.fontMetrics().horizontalAdvance(self.text()) + 54, 30)

    def hitButton(self, position):
        return self.rect().contains(position)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        if not self.isEnabled():
            painter.setOpacity(0.42)
        text_rect = self.rect().adjusted(0, 0, -48, 0)
        painter.setPen(QColor("#D9D5E5"))
        painter.drawText(text_rect, int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter), self.text())
        track = QRect(self.width() - 40, (self.height() - 18) // 2, 38, 18)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor("#8048E6") if self.isChecked() else QColor("#30303D"))
        painter.drawRoundedRect(track, 9, 9)
        knob_x = track.right() - 14 if self.isChecked() else track.left() + 3
        painter.setBrush(QColor("#FFFFFF"))
        painter.drawEllipse(QRect(knob_x, track.top() + 3, 12, 12))
        painter.end()



class ChannelCard(QFrame):
    selected = Signal(str)

    def __init__(self, login, profile, balance, currency, slot, temporary, image_cache, remove_callback, edit_callback, move_callback, actions_enabled=True, parent=None, loading=False, queued=False, watch_state="", watch_detail=""):
        super().__init__(parent)
        self.login = str(login or "").strip().lower()
        profile = profile if isinstance(profile, dict) else {}
        self.is_kick = self.login.startswith("kick:")
        login = self.login.split(":", 1)[1] if self.is_kick else self.login
        is_live = bool(profile.get("is_live"))
        currency = currency if isinstance(currency, dict) else {}
        self.image_cache = image_cache
        self.setObjectName("channelCard")
        self.setProperty("loading", bool(loading))
        self.setProperty("loadingPulse", False)
        self.setProperty("watchState", str(watch_state or "idle"))
        self.loading_timer = None
        self.setMinimumWidth(190)
        self.setMinimumHeight(185)
        self.setFixedHeight(220 if is_live else 200)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setMouseTracking(True)

        root = QVBoxLayout(self)
        root.setContentsMargins(10, 9, 10, 10)
        root.setSpacing(5)

        top = QHBoxLayout()
        top.setContentsMargins(0, 0, 0, 0)
        top.setSpacing(4)
        live_text = translate_text("• НЕ ПОДКЛЮЧЁН") if self.is_kick and profile.get("auth_required") else translate_text("• ОШИБКА API") if self.is_kick and profile.get("error") else translate_text("• В ЭФИРЕ" if is_live else "• ОФЛАЙН")
        live = QLabel(live_text)
        live.setObjectName("liveBadge" if is_live else "offlineBadge")
        if self.is_kick and profile.get("auth_required"):
            live.setToolTip(translate_text("Подключи аккаунт Kick в настройках, чтобы проверять эфиры."))
        elif self.is_kick and profile.get("error"):
            live.setToolTip(str(profile.get("error")))
        live.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        live.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        self.live_badge = live
        top.addWidget(live, 0, Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        watch_state = str(watch_state or "").lower()
        activity_badge = None
        if watch_state in ("watching", "accepted", "error"):
            activity_text = {
                "watching": "СМОТРИМ",
                "accepted": "МИНУТА OK",
                "error": "ПРОБЛЕМА",
            }[watch_state]
            activity_badge = QLabel(activity_text)
            activity_badge.setObjectName({
                "watching": "channelWatchingBadge",
                "accepted": "channelAcceptedBadge",
                "error": "channelErrorBadge",
            }[watch_state])
            activity_badge.setToolTip(str(watch_detail or {
                "watching": "Канал назначен в активный слот просмотра.",
                "accepted": "Twitch принял событие просмотра.",
                "error": "Последняя проверка просмотра завершилась ошибкой.",
            }[watch_state]))
            activity_badge.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        if self.is_kick:
            platform_badge = QLabel("KICK")
            platform_badge.setObjectName("purpleBadge")
            top.addWidget(platform_badge, 0, Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        queue_badge = None
        if not loading and not slot and queued:
            queue_badge = QLabel("В очереди")
            queue_badge.setObjectName("channelQueueBadge")
            queue_badge.setToolTip("Канал в эфире и ожидает свободного слота просмотра.")
            queue_badge.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
            top.addWidget(queue_badge, 0, Qt.AlignmentFlag.AlignVCenter)
        top.addStretch(1)

        self.actions_panel = QFrame(self)
        self.actions_panel.setObjectName("channelActions")
        self.actions_panel.setFixedSize(90, 22)
        action_layout = QHBoxLayout(self.actions_panel)
        action_layout.setContentsMargins(0, 0, 0, 0)
        action_layout.setSpacing(2)

        open_button = QPushButton()
        open_button.setObjectName("cardAction")
        open_button.setSvgIcon("external", 13)
        open_button.setFixedSize(21, 21)
        open_button.setToolTip("Открыть на Kick" if self.is_kick else "Открыть на Twitch")
        open_url = "https://kick.com/" + login if self.is_kick else "https://www.twitch.tv/" + login
        open_button.clicked.connect(lambda checked=False, value=open_url: QDesktopServices.openUrl(QUrl(value)))
        action_layout.addWidget(open_button)

        move = QPushButton()
        move.setObjectName("cardAction")
        move.setSvgIcon("swap", 13)
        move.setFixedSize(21, 21)
        move.setEnabled(True)
        move.setToolTip("Переместить: выбери вторую карточку")
        move.clicked.connect(lambda checked=False, value=self.login: move_callback(value))
        action_layout.addWidget(move)

        edit = QPushButton()
        edit.setObjectName("cardAction")
        edit.setSvgIcon("settings", 13)
        edit.setFixedSize(21, 21)
        edit.setEnabled(True)
        edit.setToolTip("Редактировать канал")
        edit.clicked.connect(lambda checked=False, value=self.login: edit_callback(value))
        action_layout.addWidget(edit)

        remove = QPushButton()
        remove.setObjectName("cardAction")
        remove.setSvgIcon("trash", 13, danger=True)
        remove.setFixedSize(21, 21)
        remove.setEnabled(True)
        remove.setToolTip("Удалить канал")
        remove.clicked.connect(lambda checked=False, value=self.login: remove_callback(value))
        action_layout.addWidget(remove)

        self.actions_opacity = QGraphicsOpacityEffect(self.actions_panel)
        self.actions_opacity.setOpacity(0.0)
        self.actions_panel.setGraphicsEffect(self.actions_opacity)
        self.actions_panel.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        if loading:
            activity_badge = QLabel("Загрузка...")
            activity_badge.setObjectName("channelLoadingBadge")
            activity_badge.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
            top.addWidget(activity_badge, 0, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            self.actions_panel.hide()
        else:
            self.actions_panel.show()
            top.addWidget(self.actions_panel, 0, Qt.AlignmentFlag.AlignRight)
        root.addLayout(top)

        badges = QHBoxLayout()
        badges.setContentsMargins(0, 0, 0, 0)
        badges.setSpacing(4)
        if slot:
            slot_badge = QLabel("СЛОТ " + str(slot) + " · СМОТРИМ")
            slot_badge.setObjectName("channelSlotBadge")
            slot_badge.setToolTip("Активный слот просмотра: " + str(slot))
            badges.addWidget(slot_badge)
        if temporary:
            temporary_badge = QLabel("DROPS")
            temporary_badge.setObjectName("temporaryBadge")
            badges.addWidget(temporary_badge)
        if activity_badge is not None:
            badges.addWidget(activity_badge)
        badges.addStretch(1)
        if slot or temporary or activity_badge is not None:
            root.addLayout(badges)

        avatar_row = QHBoxLayout()
        avatar_row.addStretch(1)
        self.avatar = QLabel()
        self.avatar.setObjectName("channelAvatar")
        self.avatar.setFixedSize(64, 64)
        self.avatar.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.avatar.setText(str(profile.get("display_name") or login or "T")[:1].upper())
        avatar_row.addWidget(self.avatar)
        avatar_row.addStretch(1)
        root.addLayout(avatar_row)

        self.name = QLabel(str(profile.get("display_name") or login or "Канал"))
        self.name.setObjectName("channelName")
        self.name.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.name.setWordWrap(False)
        root.addWidget(self.name)

        self.login_label = QLabel("@" + login)
        self.login_label.setObjectName("channelLogin")
        self.login_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        root.addWidget(self.login_label)

        balance_row = QHBoxLayout()
        balance_row.setContentsMargins(0, 0, 0, 0)
        balance_row.setSpacing(4)
        balance_row.addStretch(1)
        self.currency_icon = QLabel()
        self.currency_icon.setFixedSize(18, 18)
        self.currency_icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.currency_icon.setObjectName("channelCurrencyIcon")
        self.currency_icon.setPixmap(_svg_icon_pixmap("coin", "#D8C7F6", 14, self.devicePixelRatioF()))
        balance_row.addWidget(self.currency_icon)
        points = QLabel(f"{_ui_int(balance):,}".replace(",", " "))
        points.setObjectName("channelBalance")
        self.points_label = points
        balance_row.addWidget(points)
        currency_name = QLabel(str(currency.get("name") or "Channel Points"))
        currency_name.setObjectName("channelCurrencyName")
        currency_name.setMaximumWidth(66)
        currency_name.setMinimumWidth(0)
        currency_name.setWordWrap(False)
        self.currency_name_label = currency_name
        balance_row.addWidget(currency_name)
        self._currency_icon_url = str(currency.get("icon_url") or "")
        balance_row.addStretch(1)
        root.addLayout(balance_row)

        if is_live:
            viewers = int(profile.get("viewer_count") or 0)
            game_name = str(profile.get("game_name") or profile.get("category_name") or "").strip()
            viewers_text = f"{viewers:,}".replace(",", " ") + " зрителей"
            if game_name:
                viewers_text = game_name[:42] + " · " + viewers_text
            self.viewers = QLabel(viewers_text)
            self.viewers.setObjectName("channelViewers")
            self.viewers.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self.viewers.setToolTip(str(profile.get("stream_title") or game_name))
            root.addWidget(self.viewers)
        else:
            self.viewers = None
        root.addStretch(1)

        self.actions_opacity_animation = QPropertyAnimation(self.actions_opacity, b"opacity", self)
        self.actions_opacity_animation.setDuration(140)
        self.actions_opacity_animation.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.actions_opacity_animation.finished.connect(self._finish_actions_animation)
        if loading:
            self.loading_timer = QTimer(self)
            self.loading_timer.setInterval(520)
            self.loading_timer.timeout.connect(self._pulse_loading_border)
            self.loading_timer.start()

        if image_cache:
            image_cache.request(self.avatar, profile.get("avatar_url", ""), True)
            if not self.is_kick:
                image_cache.request(self.currency_icon, currency.get("icon_url", ""), False)

    def set_balance(self, balance, currency=None):
        value = f"{_ui_int(balance):,}".replace(",", " ")
        if self.points_label.text() != value:
            self.points_label.setText(value)
        currency = currency if isinstance(currency, dict) else {}
        name = str(currency.get("name") or "Channel Points")
        if self.currency_name_label.text() != name:
            self.currency_name_label.setText(name)
        icon_url = str(currency.get("icon_url") or "")
        if not self.is_kick and icon_url != self._currency_icon_url:
            self._currency_icon_url = icon_url
            self.currency_icon.setPixmap(_svg_icon_pixmap("coin", "#D8C7F6", 14, self.devicePixelRatioF()))
            if self.image_cache and icon_url.startswith("https://"):
                self.image_cache.request(self.currency_icon, icon_url, False)

    def _pulse_loading_border(self):
        if not self.property("loading"):
            if self.loading_timer is not None:
                self.loading_timer.stop()
            return
        self.setProperty("loadingPulse", not bool(self.property("loadingPulse")))
        self.style().unpolish(self)
        self.style().polish(self)
        self.update()

    def _animate_actions(self, visible):
        self.actions_opacity_animation.stop()
        self.actions_panel.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, not visible)
        self.actions_opacity_animation.setStartValue(self.actions_opacity.opacity())
        self.actions_opacity_animation.setEndValue(1.0 if visible else 0.0)
        self.actions_opacity_animation.start()

    def _finish_actions_animation(self):
        if self.actions_opacity.opacity() <= 0.01 and not self.underMouse():
            self.actions_panel.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)

    def _hide_actions_if_outside(self):
        if not self.rect().contains(self.mapFromGlobal(QCursor.pos())):
            self._animate_actions(False)

    def enterEvent(self, event):
        self._animate_actions(True)
        super().enterEvent(event)

    def leaveEvent(self, event):
        QTimer.singleShot(40, self._hide_actions_if_outside)
        super().leaveEvent(event)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.selected.emit(self.login)
        super().mousePressEvent(event)




class ActiveSlotCard(QFrame):
    def __init__(self, slot_number, login, profile, balance, image_cache, watching=False, parent=None, temporary=False, currency_name=""):
        super().__init__(parent)
        profile = profile if isinstance(profile, dict) else {}
        self.setObjectName("activeSlotCard")
        self.setMinimumHeight(62)
        row = QHBoxLayout(self)
        row.setContentsMargins(12, 8, 12, 8)
        row.setSpacing(9)
        self.avatar = QLabel()
        self.avatar.setFixedSize(42, 42)
        self.avatar.setObjectName("slotAvatar")
        self.avatar.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.avatar.setText(str(login or "—")[:1].upper())
        row.addWidget(self.avatar)
        texts = QVBoxLayout()
        texts.setContentsMargins(0, 0, 0, 0)
        texts.setSpacing(3)
        caption_row = QHBoxLayout()
        caption_row.setContentsMargins(0, 0, 0, 0)
        caption_row.setSpacing(6)
        title = QLabel("СЛОТ " + str(slot_number))
        title.setObjectName("slotCaption")
        caption_row.addWidget(title, 0, Qt.AlignmentFlag.AlignVCenter)
        if temporary:
            drops_badge = QLabel("DROPS")
            drops_badge.setObjectName("temporaryBadge")
            drops_badge.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
            caption_row.addWidget(drops_badge, 0, Qt.AlignmentFlag.AlignVCenter)
        caption_row.addStretch(1)
        texts.addLayout(caption_row)
        name = QLabel(str(profile.get("display_name") or ("@" + login if login else "Ожидание канала")))
        name.setObjectName("slotName")
        texts.addWidget(name)
        status = QLabel("● СЕЙЧАС СМОТРИТ" if watching else ("● ПРИОРИТЕТ ФАРМА" if login else "● СЛОТ СВОБОДЕН"))
        status.setObjectName("slotCurrentBadge" if watching else ("slotReadyBadge" if login else "slotEmptyBadge"))
        texts.addWidget(status)
        row.addLayout(texts, 1)
        amount_text = f"{_ui_int(balance):,}".replace(",", " ")
        amount_text += " " + str(currency_name).strip() if str(currency_name or "").strip() else " баллов"
        amount = QLabel(amount_text)
        amount.setObjectName("slotBalance")
        amount.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        row.addWidget(amount)
        if image_cache:
            image_cache.request(self.avatar, profile.get("avatar_url", ""), True)


def _log_ui_exception(context, error):
    try:
        logging.getLogger("twitch_farming.ui").error(
            "Ошибка интерфейса (%s): %s",
            str(context),
            str(error),
            exc_info=(type(error), error, error.__traceback__)
        )
    except Exception:
        pass


def _ui_int(value, default=0):
    try:
        return int(str(value if value is not None else default).replace(" ", "").replace(",", "").strip())
    except (TypeError, ValueError):
        return default


def _flag_enabled(value):
    if isinstance(value, str):
        return value.strip().lower() in ("1", "true", "yes", "on", "paid", "subscription")
    return bool(value)


def _drop_is_claimed(drop):
    if not isinstance(drop, dict):
        return False
    truthy = ("1", "true", "yes", "on", "claimed", "received", "reward_received", "redeemed", "success", "completed", "already_claimed", "drop_instance_already_claimed")
    falsey = ("", "0", "false", "no", "off", "none", "null")
    sources = (
        drop,
        drop.get("self"),
        drop.get("progress"),
        drop.get("drop"),
    )
    for source in sources:
        if not isinstance(source, dict):
            continue
        for key in ("claimed", "isClaimed", "is_claimed", "isRewardClaimed", "rewardClaimed"):
            value = source.get(key)
            if isinstance(value, str):
                if value.strip().lower() in truthy:
                    return True
            elif bool(value):
                return True
        for key in ("claimedAt", "claimed_at", "claimedDate", "claimed_date", "claimDate", "claim_date"):
            value = str(source.get(key) or "").strip().lower()
            if value not in falsey:
                return True
        for key in ("claimStatus", "claim_status", "dropStatus", "drop_status", "rewardStatus", "reward_status", "status"):
            value = str(source.get(key) or "").strip().lower()
            if value in truthy:
                return True
        for key in ("percentage", "watch_percentage", "watchPercentage", "progress_percentage", "progressPercentage", "percentage_complete", "percentageComplete"):
            try:
                if source.get(key) is not None and float(source.get(key)) >= 100:
                    return True
            except (TypeError, ValueError):
                pass
        watched = next((source.get(key) for key in ("watched_minutes", "watchedMinutes", "current_minutes", "currentMinutes", "currentMinutesWatched", "current_minutes_watched", "minutesWatched") if source.get(key) is not None), 0)
        required = next((source.get(key) for key in ("required_minutes", "requiredMinutes", "requiredMinutesWatched", "required_minutes_watched", "duration_minutes", "minutesRequired") if source.get(key) is not None), 0)
        try:
            if float(required or 0) > 0 and float(watched or 0) >= float(required or 0):
                return True
        except (TypeError, ValueError):
            pass
    return False




def _campaign_available(campaign):
    status = str(campaign.get("status") or "").strip().upper()
    if status in ("EXPIRED", "ENDED", "COMPLETED", "CANCELLED", "CANCELED", "INACTIVE", "SCHEDULED"):
        return False
    game = campaign.get("game")
    if isinstance(game, dict):
        game = game.get("displayName") or game.get("name")
    return bool(str(game or "").strip())


def _eligible_free_drops(campaign):
    raw_drops = campaign.get("drops", [])
    if isinstance(raw_drops, dict):
        raw_drops = raw_drops.get("nodes") or raw_drops.get("edges") or []
        raw_drops = [item.get("node", item) if isinstance(item, dict) else item for item in raw_drops]
    result = []
    paid_types = ("SUBSCRIPTION", "SUB", "SUBSGOAL", "SUBS_GOAL", "SUBSCRIPTION_GOAL")
    image_keys = ("image_url", "imageURL", "imageUrl", "imageAssetURL", "boxArtURL", "boxArtUrl", "url")
    for item in raw_drops if isinstance(raw_drops, list) else []:
        if not isinstance(item, dict):
            continue
        if _drop_is_claimed(item):
            continue
        drop_type = str(item.get("source_type") or item.get("drop_type") or item.get("dropType") or item.get("type") or "watch").strip().upper()
        category = str(item.get("category") or "").strip().upper()
        benefit_types = item.get("benefit_types") or [item.get("benefit_type") or ""]
        if not isinstance(benefit_types, (list, tuple, set)):
            benefit_types = [benefit_types]
        if drop_type in paid_types or any(str(value or "").strip().upper() in paid_types for value in benefit_types):
            continue
        if category in ("SUBSCRIPTION", "PAID", "SUBSCRIBER"):
            continue
        if any(_flag_enabled(item.get(key)) for key in ("is_subscription", "paid", "subsGoal", "subs_goal", "subscriptionGoal", "subscription_goal")):
            continue
        normalized = dict(item)
        image_url = ""
        for key in image_keys:
            candidate = str(item.get(key) or "").strip()
            if candidate.startswith("https://"):
                image_url = candidate
                break
        normalized["image_url"] = image_url
        result.append(normalized)
    return result


def _campaign_card(campaign, drops):
    campaign_copy = dict(campaign)
    campaign_copy["visible_drops"] = drops
    campaign_copy["streamers"] = sorted(
        [dict(item) for item in campaign.get("streamers", []) if isinstance(item, dict)],
        key=lambda item: (
            max(0, int(item.get("uptime_seconds") or 0)),
            max(0, int(item.get("viewer_count") or 0))
        ),
        reverse=True
    )[:3]
    return campaign_copy


def eligible_watch_campaigns(campaigns):
    result = []
    for campaign in campaigns if isinstance(campaigns, list) else []:
        if not isinstance(campaign, dict) or not _campaign_available(campaign):
            continue
        drops = _eligible_free_drops(campaign)
        if not drops:
            continue
        result.append(_campaign_card(campaign, drops))
    result.sort(key=lambda item: max([int(drop.get("remaining_minutes") or 0) for drop in item["visible_drops"]] or [0]))
    return result


def started_watch_campaigns(campaigns):
    return [
        campaign
        for campaign in (campaigns if isinstance(campaigns, list) else [])
        if isinstance(campaign, dict)
        and (
            _flag_enabled(campaign.get("started"))
            or _flag_enabled(campaign.get("in_inventory"))
            or _flag_enabled(campaign.get("is_reward_campaign"))
        )
    ]


def eligible_twitch_campaigns(campaigns):
    result = []
    for campaign in campaigns if isinstance(campaigns, list) else []:
        if not isinstance(campaign, dict) or not _campaign_available(campaign):
            continue
        drops = []
        for drop in _eligible_free_drops(campaign):
            category = str(drop.get("category") or "").strip().lower()
            benefit_type = str(drop.get("benefit_type") or drop.get("benefitType") or "").strip().upper()
            if category in ("twitch", "profile") or benefit_type in ("BADGE", "EMOTE") or _flag_enabled(drop.get("is_twitch_view")):
                drops.append(drop)
        if not drops:
            continue
        result.append(_campaign_card(campaign, drops))
    result.sort(key=lambda item: max([int(drop.get("remaining_minutes") or 0) for drop in item["visible_drops"]] or [0]))
    return result


def format_duration(seconds):
    try:
        seconds = max(0, int(seconds))
    except (TypeError, ValueError):
        seconds = 0
    hours, remainder = divmod(seconds, 3600)
    minutes = remainder // 60
    if hours:
        return translate_text("{hours} ч {minutes} мин").format(hours=hours, minutes=minutes)
    return translate_text("{minutes} мин").format(minutes=minutes)


def _log_entry_severity(line, fallback="INFO"):
    match = re.search(r"\[(DEBUG|INFO|WARNING|ERROR|CRITICAL|FATAL)\]", str(line or ""), re.IGNORECASE)
    return match.group(1).upper() if match else str(fallback or "INFO").upper()


def log_entry_matches_level(line, level, fallback="INFO"):
    severity = _log_entry_severity(line, fallback)
    selected = str(level or "INFO / Важные")
    if selected in ("INFO / Важные", "Основные"):
        return severity != "DEBUG"
    if selected == "Все уровни":
        return True
    return severity == selected.upper()


def _format_campaign_date(campaign):
    value = ""
    if isinstance(campaign, dict):
        for key in ("end_at", "endAt", "end_date", "endDate", "ends_at", "endsAt"):
            if campaign.get(key):
                value = campaign.get(key)
                break
    if isinstance(value, (int, float)):
        try:
            date_value = datetime.fromtimestamp(float(value))
        except (OverflowError, OSError, ValueError):
            date_value = None
    else:
        raw = str(value or "").strip()
        date_value = None
        if raw:
            try:
                date_value = datetime.fromisoformat(raw.replace("Z", "+00:00"))
            except (TypeError, ValueError):
                try:
                    date_value = datetime.strptime(raw[:10], "%Y-%m-%d")
                except (TypeError, ValueError):
                    date_value = None
    if date_value is None:
        return "Дата окончания не указана"
    months = ("янв.", "фев.", "мар.", "апр.", "мая", "июн.", "июл.", "авг.", "сен.", "окт.", "ноя.", "дек.")
    date_text = f"{date_value.day} {translate_text(months[date_value.month - 1])} {date_value.year}"
    return translate_text("Кампания до {date}").format(date=date_text)


def _campaign_game_art_url(campaign):
    if not isinstance(campaign, dict):
        return ""
    game_value = campaign.get("game")
    game_data = game_value if isinstance(game_value, dict) else {}
    candidates = (
        campaign.get("box_art_url"),
        campaign.get("boxArtURL"),
        campaign.get("boxArtUrl"),
        campaign.get("game_box_art_url"),
        campaign.get("gameBoxArtURL"),
        campaign.get("game_image_url"),
        campaign.get("gameImageURL"),
        campaign.get("gameImageUrl"),
        campaign.get("image_url"),
        campaign.get("imageURL"),
        campaign.get("game.boxArtURL"),
        game_data.get("box_art_url"),
        game_data.get("boxArtURL"),
        game_data.get("boxArtUrl"),
        game_data.get("box_art"),
        game_data.get("game_box_art_url"),
        game_data.get("image_url"),
        game_data.get("imageURL"),
    )
    for candidate in candidates:
        if isinstance(candidate, dict):
            candidate = candidate.get("url") or candidate.get("url2x") or candidate.get("src") or candidate.get("boxArtURL") or candidate.get("box_art_url") or ""
        candidate = html.unescape(str(candidate or "").strip())
        candidate = candidate.replace("{width}x{height}", "144x192")
        candidate = candidate.replace("{width}", "144").replace("{height}", "192")
        candidate = candidate.replace("%7Bwidth%7D", "144").replace("%7Bheight%7D", "192")
        candidate = candidate.replace("%7bwidth%7d", "144").replace("%7bheight%7d", "192")
        if candidate.startswith("//"):
            candidate = "https:" + candidate
        elif candidate.startswith("http://"):
            candidate = "https://" + candidate[7:]
        if candidate.startswith("https://"):
            return candidate
    game_id = str(
        campaign.get("game_id")
        or campaign.get("gameId")
        or campaign.get("gameID")
        or campaign.get("game.id")
        or game_data.get("id")
        or game_data.get("game_id")
        or ""
    ).strip()
    if re.fullmatch(r"\d+", game_id):
        return "https://static-cdn.jtvnw.net/ttv-boxart/" + game_id + "-144x192.jpg"
    return ""


class ElidedLabel(QLabel):
    def __init__(self, text="", parent=None):
        super().__init__(parent)
        self.full_text = str(text or "")
        self.setMinimumWidth(0)
        self.setWordWrap(False)
        self.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
        self._update_elided_text()

    def _update_elided_text(self):
        width = max(0, self.contentsRect().width())
        self.setText(self.fontMetrics().elidedText(
            self.full_text,
            Qt.TextElideMode.ElideRight,
            width
        ))

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._update_elided_text()


class CampaignCard(QFrame):
    resized = Signal()

    def __init__(self, campaign, image_cache, add_callback, parent=None, add_enabled=True, focus_callback=None, focused_campaign_id=""):
        super().__init__(parent)
        self.setObjectName("campaignCard")
        self.setProperty("platform", str(campaign.get("platform") or "twitch").strip().lower())
        self.setMinimumWidth(220)
        self.setMaximumWidth(440)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Maximum)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(10)

        platform = str(campaign.get("platform") or "twitch").strip().lower()
        is_kick_campaign = platform == "kick"
        game_value = campaign.get("game") or campaign.get("game_name") or ("KICK" if is_kick_campaign else "TWITCH")
        game_data = game_value if isinstance(game_value, dict) else {}
        game_text = str(
            campaign.get("game_name")
            or game_data.get("displayName")
            or game_data.get("name")
            or game_data.get("display_name")
            or (game_value if not isinstance(game_value, dict) else "TWITCH")
        ).upper()
        if is_kick_campaign:
            game_text = "KICK · " + game_text
        game_image_url = _campaign_game_art_url(campaign)

        header = QHBoxLayout()
        header.setSpacing(9)
        game_image = QLabel()
        game_image.setFixedSize(44, 58)
        game_image.setObjectName("campaignImage")
        game_image.setAlignment(Qt.AlignmentFlag.AlignCenter)
        game_image.setText("GAME" if not game_image_url else "")
        header.addWidget(game_image, 0, Qt.AlignmentFlag.AlignTop)

        title_box = QVBoxLayout()
        title_box.setSpacing(3)
        game = QLabel(game_text)
        game.setObjectName("campaignGame")
        game.setWordWrap(False)
        title_box.addWidget(game)

        name = QLabel(str(campaign.get("name") or ("Кампания Kick" if is_kick_campaign else "Кампания Twitch")))
        name.setObjectName("cardTitle")
        name.setWordWrap(True)
        title_box.addWidget(name)

        date = QLabel(_format_campaign_date(campaign))
        date.setObjectName("smallMuted")
        date.setWordWrap(True)
        title_box.addWidget(date)
        header.addLayout(title_box, 1)

        watch_badge = QLabel("WATCH DROP")
        watch_badge.setObjectName("watchDropBadge")
        header.addWidget(watch_badge, 0, Qt.AlignmentFlag.AlignTop)
        layout.addLayout(header)

        campaign_id = str(campaign.get("id") or "")
        focused = bool(campaign_id and campaign_id == str(focused_campaign_id or ""))
        focus_button = QPushButton("Фармится · Снять фокус" if focused else "Фармить кампанию")
        focus_button.setObjectName("dropsFocusActiveButton" if focused else "dropsFocusButton")
        focus_button.setFixedHeight(25)
        focus_button.setMinimumWidth(0)
        focus_button.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        focus_button.setEnabled(callable(focus_callback))
        focus_button.clicked.connect(lambda checked=False, value=campaign_id: focus_callback(value) if callable(focus_callback) else None)
        if not is_kick_campaign:
            focus_row = QHBoxLayout()
            focus_row.setContentsMargins(0, -4, 0, 0)
            focus_row.addStretch()
            focus_row.addWidget(focus_button)
            layout.addLayout(focus_row)

        if image_cache and game_image_url:
            image_cache.request(game_image, game_image_url, False, "game_art")

        separator = QFrame()
        separator.setFrameShape(QFrame.Shape.HLine)
        separator.setObjectName("separator")
        layout.addWidget(separator)

        for drop in campaign.get("visible_drops", []):
            reward_row = QFrame()
            reward_row.setObjectName("dropRewardRow")
            reward_row.setMinimumHeight(96)
            reward_row.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)
            reward_layout = QVBoxLayout(reward_row)
            reward_layout.setContentsMargins(10, 10, 10, 10)
            reward_layout.setSpacing(6)

            reward_header = QHBoxLayout()
            reward_header.setSpacing(8)
            reward_image = QLabel()
            reward_image.setFixedSize(40, 40)
            reward_image.setObjectName("rewardIcon")
            reward_image.setAlignment(Qt.AlignmentFlag.AlignCenter)
            reward_image.setText("DROP")
            reward_header.addWidget(reward_image)

            reward_name_value = drop.get("name") or drop.get("benefit") or ("Награда Kick" if is_kick_campaign else "Награда Twitch")
            if isinstance(reward_name_value, dict):
                reward_name_value = reward_name_value.get("name") or reward_name_value.get("displayName") or "Награда Twitch"
            reward_name = QLabel(str(reward_name_value))
            reward_name.setObjectName("rewardTitle")
            reward_name.setWordWrap(True)
            reward_name.setMinimumHeight(42)
            reward_name.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)
            reward_header.setAlignment(Qt.AlignmentFlag.AlignTop)
            reward_header.addWidget(reward_name, 1)

            watched = _ui_int(drop.get("watched_minutes", drop.get("current_minutes", drop.get("currentMinutes", 0))))
            required = _ui_int(drop.get("required_minutes", drop.get("requiredMinutes", drop.get("duration_minutes", 0))))
            percentage_value = drop.get("percentage")
            if percentage_value is None:
                percentage_value = (watched * 100.0 / required) if required > 0 else 0
            percentage = max(0, min(100, int(float(percentage_value or 0))))
            claimed = _flag_enabled(drop.get("claimed")) or _flag_enabled(drop.get("is_claimed"))
            received = claimed or percentage >= 100
            status = QLabel("Получено" if received else "В прогрессе")
            status.setObjectName("dropReceivedBadge" if received else "dropProgressBadge")
            status.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
            status.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignTop)
            reward_header.addWidget(status, 0, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignTop)
            reward_layout.addLayout(reward_header)

            bar = QProgressBar()
            bar.setObjectName("dropProgressBar")
            bar.setRange(0, 100)
            bar.setValue(percentage)
            bar.setTextVisible(False)
            bar.setFixedHeight(6)
            reward_layout.addWidget(bar)

            remaining_value = drop.get("remaining_minutes")
            remaining = max(0, _ui_int(remaining_value, max(0, required - watched)))
            footer = QHBoxLayout()
            footer.setContentsMargins(0, 6, 0, 0)
            footer.setSpacing(4)
            time_label = QLabel(f"{watched} / {required} мин · осталось {remaining} мин")
            time_label.setObjectName("smallMuted")
            footer.addWidget(time_label, 1)
            percent_label = QLabel(str(percentage) + "%")
            percent_label.setObjectName("dropPercent")
            footer.addWidget(percent_label, 0, Qt.AlignmentFlag.AlignRight)
            reward_layout.addLayout(footer)
            layout.addWidget(reward_row)
            if image_cache:
                image_cache.request(reward_image, drop.get("image_url", ""), False)

        separator = QFrame()
        separator.setFrameShape(QFrame.Shape.HLine)
        separator.setObjectName("separator")
        layout.addWidget(separator)

        streamers = [item for item in campaign.get("streamers", []) if isinstance(item, dict) and item.get("login")]
        toggle_row = QHBoxLayout()
        toggle_row.setContentsMargins(0, 0, 0, 0)
        toggle = QPushButton("Подходящие стримеры")
        toggle.setObjectName("campaignStreamerToggle")
        toggle.setCheckable(True)
        toggle.setChecked(False)
        toggle_row.addWidget(toggle, 1)
        count = QLabel(str(len(streamers)))
        count.setObjectName("dropStreamerCount")
        count.setAlignment(Qt.AlignmentFlag.AlignCenter)
        count.setFixedSize(22, 20)
        toggle_row.addWidget(count, 0, Qt.AlignmentFlag.AlignVCenter)
        layout.addLayout(toggle_row)

        category_slug = str(campaign.get("game_slug") or "").strip().lower()
        if not category_slug:
            category_slug = re.sub(r"[^a-z0-9]+", "-", game_text.casefold()).strip("-")
        category_button = QPushButton("Открыть кампании Kick" if is_kick_campaign else "Открыть на Twitch")
        category_button.setObjectName("softButton")
        category_button.setFixedHeight(27)
        category_url = (
            str(campaign.get("campaign_url") or "https://kick.com/drops/campaigns")
            if is_kick_campaign else
            "https://www.twitch.tv/directory/category/" + category_slug + "?filter=drops"
        )
        category_button.setEnabled(bool(category_url))
        category_button.clicked.connect(
            lambda checked=False, url=category_url: QDesktopServices.openUrl(QUrl(url))
        )
        layout.addWidget(category_button)

        streamers_panel = QFrame()
        streamers_panel.setObjectName("campaignStreamers")
        streamers_layout = QVBoxLayout(streamers_panel)
        streamers_layout.setContentsMargins(0, 2, 0, 0)
        streamers_layout.setSpacing(6)
        streamers_panel.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Maximum)
        if streamers:
            for streamer in streamers:
                row = QHBoxLayout()
                row.setSpacing(6)
                avatar = QLabel()
                avatar.setFixedSize(30, 30)
                avatar.setObjectName("miniAvatar")
                avatar.setAlignment(Qt.AlignmentFlag.AlignCenter)
                avatar.setText(str(streamer.get("display_name") or streamer.get("login") or "?")[:1].upper())
                row.addWidget(avatar)

                info = QVBoxLayout()
                info.setSpacing(1)
                title_row = QHBoxLayout()
                title_row.setSpacing(5)
                title = ElidedLabel(str(streamer.get("display_name") or streamer.get("login") or "Стример"))
                title.setObjectName("streamerName")
                title_row.addWidget(title, 1)
                if bool(streamer.get("is_live")):
                    live_badge = QLabel("LIVE")
                    live_badge.setObjectName("liveBadge")
                    live_badge.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
                    title_row.addWidget(live_badge, 0, Qt.AlignmentFlag.AlignRight)
                info.addLayout(title_row)
                description = QLabel(
                    f"{max(0, int(streamer.get('viewer_count') or 0)):,}".replace(",", " ")
                    + " зрителей"
                )
                description.setObjectName("smallMuted")
                info.addWidget(description)
                row.addLayout(info, 1)

                login = str(streamer.get("login") or "")
                open_button = QPushButton()
                open_button.setObjectName("cardAction")
                open_button.setSvgIcon("external", 13)
                open_button.setFixedSize(22, 22)
                channel_slug = str(login).split(":", 1)[-1] if is_kick_campaign else str(login)
                open_button.setToolTip("Открыть канал на Kick" if is_kick_campaign else "Открыть канал на Twitch")
                open_url = "https://kick.com/" + channel_slug if is_kick_campaign else "https://www.twitch.tv/" + channel_slug
                open_button.clicked.connect(lambda checked=False, value=open_url: QDesktopServices.openUrl(QUrl(value)))
                row.addWidget(open_button)

                add_button = QPushButton("+ В фарм")
                add_button.setObjectName("dropAddButton")
                add_button.setFixedHeight(24)
                add_button.setMinimumWidth(0)
                add_button.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
                add_button.setEnabled(bool(add_enabled))
                add_button.setToolTip("Остановите фарм, чтобы добавить канал" if not add_enabled else "Добавить канал в Drops-фарм")
                add_button.clicked.connect(lambda checked=False, value=login, cid=str(campaign.get("id") or ""): add_callback(value, cid))
                row.addWidget(add_button)
                streamers_layout.addLayout(row)
                if image_cache:
                    image_cache.request(avatar, streamer.get("avatar_url", ""), True)
        else:
            empty = QLabel("Подходящих стримеров для этой кампании не найдено.")
            empty.setObjectName("mutedText")
            empty.setWordWrap(True)
            streamers_layout.addWidget(empty)
        streamers_panel.hide()
        toggle.clicked.connect(lambda checked=False, panel=streamers_panel: self._set_streamers_visible(panel, checked))
        layout.addWidget(streamers_panel)



    def _set_streamers_visible(self, panel, visible):
        panel.setVisible(bool(visible))
        self._refresh_content_height()
        QTimer.singleShot(0, self._refresh_content_height)
        QTimer.singleShot(55, self._refresh_content_height)

    def _refresh_content_height(self):
        panel = self.findChild(QFrame, "campaignStreamers")
        if panel is not None and panel.layout() is not None:
            panel.layout().invalidate()
            panel.layout().activate()
        layout = self.layout()
        if layout is not None:
            layout.invalidate()
            layout.activate()
        self.updateGeometry()
        self.resized.emit()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.resized.emit()



class ModalOverlay(QWidget):
    completed = Signal(bool, str)

    def __init__(self, parent, title, message, buttons=None, input_mode="", initial_value="", danger=False, image_pixmap=None):
        super().__init__(parent)
        self.setObjectName("modalOverlay")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setGeometry(parent.rect())
        self.editor = None
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(18, 18, 18, 18)
        outer.addStretch()
        center = QHBoxLayout()
        center.addStretch()
        card = QFrame(self)
        card.setObjectName("modalCard")
        card.setMinimumWidth(380 if input_mode == "multiline" else 340)
        card.setMaximumWidth(560 if input_mode == "multiline" else 500)
        box = QVBoxLayout(card)
        box.setContentsMargins(22, 14, 22, 17)
        box.setSpacing(4 if input_mode == "multiline" else 7)
        heading = QLabel(str(title))
        heading.setObjectName("modalTitle")
        box.addWidget(heading)
        body = QLabel(str(message))
        body.setObjectName("modalMessage")
        body.setWordWrap(True)
        box.addWidget(body)
        if image_pixmap is not None and not image_pixmap.isNull():
            qr_image = QLabel()
            qr_image.setAlignment(Qt.AlignmentFlag.AlignCenter)
            qr_image.setFixedSize(208, 208)
            qr_image.setPixmap(image_pixmap.scaled(
                192,
                192,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            ))
            box.addWidget(qr_image, 0, Qt.AlignmentFlag.AlignHCenter)
        if input_mode == "single":
            self.editor = QLineEdit()
            self.editor.setObjectName("modalInput")
            self.editor.setContextMenuPolicy(Qt.ContextMenuPolicy.NoContextMenu)
            self.editor.setText(str(initial_value or ""))
            self.editor.selectAll()
            box.addWidget(self.editor)
        elif input_mode == "multiline":
            self.editor = QTextEdit()
            self.editor.setObjectName("modalEditor")
            self.editor.setContextMenuPolicy(Qt.ContextMenuPolicy.NoContextMenu)
            self.editor.setPlainText(str(initial_value or ""))
            self.editor.setMinimumHeight(145)
            self.editor.setMaximumHeight(170)
            self.editor.setPlaceholderText("Каждый канал — с новой строки")
            box.addWidget(self.editor)
        row = QHBoxLayout()
        row.setContentsMargins(0, 7 if input_mode == "multiline" else 0, 0, 0)
        row.setSpacing(8)
        row.addStretch()
        for label, accepted in buttons or [("Понятно", True)]:
            button = QPushButton(str(label))
            lower_label = str(label or "").strip().lower()
            if "удал" in lower_label:
                button.setSvgIcon("trash", 14, danger=True)
            elif any(word in lower_label for word in ("закры", "отмена", "нет", "назад")):
                button.setSvgIcon("close", 14)
            elif any(word in lower_label for word in ("понятно", "ок", "да", "сохран")):
                button.setSvgIcon("check" if accepted else "close", 14)
            else:
                button.setSvgIcon("check" if accepted else "close", 14)
            button.setObjectName("dangerButton" if accepted and danger else ("primaryButton" if accepted else "softButton"))
            button.setMinimumWidth(88)
            button.setFixedHeight(35)
            button.clicked.connect(lambda checked=False, value=bool(accepted): self._finish(value))
            row.addWidget(button)
        box.addLayout(row)
        center.addWidget(card)
        center.addStretch()
        outer.addLayout(center)
        outer.addStretch()
        if self.editor is not None:
            self.editor.setFocus()
        else:
            self.setFocus()

    def _finish(self, accepted):
        if self.editor is None:
            value = ""
        elif isinstance(self.editor, QLineEdit):
            value = self.editor.text()
        else:
            value = self.editor.toPlainText()
        self.hide()
        self.completed.emit(bool(accepted), value)
        self.deleteLater()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape:
            self._finish(False)
            event.accept()
            return
        super().keyPressEvent(event)


class TutorialOverlay(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.spotlights = []
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)

    def set_spotlights(self, rects):
        self.spotlights = [QRect(rect) for rect in rects if isinstance(rect, QRect)]
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        path = QPainterPath()
        path.addRect(QRectF(self.rect()))
        for rect in self.spotlights:
            path.addRoundedRect(QRectF(rect), 12, 12)
        path.setFillRule(Qt.FillRule.OddEvenFill)
        painter.fillPath(path, QColor(5, 5, 12, 218))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        for rect in self.spotlights:
            painter.setPen(QPen(QColor("#B77CFF"), 3))
            painter.drawRoundedRect(QRectF(rect), 12, 12)
            inner = QRectF(rect).adjusted(3, 3, -3, -3)
            painter.setPen(QPen(QColor(220, 196, 255, 115), 1))
            painter.drawRoundedRect(inner, 9, 9)
        painter.end()

    def mousePressEvent(self, event):
        event.accept()

    def mouseReleaseEvent(self, event):
        event.accept()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape:
            event.accept()
            return
        super().keyPressEvent(event)


class MainWindow(QMainWindow):
    installRequested = Signal()

    def __init__(self):
        super().__init__()
        set_language(get_language(), persist=False)
        self.setObjectName("mainWindow")
        self.setWindowTitle(APP_TITLE)
        if APP_ICON_FILE.is_file():
            self.setWindowIcon(QIcon(str(APP_ICON_FILE)))
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.Window)
        self.setMinimumSize(980, 660)
        self.resize(1140, 760)
        self._primary_screen_centered = False
        self._initial_show_center_pending = True
        global _UI_SOUND_PLAYER
        self.ui_sounds_enabled = self._load_ui_sound_preference()
        self.ui_sound_volume = self._load_ui_sound_volume()
        _UI_SOUND_PLAYER = UISoundPlayer(self.ui_sounds_enabled, self.ui_sound_volume)
        self.api = TwitchFarmingApi()
        self.pool = QThreadPool(self)
        self.pool.setMaxThreadCount(8)
        self.image_cache = ImageCache(self.pool, self, getattr(self.api, "fetch_kick_image", None))
        self.pending_callbacks = {}
        self.poll_running = False
        self.last_log_id = 0
        self.latest_state = {}
        self.latest_auth_state = {}
        self._startup_snapshot_received = False
        self._channel_columns = 0
        self._channel_card_widgets = {}
        self._channel_card_signatures = {}
        self._channels_empty_widget = None
        self._channel_grid_timer = QTimer(self)
        self._channel_grid_timer.setSingleShot(True)
        self._channel_grid_timer.setInterval(70)
        self._channel_grid_timer.timeout.connect(self._update_channel_grid_columns)
        self._followers_items = []
        self._follower_card_pool = []
        self._followers_data_signature = None
        self._followers_window_signature = None
        self._followers_render_timer = QTimer(self)
        self._followers_render_timer.setSingleShot(True)
        self._followers_render_timer.setInterval(35)
        self._followers_render_timer.timeout.connect(self._render_followers)
        self.drops_state = {}
        self._drops_auto_initial_requested = False
        self.followed_state = {}
        self.update_state = self.api.get_update_state()
        self.selected_channel = ""
        self.channel_search_text = ""
        self.current_page = 0
        self._last_log_html = None
        self._last_channel_signature = None
        self._last_campaign_signature = None
        self._last_slot_signature = None
        self._log_cache = []
        self._last_followed_signature = None
        self._last_log_signature = None
        self._last_events_signature = None
        self._last_reward_signature = None
        self._last_preset_signature = None
        self._active_panel_target = 0
        self._rotation_deadline = 0.0
        self._rotation_mode = "waiting"
        self._modal_overlay = None
        self._toast_queue = []
        self._toast_current_text = ""
        self._startup_restore_requested = False
        self._account_profile_request_user = ""
        self._tutorial_active = False
        self._tutorial_step = -1
        self._tutorial_finish_pending = False
        self._welcome_login_pending = False
        self._drop_reward_cache_data = self._load_drop_reward_cache()
        self._drop_reward_cache_account = ""
        self._drop_reward_processed_ids = set()
        self._drop_reward_progress = {}
        self._drop_reward_fresh_ids = set()
        self._drop_reward_inventory_ready = False
        self._drop_reward_feed_bootstrap_done = False
        self.api.update_install_callback = self.installRequested.emit
        self.installRequested.connect(self._install_ready)
        self.ui_icon_atlas = QPixmap(str(UI_ICON_ATLAS))
        self.nav_icons = {}
        if not self.ui_icon_atlas.isNull():
            for name, index in UI_ICON_CELLS.items():
                self.nav_icons[name] = QIcon(self.ui_icon_atlas.copy((index % 3) * 48, (index // 3) * 48, 48, 48))
        self._build_ui()
        self._load_settings_defaults()
        self._sync_language_selectors()
        self._setup_timers()
        self._setup_tray()
        self._run_task("startup", self.api._startup_tasks, (), self._startup_finished)

    def _load_ui_sound_preference(self):
        try:
            data = json.loads(UI_PREFERENCES_FILE.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                return bool(data.get("sounds_enabled", True))
        except (OSError, json.JSONDecodeError, TypeError):
            pass
        return True

    def _load_ui_sound_volume(self):
        try:
            data = json.loads(UI_PREFERENCES_FILE.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                return max(0, min(100, int(data.get("sound_volume", UI_SOUND_DEFAULT_VOLUME))))
        except (OSError, json.JSONDecodeError, TypeError, ValueError):
            pass
        return UI_SOUND_DEFAULT_VOLUME

    def _save_ui_sound_preference(self):
        try:
            APP_DIR.mkdir(parents=True, exist_ok=True)
            temporary = UI_PREFERENCES_FILE.with_suffix(".tmp")
            temporary.write_text(
                json.dumps({
                    "sounds_enabled": self.ui_sounds_enabled,
                    "sound_volume": self.ui_sound_volume,
                }, ensure_ascii=False),
                encoding="utf-8",
            )
            temporary.replace(UI_PREFERENCES_FILE)
        except (OSError, TypeError, ValueError):
            logging.getLogger("twitch_farming.ui").exception("Не удалось сохранить настройку звуков интерфейса")

    def _set_ui_sounds_enabled(self, enabled):
        self.ui_sounds_enabled = bool(enabled)
        if _UI_SOUND_PLAYER is not None:
            _UI_SOUND_PLAYER.enabled = self.ui_sounds_enabled
        self._save_ui_sound_preference()

    def _set_ui_sound_volume(self, value):
        self.ui_sound_volume = max(0, min(100, int(value)))
        if _UI_SOUND_PLAYER is not None:
            _UI_SOUND_PLAYER.set_volume(self.ui_sound_volume)
        if hasattr(self, "ui_sound_volume_label"):
            self.ui_sound_volume_label.setText(str(self.ui_sound_volume) + "%")
        self._save_ui_sound_preference()

    def _load_drop_reward_cache(self):
        try:
            data = json.loads(DROP_REWARD_CACHE_FILE.read_text(encoding="utf-8"))
            accounts = data.get("accounts") if isinstance(data, dict) else {}
            if isinstance(accounts, dict):
                return {"version": 1, "accounts": accounts}
        except (OSError, json.JSONDecodeError, TypeError):
            pass
        return {"version": 1, "accounts": {}}

    def _save_drop_reward_cache(self):
        if not self._drop_reward_cache_account:
            return
        try:
            accounts = self._drop_reward_cache_data.setdefault("accounts", {})
            accounts[self._drop_reward_cache_account] = {
                "processed": sorted(self._drop_reward_processed_ids)[-10000:],
                "updated_at": time.time(),
            }
            DROP_REWARD_CACHE_FILE.parent.mkdir(parents=True, exist_ok=True)
            temporary = DROP_REWARD_CACHE_FILE.with_suffix(".tmp")
            temporary.write_text(
                json.dumps(self._drop_reward_cache_data, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
            temporary.replace(DROP_REWARD_CACHE_FILE)
        except (OSError, TypeError, ValueError):
            logging.getLogger("twitch_farming.ui").exception("Не удалось сохранить кэш Twitch Drops")

    def _select_drop_reward_cache_account(self, auth, state):
        account = str(
            (auth or {}).get("username")
            or (auth or {}).get("authenticated_username")
            or (state or {}).get("authenticated_username")
            or (state or {}).get("username")
            or ""
        ).strip().lower()
        if not account:
            return False
        if account == self._drop_reward_cache_account:
            return True
        self._drop_reward_cache_account = account
        accounts = self._drop_reward_cache_data.get("accounts", {})
        entry = accounts.get(account, {}) if isinstance(accounts, dict) else {}
        values = entry.get("processed", []) if isinstance(entry, dict) else []
        self._drop_reward_processed_ids = {
            str(value).strip() for value in values if str(value).strip()
        } if isinstance(values, list) else set()
        self._drop_reward_progress = {}
        self._drop_reward_fresh_ids = set()
        self._drop_reward_inventory_ready = False
        self._drop_reward_feed_bootstrap_done = False
        return True

    def _drop_reward_normalize_name(self, value):
        name = str(value or "").strip()
        name = re.sub(r"\bid\s*=\s*[^, )]+", " ", name, flags=re.IGNORECASE)
        name = re.sub(r"\s+\d+\s*/\s*\d+\s*\(\s*\d+(?:\.\d+)?%\s*\)\s*$", "", name)
        name = re.sub(r"\s+", " ", name).strip().casefold()
        return name

    def _drop_reward_identity_keys(self, value):
        keys = set()
        sources = []
        if isinstance(value, dict):
            sources.append(value)
            for field in ("benefit", "drop", "self", "progress"):
                nested = value.get(field)
                if isinstance(nested, dict):
                    sources.append(nested)
            for source in sources:
                for field in ("id", "drop_id", "dropId", "dropInstanceId", "drop_instance_id", "benefitId", "benefit_id", "benefitID"):
                    identifier = str(source.get(field) or "").strip()
                    if identifier:
                        keys.add("id:" + identifier.casefold())
                for field in ("name", "displayName", "display_name", "title"):
                    name = self._drop_reward_normalize_name(source.get(field))
                    if name:
                        keys.add("name:" + name)
                benefit = source.get("benefit")
                if isinstance(benefit, str):
                    name = self._drop_reward_normalize_name(benefit)
                    if name:
                        keys.add("name:" + name)
        elif isinstance(value, (str, int, float)):
            text_value = str(value).strip()
            for match in re.finditer(r"\bid\s*=\s*([^, )]+)", text_value, re.IGNORECASE):
                keys.add("id:" + match.group(1).strip().casefold())
            name = self._drop_reward_normalize_name(text_value)
            if name:
                keys.add("name:" + name)
        return keys

    def _drop_reward_primary_key(self, keys):
        identifiers = sorted(key for key in keys if key.startswith("id:"))
        if identifiers:
            return identifiers[0]
        names = sorted(key for key in keys if key.startswith("name:"))
        return names[0] if names else ""

    def _drop_reward_progress_percent(self, drop):
        sources = [drop]
        for field in ("self", "progress", "drop"):
            nested = drop.get(field) if isinstance(drop, dict) else None
            if isinstance(nested, dict):
                sources.append(nested)
        for source in sources:
            for field in ("percentage", "watch_percentage", "watchPercentage", "progress_percentage", "progressPercentage", "percentage_complete", "percentageComplete"):
                value = source.get(field)
                if value is None:
                    continue
                try:
                    return max(0.0, min(100.0, float(value)))
                except (TypeError, ValueError):
                    match = re.search(r"-?\d+(?:\.\d+)?", str(value))
                    if match:
                        return max(0.0, min(100.0, float(match.group(0))))
            watched = next((source.get(field) for field in ("watched_minutes", "watchedMinutes", "current_minutes", "currentMinutes", "currentMinutesWatched", "current_minutes_watched", "minutesWatched") if source.get(field) is not None), None)
            required = next((source.get(field) for field in ("required_minutes", "requiredMinutes", "requiredMinutesWatched", "required_minutes_watched", "duration_minutes", "minutesRequired") if source.get(field) is not None), None)
            try:
                if required is not None and float(required) > 0:
                    return max(0.0, min(100.0, float(watched or 0) * 100.0 / float(required)))
            except (TypeError, ValueError):
                pass
        return 100.0 if _drop_is_claimed(drop) else 0.0

    def _drop_feed_references(self, item):
        if isinstance(item, dict):
            kind = str(item.get("kind") or item.get("type") or item.get("reward_type") or "").strip().lower()
            title = str(item.get("title") or item.get("name") or "").strip()
            description = str(item.get("description") or "").strip()
            combined = (title + " " + description + " " + kind).casefold()
            is_drop = kind in ("gift", "drop", "twitch_drop", "twitch drop") or "twitch drop" in combined
            if not is_drop:
                return []
            return [value for value in (title, description) if value]
        text_value = str(item or "").strip()
        marker = text_value.casefold().find("twitch drop")
        if marker < 0:
            return []
        reference = text_value[marker + len("twitch drop"):].lstrip(" ·:")
        return [reference] if reference else []

    def _bootstrap_drop_reward_feed_cache(self, state):
        if self._drop_reward_feed_bootstrap_done or not isinstance(state, dict):
            return False
        rewards = state.get("rewards")
        events = state.get("events")
        if not isinstance(rewards, list) or not isinstance(events, list):
            return False
        changed = False
        for item in rewards:
            for reference in self._drop_feed_references(item):
                keys = self._drop_reward_identity_keys(reference)
                before = len(self._drop_reward_processed_ids)
                self._drop_reward_processed_ids.update(keys)
                changed = changed or len(self._drop_reward_processed_ids) != before
        for item in events:
            for reference in self._drop_feed_references(item):
                keys = self._drop_reward_identity_keys(reference)
                before = len(self._drop_reward_processed_ids)
                self._drop_reward_processed_ids.update(keys)
                changed = changed or len(self._drop_reward_processed_ids) != before
        self._drop_reward_feed_bootstrap_done = True
        if changed:
            self._save_drop_reward_cache()
        return changed

    def _sync_drop_reward_cache(self, drops_state, auth, state):
        if not self._select_drop_reward_cache_account(auth, state):
            return
        self._bootstrap_drop_reward_feed_cache(state)
        if not isinstance(drops_state, dict) or not drops_state.get("loaded") or drops_state.get("loading") or drops_state.get("error"):
            return
        observed = {}
        for campaign in drops_state.get("campaigns", []) or []:
            if not isinstance(campaign, dict):
                continue
            raw_drops = campaign.get("drops") or campaign.get("timeBasedDrops") or campaign.get("visible_drops") or []
            if isinstance(raw_drops, dict):
                raw_drops = raw_drops.get("nodes") or raw_drops.get("edges") or []
            for item in raw_drops if isinstance(raw_drops, list) else []:
                drop = item.get("node", item) if isinstance(item, dict) else item
                if not isinstance(drop, dict):
                    continue
                keys = self._drop_reward_identity_keys(drop)
                primary = self._drop_reward_primary_key(keys)
                if not primary:
                    continue
                observed[primary] = (keys, self._drop_reward_progress_percent(drop))
        if not self._drop_reward_inventory_ready:
            for primary, (keys, percentage) in observed.items():
                self._drop_reward_progress[primary] = percentage
                for key in keys:
                    self._drop_reward_progress[key] = percentage
                if percentage >= 100:
                    self._drop_reward_processed_ids.update(keys)
            self._drop_reward_inventory_ready = True
            self._save_drop_reward_cache()
            return
        changed = False
        for primary, (keys, percentage) in observed.items():
            previous = next((self._drop_reward_progress[key] for key in keys if key in self._drop_reward_progress), None)
            already_processed = bool(keys.intersection(self._drop_reward_processed_ids))
            if percentage >= 100:
                if previous is not None and previous < 100 and not already_processed:
                    self._drop_reward_fresh_ids.update(keys)
                    self._drop_reward_processed_ids.update(keys)
                    changed = True
                elif not already_processed:
                    self._drop_reward_processed_ids.update(keys)
                    changed = True
            self._drop_reward_progress[primary] = percentage
            for key in keys:
                self._drop_reward_progress[key] = percentage
        if changed:
            self._save_drop_reward_cache()

    def _allow_drop_notification(self, reference):
        if not self._drop_reward_inventory_ready:
            return False
        keys = self._drop_reward_identity_keys(reference)
        if not keys:
            return False
        if keys.intersection(self._drop_reward_fresh_ids):
            return True
        if keys.intersection(self._drop_reward_processed_ids):
            return False
        previous = [
            self._drop_reward_progress[key]
            for key in keys
            if key in self._drop_reward_progress
        ]
        if previous and min(previous) < 100:
            self._drop_reward_fresh_ids.update(keys)
            self._drop_reward_processed_ids.update(keys)
            self._save_drop_reward_cache()
            return True
        return False

    def _build_ui(self):
        self.setStyleSheet(self._style())
        shell = QFrame()
        shell.setObjectName("shell")
        self.setCentralWidget(shell)
        self.toast = QLabel(shell)
        self.toast.setObjectName("toast")
        self.toast.setTextFormat(Qt.TextFormat.PlainText)
        self.toast.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.toast.setWordWrap(True)
        self.toast.setMinimumWidth(240)
        self.toast.setMaximumWidth(620)
        self.toast.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Preferred)
        self.toast.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.toast.hide()
        self.toast_timer = QTimer(self)
        self.toast_timer.setSingleShot(True)
        self.toast_timer.timeout.connect(self._show_next_toast)
        outer = QVBoxLayout(shell)
        outer.setContentsMargins(1, 1, 1, 1)
        outer.setSpacing(0)
        self.title_bar = TitleBar()
        self.title_bar.languageChanged.connect(self._change_language)
        self.title_bar.searchChanged.connect(self._search_channels)
        self.title_bar.minimizeRequested.connect(self.showMinimized)
        self.title_bar.maximizeRequested.connect(self._toggle_maximize)
        self.title_bar.closeRequested.connect(self.close)
        outer.addWidget(self.title_bar)
        body = QHBoxLayout()
        body.setContentsMargins(0, 0, 0, 0)
        body.setSpacing(0)
        outer.addLayout(body, 1)
        self.sidebar = QFrame()
        self.sidebar.setObjectName("sidebar")
        self.sidebar.setFixedWidth(238)
        side = QVBoxLayout(self.sidebar)
        side.setContentsMargins(10, 12, 10, 12)
        side.setSpacing(6)
        logo = TwitchLogo()
        side.addWidget(logo, 0, Qt.AlignmentFlag.AlignHCenter)
        brand = QLabel("TWITCH FARMING")
        brand.setObjectName("brandText")
        brand.setAlignment(Qt.AlignmentFlag.AlignCenter)
        brand.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        side.addWidget(brand)
        side.addSpacing(8)
        self.nav_buttons = []
        nav_items = [
            ("Каналы", 0, "channels"),
            ("Инвентарь Drops", 1, "drops"),
            ("Фолловеры", 2, "followers"),
            ("Настройки", 3, "settings"),
            ("Настройки прогнозов", 4, "bets"),
            ("События и журнал", 5, "events"),
            ("О проекте", 6, "about")
        ]
        for title, index, icon_name in nav_items:
            button = QPushButton(title)
            button.setObjectName("navButton")
            button.setCheckable(True)
            button.setFixedHeight(44)
            button.setMinimumWidth(0)
            button.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
            button.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
            button.setSvgIcon(icon_name, 20)
            button.clicked.connect(lambda checked=False, value=index: self._navigate(value))
            side.addWidget(button)
            self.nav_buttons.append(button)
        side.addStretch()
        account_footer = QFrame()
        account_footer.setObjectName("accountFooter")
        account_footer.setMinimumHeight(48)
        account_footer.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        account_footer_row = QHBoxLayout(account_footer)
        account_footer_row.setContentsMargins(7, 6, 7, 6)
        account_footer_row.setSpacing(7)
        self.account_avatar_sidebar = QLabel("T")
        self.account_avatar_sidebar.setObjectName("accountAvatar")
        self.account_avatar_sidebar.setFixedSize(34, 34)
        self.account_avatar_sidebar.setAlignment(Qt.AlignmentFlag.AlignCenter)
        account_footer_row.addWidget(self.account_avatar_sidebar)
        self.account_sidebar = QLabel("АККАУНТ НЕ ПОДКЛЮЧЁН")
        self.account_sidebar.setObjectName("sidebarAccount")
        self.account_sidebar.setWordWrap(True)
        self.account_sidebar.setAlignment(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft)
        self.account_sidebar.setMinimumWidth(0)
        account_footer_row.addWidget(self.account_sidebar, 1)
        side.addWidget(account_footer)
        self.version_sidebar = QLabel("v" + APP_VERSION)
        self.version_sidebar.setObjectName("sidebarVersion")
        self.version_sidebar.setAlignment(Qt.AlignmentFlag.AlignCenter)
        side.addWidget(self.version_sidebar)
        body.addWidget(self.sidebar)
        self.stack = QStackedWidget()
        self.stack.setObjectName("pageStack")
        body.addWidget(self.stack, 1)
        self._build_channels_page()
        self._build_drops_page()
        self._build_followers_page()
        self._build_settings_page()
        self._build_bets_page()
        self._build_logs_page()
        self._build_about_page()
        self._navigate(0)
        self._build_initialization_overlay(shell)
        self._build_welcome_overlay(shell)
        self._build_tutorial_overlay(shell)
        QApplication.instance().installEventFilter(self)
        for widget_type in (QScrollBar, QLineEdit, QTextEdit, QComboBox):
            for widget in self.findChildren(widget_type):
                widget.setContextMenuPolicy(Qt.ContextMenuPolicy.NoContextMenu)

    def _search_channels(self, value):
        self.channel_search_text = str(value or "").strip().lower()
        if self.channel_search_text and self.current_page != 0:
            self._navigate(0)
        self._render_channels()

    def _build_initialization_overlay(self, parent):
        self.initialization_overlay = QFrame(parent)
        self.initialization_overlay.setObjectName("initializationOverlay")
        outer = QVBoxLayout(self.initialization_overlay)
        outer.setContentsMargins(20, 20, 20, 20)
        outer.addStretch()
        row = QHBoxLayout()
        row.addStretch()
        card = QFrame()
        card.setObjectName("initializationCard")
        card.setMinimumWidth(330)
        card.setMaximumWidth(430)
        box = QVBoxLayout(card)
        box.setContentsMargins(26, 24, 26, 24)
        box.setSpacing(12)
        logo = TwitchLogo()
        box.addWidget(logo, 0, Qt.AlignmentFlag.AlignHCenter)
        self.initialization_title = QLabel("Инициализация...")
        self.initialization_title.setObjectName("initializationTitle")
        self.initialization_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        box.addWidget(self.initialization_title)
        self.initialization_text = QLabel("Подготавливаем данные и проверяем сохранённую сессию Twitch.")
        self.initialization_text.setObjectName("initializationText")
        self.initialization_text.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.initialization_text.setWordWrap(True)
        box.addWidget(self.initialization_text)
        self.initialization_progress = QProgressBar()
        self.initialization_progress.setRange(0, 0)
        self.initialization_progress.setTextVisible(False)
        self.initialization_progress.setFixedHeight(5)
        box.addWidget(self.initialization_progress)
        self.initialization_close = QPushButton("Закрыть приложение")
        self.initialization_close.setSvgIcon("power", 15, danger=True)
        self.initialization_close.setObjectName("dangerButton")
        self.initialization_close.clicked.connect(QApplication.quit)
        self.initialization_close.hide()
        box.addWidget(self.initialization_close)
        row.addWidget(card, 0, Qt.AlignmentFlag.AlignCenter)
        row.addStretch()
        outer.addLayout(row)
        outer.addStretch()
        self.initialization_overlay.setGeometry(parent.rect())
        self.initialization_overlay.show()
        self.initialization_overlay.raise_()

    def _build_welcome_overlay(self, parent):
        self.welcome_overlay = QFrame(parent)
        self.welcome_overlay.setObjectName("firstRunOverlay")
        self.welcome_overlay.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        outer = QVBoxLayout(self.welcome_overlay)
        outer.setContentsMargins(24, 24, 24, 24)
        outer.addStretch()
        row = QHBoxLayout()
        row.addStretch()
        card = QFrame()
        card.setObjectName("firstRunCard")
        card.setMinimumWidth(360)
        card.setMaximumWidth(470)
        box = QVBoxLayout(card)
        box.setContentsMargins(28, 25, 28, 24)
        box.setSpacing(13)
        logo = TwitchLogo()
        box.addWidget(logo, 0, Qt.AlignmentFlag.AlignHCenter)
        title = QLabel("Добро пожаловать в Twitch Farming")
        title.setObjectName("firstRunTitle")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setWordWrap(True)
        box.addWidget(title)
        description = QLabel("Подключи аккаунт Twitch, чтобы собирать Channel Points, Drops и автоматически следить за нужными стримерами.")
        description.setObjectName("firstRunDescription")
        description.setAlignment(Qt.AlignmentFlag.AlignCenter)
        description.setWordWrap(True)
        box.addWidget(description)
        language_row = QHBoxLayout()
        language_label = QLabel("Язык интерфейса")
        language_label.setObjectName("statusHint")
        language_row.addWidget(language_label, 1)
        self.welcome_language_combo = QComboBox()
        self.welcome_language_combo.setObjectName("welcomeLanguage")
        self.welcome_language_combo.addItem("Русский", "ru")
        self.welcome_language_combo.addItem("English", "en")
        self.welcome_language_combo.setMinimumWidth(130)
        self.welcome_language_combo.currentIndexChanged.connect(
            lambda index: self._change_language(str(self.welcome_language_combo.itemData(index) or "ru"))
        )
        language_row.addWidget(self.welcome_language_combo)
        box.addLayout(language_row)
        self.welcome_username = QLineEdit()
        self.welcome_username.setObjectName("welcomeUsername")
        self.welcome_username.setPlaceholderText("Логин Twitch")
        self.welcome_username.setFixedHeight(38)
        box.addWidget(self.welcome_username)
        self.welcome_login_button = QPushButton("Войти через Twitch")
        self.welcome_login_button.setObjectName("primaryButton")
        self.welcome_login_button.setSvgIcon("login", 16)
        self.welcome_login_button.setFixedHeight(40)
        self.welcome_login_button.clicked.connect(self._welcome_login)
        box.addWidget(self.welcome_login_button)
        self.welcome_status = QLabel("После нажатия откроется окно подтверждения входа на сайте Twitch.")
        self.welcome_status.setObjectName("firstRunStatus")
        self.welcome_status.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.welcome_status.setWordWrap(True)
        box.addWidget(self.welcome_status)
        row.addWidget(card, 0, Qt.AlignmentFlag.AlignCenter)
        row.addStretch()
        outer.addLayout(row)
        outer.addStretch()
        self.welcome_overlay.setGeometry(parent.rect())
        self.welcome_overlay.hide()

    def _build_tutorial_overlay(self, parent):
        self.tutorial_overlay = TutorialOverlay(parent)
        self.tutorial_overlay.setObjectName("tutorialOverlay")
        outer = QVBoxLayout(self.tutorial_overlay)
        outer.setContentsMargins(20, 20, 20, 18)
        outer.addStretch()
        row = QHBoxLayout()
        row.addStretch()
        self.tutorial_card = QFrame()
        self.tutorial_card.setObjectName("tutorialCard")
        self.tutorial_card.setMaximumWidth(570)
        card_layout = QVBoxLayout(self.tutorial_card)
        card_layout.setContentsMargins(20, 16, 20, 16)
        card_layout.setSpacing(7)
        header = QHBoxLayout()
        eyebrow = QLabel("ИНТЕРАКТИВНОЕ ОБУЧЕНИЕ")
        eyebrow.setObjectName("tutorialEyebrow")
        header.addWidget(eyebrow)
        header.addStretch()
        self.tutorial_progress = QLabel("")
        self.tutorial_progress.setObjectName("tutorialProgress")
        header.addWidget(self.tutorial_progress)
        card_layout.addLayout(header)
        self.tutorial_title = QLabel("")
        self.tutorial_title.setObjectName("tutorialTitle")
        self.tutorial_title.setWordWrap(True)
        card_layout.addWidget(self.tutorial_title)
        self.tutorial_description = QLabel("")
        self.tutorial_description.setObjectName("tutorialDescription")
        self.tutorial_description.setWordWrap(True)
        card_layout.addWidget(self.tutorial_description)
        footer = QHBoxLayout()
        footer.addStretch()
        self.tutorial_next_button = QPushButton("Далее")
        self.tutorial_next_button.setObjectName("primaryButton")
        self.tutorial_next_button.setMinimumWidth(145)
        self.tutorial_next_button.setFixedHeight(36)
        self.tutorial_next_button.setSvgIcon("arrow-right", 14)
        self.tutorial_next_button.clicked.connect(self._advance_tutorial)
        footer.addWidget(self.tutorial_next_button)
        card_layout.addLayout(footer)
        row.addWidget(self.tutorial_card)
        row.addStretch()
        outer.addLayout(row)
        self.tutorial_overlay.setGeometry(parent.rect())
        self.tutorial_overlay.hide()

    def _welcome_login(self):
        username = self.welcome_username.text().strip()
        if not username:
            self.welcome_status.setText(translate_text("Сначала укажи Twitch-логин."))
            self.welcome_username.setFocus()
            return
        if self._welcome_login_pending:
            return
        self._welcome_login_pending = True
        self.welcome_login_button.setEnabled(False)
        self.welcome_login_button.setText("Ожидаем подтверждения Twitch...")
        self.welcome_status.setText("Открой окно браузера и подтверди вход в Twitch.")
        def completed(result, error):
            if error or not isinstance(result, dict) or not result.get("ok"):
                self._welcome_login_pending = False
                self.welcome_login_button.setEnabled(True)
                self.welcome_login_button.setText("Войти через Twitch")
                self.welcome_status.setText(str(error or (result or {}).get("message") or "Не удалось начать вход. Попробуй ещё раз."))
            else:
                self.welcome_status.setText("Открой окно браузера и подтверди вход в Twitch.")
        self._run_task("welcome-login", self.api.login, (username,), completed)

    def _update_welcome_status(self, auth):
        worker_state = str(auth.get("worker_state") or "").lower()
        waiting = bool(auth.get("worker_alive") or auth.get("restore_pending") or worker_state in ("restoring", "running"))
        if waiting:
            self._welcome_login_pending = True
            self.welcome_login_button.setEnabled(False)
            self.welcome_login_button.setText("Ожидаем подтверждения Twitch...")
            self.welcome_status.setText(str(auth.get("auth_status") or "Подтверди вход в открывшемся окне браузера."))
        else:
            self._welcome_login_pending = False
            self.welcome_login_button.setEnabled(True)
            self.welcome_login_button.setText("Войти через Twitch")
            error = str(auth.get("auth_error") or "")
            self.welcome_status.setText(error if worker_state == "failed" and error else "После нажатия откроется окно подтверждения входа на сайте Twitch.")

    def _update_first_run_gate(self, auth):
        if not self._startup_restore_requested or not self._startup_snapshot_received:
            return
        auth = auth if isinstance(auth, dict) else {}
        worker_state = str(auth.get("worker_state") or "").lower()
        waiting = bool(auth.get("worker_alive") or auth.get("restore_pending") or worker_state in ("restoring", "running"))
        if waiting:
            return
        self.initialization_overlay.hide()
        if auth.get("authenticated"):
            self.welcome_overlay.hide()
            if not self.latest_state.get("tutorial_done"):
                self._render_active_slots()
                self._start_tutorial()
            elif self._tutorial_active:
                self._tutorial_active = False
                self.tutorial_overlay.hide()
        else:
            if self._tutorial_active:
                self._tutorial_active = False
                self.tutorial_overlay.hide()
            username = str(self.latest_state.get("username") or "")
            if username and not self.welcome_username.text():
                self.welcome_username.setText(username)
            self._update_welcome_status(auth)
            self.welcome_overlay.show()
            self.welcome_overlay.raise_()

    def _start_tutorial(self):
        if self._tutorial_active or self.latest_state.get("tutorial_done"):
            return
        self._tutorial_active = True
        self._tutorial_step = 0
        self.welcome_overlay.hide()
        self._show_tutorial_step()

    def _show_tutorial_step(self):
        steps = (
            (0, "Добавление каналов", "Добавляй стримеров кнопкой «Добавить канал» или открой «Фолловеры» и добавляй каналы прямо из списка подписок."),
            (0, "Два активных слота и ротация", "Одновременно приложение смотрит до двух стримеров. Когда наступает время смены, каналы автоматически ротируются по кругу на следующие доступные эфиры."),
            (1, "Целевой фарм Drops", "Выбери кампанию и нажми «Фармить кампанию». Приложение будет подбирать подходящие эфиры и собирать награды именно этой кампании."),
            (3, "Настройки автоматизации", "Включи автосбор Twitch Drops и моментов, переход по рейдам, а также настрой сворачивание в трей и автозапуск фарма."),
            (4, "Автоставки на прогнозах", "Выбери стратегию автоставок, настрой лимиты и фильтры участников. Эти параметры будут использоваться при автоматическом участии в прогнозах."),
            (0, "Готово к запуску", "Теперь ты знаешь основные разделы. Нажми «Запустить фарм» на вкладке «Каналы», чтобы начать сбор наград.")
        )
        if not 0 <= self._tutorial_step < len(steps):
            return
        QToolTip.hideText()
        if hasattr(self, "toast_timer"):
            self.toast_timer.stop()
        if hasattr(self, "_toast_queue"):
            self._toast_queue.clear()
            self._toast_current_text = ""
        if hasattr(self, "toast"):
            self.toast.hide()
        page, title, description = steps[self._tutorial_step]
        self._navigate(page)
        self.tutorial_title.setText(title)
        self.tutorial_description.setText(description)
        self.tutorial_progress.setText(
            translate_text("Шаг {current} из {total}").format(current=self._tutorial_step + 1, total=len(steps))
        )
        final_step = self._tutorial_step == len(steps) - 1
        self.tutorial_next_button.setText("Начать работу" if final_step else "Далее")
        self.tutorial_next_button.setSvgIcon("check" if final_step else "arrow-right", 14)
        self.tutorial_overlay.setGeometry(self.centralWidget().rect())
        self.tutorial_overlay.show()
        self.tutorial_overlay.raise_()
        self.tutorial_overlay.setFocus()
        QTimer.singleShot(50, self._prepare_tutorial_step_geometry)
        if self._tutorial_step == 1:
            QTimer.singleShot(320, self._update_tutorial_spotlights)

    def _prepare_tutorial_step_geometry(self):
        if not self._tutorial_active or not self.tutorial_overlay.isVisible():
            return
        if self._tutorial_step == 2 and hasattr(self, "drops_scroll"):
            self.drops_scroll.ensureWidgetVisible(self.drops_cards_area, 20, 20)
        elif self._tutorial_step == 3 and hasattr(self, "settings_scroll"):
            self.settings_scroll.ensureWidgetVisible(self.farm_actions_panel, 20, 20)
        elif self._tutorial_step == 4 and hasattr(self, "bets_scroll"):
            self.bets_scroll.ensureWidgetVisible(self.bet_strategy_panel, 20, 20)
        self.tutorial_overlay.setGeometry(self.centralWidget().rect())
        self.tutorial_overlay.raise_()
        QTimer.singleShot(50, self._update_tutorial_spotlights)

    def _tutorial_widget_rect(self, target_widget):
        if target_widget is None:
            return None
        try:
            if not target_widget.isVisible():
                return None
            window_point = target_widget.mapTo(self, QPoint(0, 0))
            overlay_origin = self.tutorial_overlay.mapTo(self, QPoint(0, 0))
            overlay_point = window_point - overlay_origin
            rect = QRect(overlay_point, target_widget.size()).adjusted(-8, -8, 8, 8)
            rect = rect.intersected(self.tutorial_overlay.rect())
            return rect if rect.width() > 0 and rect.height() > 0 else None
        except RuntimeError:
            return None

    def _update_tutorial_spotlights(self):
        if not self._tutorial_active or not self.tutorial_overlay.isVisible():
            return
        targets = []
        if self._tutorial_step == 0:
            targets.extend((self.add_channel_button, self.nav_buttons[2]))
        elif self._tutorial_step == 1:
            targets.append(self.active_panel)
        elif self._tutorial_step == 2:
            targets.append(self.drops_cards_area)
        elif self._tutorial_step == 3:
            targets.extend((self.farm_actions_panel, self.application_settings_panel))
        elif self._tutorial_step == 4:
            targets.extend((self.bet_strategy_panel, self.bet_filter_panel))
        elif self._tutorial_step == 5:
            targets.append(self.farm_button)
        rects = [rect for rect in (self._tutorial_widget_rect(widget) for widget in targets) if rect is not None]
        self.tutorial_overlay.set_spotlights(rects)

    def _advance_tutorial(self):
        if not self._tutorial_active or self._tutorial_finish_pending:
            return
        if self._tutorial_step < 5:
            self._tutorial_step += 1
            self._show_tutorial_step()
            return
        self._tutorial_finish_pending = True
        self.tutorial_next_button.setEnabled(False)
        def completed(result, error):
            self._tutorial_finish_pending = False
            if error or not isinstance(result, dict) or not result.get("ok"):
                self.tutorial_next_button.setEnabled(True)
                self._notify(str(error or (result or {}).get("message") or "Не удалось сохранить завершение обучения."))
                return
            self.latest_state["tutorial_done"] = True
            self._tutorial_active = False
            self.tutorial_overlay.hide()
            self._navigate(0)
            self._poll_state()
        self._run_task("finish-tutorial", self.api.finish_tutorial, (), completed)

    def _show_initialization_error(self, message):
        self.initialization_title.setText("Не удалось запустить приложение")
        self.initialization_text.setText(str(message or "Неизвестная ошибка")[:500])
        self.initialization_progress.hide()
        self.initialization_close.show()
        self.initialization_overlay.show()
        self.initialization_overlay.raise_()


    def _style(self):
        combo_arrow = str(RESOURCE_ROOT / "assets" / "combo_chevron.svg").replace("\\", "/")
        return """
        QWidget { color:#F0EDF7; font-family:"Segoe UI"; font-size:12px; }
        QMainWindow#mainWindow { background:#090911; border:0; }
        QFrame#shell { background:#0C0C15; border:1px solid #29263D; border-radius:0; }
        QFrame[frameShape="4"], QFrame[frameShape="5"], QFrame#separator { background-color:#232332; max-height:1px; border:none; }
        QFrame#titleBar { background:#10101A; border:0; border-bottom:1px solid #28263A; }
        QLineEdit#titleSearch { background:#191725; border:1px solid #302B48; border-radius:14px; padding:4px 12px; color:#E9E4F5; font-size:11px; }
        QLineEdit#titleSearch:focus { border-color:#7950BD; background:#211B31; }
        QLabel#titleStatus { background:#1A1825; border:1px solid #343047; border-radius:10px; padding:2px 7px; font-size:9px; font-weight:800; }
        QLabel#sessionTimer { color:#B8B1C8; font-family:Consolas; font-size:10px; padding:2px 5px; }
        QLabel#sessionPoints { color:#D9C4FF; font-size:10px; font-weight:800; padding:2px 4px; }
        QPushButton#windowControl { background:transparent; border:0; color:#A8A2B9; font-size:15px; border-radius:6px; }
        QPushButton#windowControl:hover { background:#282438; color:white; }
        QPushButton#windowControl:last-child:hover { background:#A83D55; }
        QFrame#initializationOverlay { background:rgba(8,8,14,238); border:0; }
        QFrame#initializationCard { background:qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 #211B31,stop:1 #151420); border:1px solid #51406D; border-radius:16px; }
        QLabel#initializationTitle { color:#F7F2FF; font-size:18px; font-weight:900; }
        QLabel#initializationText { color:#AAA2B9; font-size:11px; }
        QProgressBar { background:#242331; border:0; border-radius:3px; }
        QProgressBar::chunk { background:#9958EE; border-radius:3px; }
        QFrame#accountFooter { background:#191724; border:1px solid #322A43; border-radius:9px; }
        QLabel#accountAvatar, QLabel#accountAvatarLarge { background:#29243A; border:1px solid #5B477B; border-radius:26px; color:#D3BEFF; font-size:12px; font-weight:900; }
        QLabel#accountAvatar { border-radius:17px; }
        QLabel#accountAvatarLarge { border-radius:26px; font-size:16px; }
        QFrame#sidebar { background:#11101B; border:0; border-right:1px solid #2B263D; border-radius:0; }
        QLabel#brandText { color:#F5F1FF; font-size:15px; font-weight:800; letter-spacing:1.2px; }
        QPushButton#navButton { min-height:44px; background:transparent; border:1px solid transparent; border-radius:10px; text-align:left; padding:8px 10px; color:#AFA9C0; font-size:14px; font-weight:650; }
        QPushButton#navButton:hover { background:#211D31; color:#FFFFFF; border-color:#302944; }
        QPushButton#navButton:checked { background:#352253; border-color:#65448F; color:#E7D8FF; }
        QPushButton#navButton:checked:hover { background:#3B275F; }
        QLabel#sidebarAccount { color:#E8E2F2; font-size:14px; font-weight:700; padding:1px 0; }
        QLabel#sidebarVersion { color:#6E687D; font-size:9px; padding:3px; }
        QStackedWidget#pageStack { background:#0C0C15; border:0; }
        QWidget#pageContent { background:#0C0C15; }
        QLabel#pageTitle { color:#FFFFFF; font-size:20px; font-weight:850; }
        QLabel#pageSubtitle { color:#8E879F; font-size:11px; }
        QLabel#sectionTitle { color:#F2EDFF; font-size:14px; font-weight:800; }
        QLabel#sectionEyebrow { color:#B596FF; font-size:9px; font-weight:900; letter-spacing:1px; }
        QLabel#rotationTimer { color:#AFA2C7; font-size:9px; font-weight:700; }
        QLabel#mutedText, QLabel#smallMuted { color:#918BA2; }
        QLabel#smallMuted { font-size:10px; }
        QLabel#statusHint { color:#A49DB3; font-size:10px; }
        QLabel#toast { background:#211F2B; border:1px solid #51436F; border-radius:8px; padding:8px 14px; color:#F3EFFA; font-weight:700; }
        QWidget#modalOverlay { background-color:rgba(0, 0, 0, 185); }
        QLabel#modalTitle { color:#FFFFFF; font-size:16px; font-weight:800; }
        QLabel#modalMessage { color:#C8C2D2; font-size:12px; }
        QFrame#modalCard { background:#16161D; border:1px solid #262630; border-radius:10px; }
        QLineEdit#modalInput, QTextEdit#modalEditor { background:#101016; border:1px solid #343143; border-radius:7px; padding:8px; color:#F4F1F9; }
        QFrame#panel, QFrame#channelCard, QFrame#campaignCard, QFrame#followerCard, QFrame#settingCard, QFrame#feedCard { background:qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 #1B1929,stop:1 #14131F); border:1px solid #37314D; border-radius:11px; }
        QFrame#channelCard:hover, QFrame#campaignCard:hover, QFrame#followerCard:hover, QFrame#settingCard:hover { border-color:#70569B; }
        QFrame#channelActions { background:transparent; border:0; }
        QFrame#followerCard[added="true"] { background:qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 #261E38,stop:1 #171522); border:1px solid #7655A5; }
        QFrame#followerCard[live="true"] { background:qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 #38202C,stop:1 #1B1520); border:2px solid #D94B69; }
        QFrame#followerCard[live="true"]:hover { border-color:#FF6A86; background:qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 #442332,stop:1 #211722); }
        QLabel#followerLiveBadge { color:#FFFFFF; background:#B82E50; border:1px solid #FF718C; border-radius:6px; padding:2px 5px; font-size:9px; font-weight:900; }
        QLabel#followerKickBadge { color:#D6FFE9; background:#183B2B; border:1px solid #2D8A5E; border-radius:6px; padding:2px 5px; font-size:8px; font-weight:900; }
        QLabel#followerTwitchBadge { color:#E5D7FF; background:#33224E; border:1px solid #7550A7; border-radius:6px; padding:2px 5px; font-size:8px; font-weight:900; }
        QPushButton#followerAddButton { background:#22212B; border:1px solid #383744; color:#C4BFCC; padding:3px 5px; border-radius:6px; font-size:8px; font-weight:700; }
        QPushButton#followerAddButton:hover { background:#2D2A38; border-color:#575164; }
        QPushButton#followerAddedButton { background:#302345; border:1px solid #7655A5; color:#DCCAFF; padding:3px 5px; border-radius:6px; font-size:8px; font-weight:800; }
        QPushButton#followerAddedButton:disabled { background:#302345; border:1px solid #7655A5; color:#DCCAFF; }
        QPushButton#followerAddedButton:hover { background:#3A2B52; }
        QFrame#channelCard[selected="true"] { background:#241A36; border-color:#A36BFF; }
        QPushButton#cardAction { background:#211E2C; border:1px solid #383247; color:#D2CBE0; padding:0; border-radius:6px; font-size:11px; font-weight:700; }
        QPushButton#cardAction:hover { background:#2B263B; border-color:#7656A2; }
        QPushButton#cardAction:disabled, QPushButton#smallDanger:disabled { color:#696575; background:#181720; border-color:#282632; }
        QLabel#channelAvatar { background:#29243A; border:1px solid #6A5687; border-radius:32px; color:#C9B8F0; font-size:18px; font-weight:800; }
        QLabel#slotAvatar, QLabel#miniAvatar { background:transparent; border:0; border-radius:0; color:#C9B8F0; font-weight:800; }
        QLabel#campaignImage { background:#241D36; border-radius:8px; color:#A98AFF; font-weight:800; }
        QLabel#rewardIcon { background:#242034; border-radius:8px; color:#E7D6FF; }
        QLabel#channelName { color:#FFFFFF; font-size:14px; font-weight:800; }
        QLabel#channelLogin { color:#928BA2; font-size:11px; }
        QLabel#channelViewers { color:#AAA3B8; font-size:9px; }
        QLabel#channelSlotBadge { color:#D8C5FF; background:#392858; border:1px solid #5E4383; border-radius:5px; padding:2px 6px; font-size:8px; font-weight:900; }
        QLabel#channelQueueBadge { color:#F5CF82; background:#392D1C; border:1px solid #8A6A32; border-radius:5px; padding:3px 7px; font-size:8px; font-weight:900; }
        QLabel#channelLoadingBadge { color:#E9DBFF; background:#332448; border:1px solid #8A68C3; border-radius:5px; padding:3px 7px; font-size:8px; font-weight:900; }
        QFrame#channelCard[loading="true"] { border:1px solid #7652B3; }
        QFrame#channelCard[loading="true"][loadingPulse="true"] { background:qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 #281F3B,stop:1 #191523); border:2px solid #B18BFF; }
        QFrame#channelCard[watchState="watching"], QFrame#channelCard[watchState="accepted"] { border:1px solid #3E9B76; background:qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 #1C2A29,stop:1 #151821); }
        QFrame#channelCard[watchState="checking"] { border:1px solid #9A6BE0; background:qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 #261E39,stop:1 #171522); }
        QFrame#channelCard[watchState="error"] { border:1px solid #C6536D; background:qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 #35202A,stop:1 #1B151F); }
        QLabel#channelWatchingBadge, QLabel#channelAcceptedBadge, QLabel#channelErrorBadge { border-radius:5px; padding:3px 5px; font-size:8px; font-weight:900; }
        QLabel#channelWatchingBadge { color:#9CE8C7; background:#1D392F; border:1px solid #367B5E; }
        QLabel#channelAcceptedBadge { color:#D2FFE9; background:#20503A; border:1px solid #3C9D70; }
        QLabel#channelErrorBadge { color:#FFB0BD; background:#43212C; border:1px solid #B84C66; }
        QLabel#channelCategory { color:#BBA6E7; font-size:9px; font-weight:650; }
        QLabel#channelBalance { color:#FFFFFF; font-size:14px; font-weight:700; }
        QLabel#channelCurrencyName { color:#BDB7C9; font-size:9px; font-weight:600; }
        QLabel#channelCurrencyIcon { background:transparent; border:none; border-radius:0; color:#D8C7F6; font-size:18px; font-weight:900; padding:0; }
        QLabel#liveBadge, QLabel#offlineBadge, QLabel#watchBadge, QLabel#temporaryBadge, QLabel#purpleBadge { font-size:8px; font-weight:900; padding:3px 5px; border-radius:5px; }
        QLabel#liveBadge { color:#FF8593; background:#36202A; }
        QLabel#offlineBadge { color:#8C8799; background:#252530; }
        QLabel#watchBadge { color:#CDB4FF; background:#302345; }
        QLabel#temporaryBadge { color:#F5C36B; background:#322A1B; }
        QLabel#purpleBadge { color:#D4BCFF; background:#302345; }
        QFrame#activeSlotCard { background:#201A30; border:1px solid #44335F; border-radius:8px; }
        QLabel#slotCurrentBadge { color:#82D8B3; background:#1D352D; border-radius:5px; padding:2px 5px; font-size:8px; font-weight:900; }
        QLabel#slotReadyBadge { color:#D7BFFF; background:#302344; border-radius:5px; padding:2px 5px; font-size:8px; font-weight:900; }
        QLabel#slotEmptyBadge { color:#8C8799; background:#252530; border-radius:5px; padding:2px 5px; font-size:8px; font-weight:900; }
        QFrame#dropsSummary { background:qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 #211B31,stop:1 #171522); border:1px solid #45365E; border-radius:12px; }
        QLabel#dropSummaryValue { color:#FFFFFF; font-size:22px; font-weight:900; }
        QLabel#dropSummaryCaption { color:#A49BB5; font-size:10px; font-weight:700; }
        QLabel#dropSummaryUpdated { color:#BEB5CF; font-size:10px; font-weight:650; }
        QLabel#campaignGame { color:#B79BEB; font-size:9px; font-weight:900; letter-spacing:1px; }
        QLabel#watchDropBadge { color:#D9C6FF; background:#34244D; border:1px solid #574173; border-radius:6px; padding:4px 6px; font-size:8px; font-weight:900; }
        QFrame#dropRewardRow { background:#171622; border:1px solid #302B40; border-radius:9px; }
        QLabel#dropProgressBadge { color:#D7BFFF; background:#302344; border-radius:5px; padding:3px 5px; font-size:8px; font-weight:800; }
        QLabel#dropReceivedBadge { color:#82D8B3; background:#1D352D; border-radius:5px; padding:3px 5px; font-size:8px; font-weight:800; }
        QLabel#dropPercent { color:#C7A9FF; font-size:9px; font-weight:900; }
        QLabel#dropStreamerCount { color:#D4BCFF; background:#302345; border:1px solid #49345F; border-radius:6px; font-size:9px; font-weight:900; padding:0; }
        QPushButton#dropAddButton { background:#211E2C; border:1px solid #383247; color:#D2CBE0; padding:4px 8px; border-radius:6px; font-size:10px; font-weight:700; }
        QPushButton#dropAddButton:hover { background:#2B263B; border-color:#7656A2; }
        QPushButton#dropAddButton:disabled { background:#181720; border-color:#282632; color:#696575; }
        QPushButton#dropsFocusButton { background:#282039; border:1px solid #5C4380; color:#D8C1FF; padding:4px 7px; border-radius:6px; font-size:8px; font-weight:800; }
        QPushButton#dropsFocusButton:hover { background:#38274F; border-color:#9667D7; }
        QPushButton#dropsFocusActiveButton { background:#1D352D; border:1px solid #43866A; color:#9AE5C2; padding:4px 7px; border-radius:6px; font-size:8px; font-weight:900; }
        QPushButton#dropsFocusActiveButton:hover { background:#284637; border-color:#67B18D; }
        QFrame#dropsFocusBanner { background:#211B31; border:1px solid #6C4B9D; border-radius:9px; }
        QLabel#dropsFocusCaption { color:#CDB0FF; font-size:8px; font-weight:900; }
        QLabel#dropsFocusText { color:#EEE6FF; font-size:10px; font-weight:700; }
        QPushButton#dropsFocusClearButton { background:#302345; border:1px solid #7655A5; color:#E1CFFF; padding:4px 9px; border-radius:6px; font-size:9px; font-weight:800; }
        QPushButton#dropsFocusClearButton:hover { background:#3C2A55; border-color:#A278E3; }
        QProgressBar#dropProgressBar { background:#282238; border:0; border-radius:3px; }
        QProgressBar#dropProgressBar::chunk { background:#9660F2; border-radius:3px; }
        QPushButton#campaignStreamerToggle { background:#211C2D; border:1px solid #39304C; border-radius:7px; color:#CFC3E4; padding:7px 8px; text-align:left; font-size:9px; font-weight:700; }
        QPushButton#campaignStreamerToggle:hover, QPushButton#campaignStreamerToggle:checked { background:#312342; border-color:#674B8A; color:#F0E6FF; }
        QFrame#campaignStreamers { background:transparent; border:0; }
        QLabel#slotCaption { font-size:8px; font-weight:900; color:#AA89FF; }
        QLabel#slotName { font-size:11px; font-weight:800; color:#F7F4FF; }
        QLabel#slotBalance { color:#BDB5CC; font-size:9px; }
        QPushButton#primaryButton { background:#8748E8; border:1px solid #9D69F4; color:white; padding:6px 11px; border-radius:7px; font-size:10px; font-weight:800; }
        QPushButton#primaryButton:hover { background:#9B5BFA; }
        QPushButton#primaryButton:disabled { background:#393044; color:#777181; border-color:#393044; }
        QPushButton#softButton, QPushButton#secondaryButton { background:#211E2C; border:1px solid #383247; color:#D2CBE0; padding:6px 10px; border-radius:7px; font-size:10px; font-weight:700; }
        QPushButton#softButton:hover, QPushButton#secondaryButton:hover { background:#2B263B; border-color:#5B477D; }
        QPushButton#smallDanger { color:#A9A2B4; background:transparent; border:0; border-radius:6px; font-size:17px; }
        QPushButton#smallDanger:hover { color:#FF8593; background:#38212B; }
        QPushButton#dangerButton { background:#3A202B; border:1px solid #673343; color:#FF9BA7; padding:6px 10px; border-radius:7px; font-size:10px; }
        QPushButton:focus { outline:none; border:none; }
        QLineEdit, QTextEdit, QComboBox { background:#11111A; border:1px solid #343143; border-radius:7px; padding:6px 8px; color:#F4F1F9; selection-background-color:#7142B7; font-size:11px; }
        QComboBox#languageCombo { color:#E9E0F7; padding:4px 20px 4px 8px; font-size:10px; font-weight:900; }
        QComboBox#languageCombo::drop-down { width:18px; }
        QFrame#firstRunOverlay { background:rgba(8,8,14,248); border:0; }
        QFrame#firstRunCard { background:qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 #211B31,stop:1 #151420); border:1px solid #6D4B9D; border-radius:18px; }
        QLabel#firstRunTitle { color:#F7F2FF; font-size:21px; font-weight:900; }
        QLabel#firstRunDescription { color:#C2B9D1; font-size:12px; }
        QLabel#firstRunStatus { color:#A79DB7; font-size:10px; }
        QComboBox#welcomeLanguage { min-height:32px; }
        QFrame#tutorialCard { background:qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 #241B35,stop:1 #15131F); border:1px solid #9467D4; border-radius:14px; }
        QLabel#tutorialEyebrow { color:#B992FF; font-size:9px; font-weight:900; letter-spacing:1px; }
        QLabel#tutorialProgress { color:#A99EB9; font-size:10px; font-weight:800; }
        QLabel#tutorialTitle { color:#F8F3FF; font-size:17px; font-weight:900; }
        QLabel#tutorialDescription { color:#C9C1D5; font-size:11px; }
        QWidget#tutorialOverlay { background:transparent; }
        QLineEdit:focus, QTextEdit:focus, QComboBox:focus { border-color:#8750D9; background:#171522; }
        QComboBox { padding-right:24px; }
        QComboBox::drop-down { subcontrol-origin:padding; subcontrol-position:top right; width:22px; border:0; border-left:1px solid #302B40; }
        QComboBox::down-arrow { image: url("@COMBO_ARROW@"); width:10px; height:10px; }
        QComboBox QAbstractItemView { background:#181722; border:1px solid #383247; selection-background-color:#403058; color:#F5F2FC; outline:0; padding:4px; }
        QAbstractScrollArea, QAbstractScrollArea::viewport, QScrollArea, QScrollArea > QWidget, QScrollArea > QWidget > QWidget, QScrollArea QWidget#scrollContent { background-color:#0C0C15; border:0; }
        QScrollBar:vertical { background:transparent; width:6px; margin:1px 0; border:0; }
        QScrollBar::handle:vertical { background:#2A2A36; border-radius:3px; min-height:24px; }
        QScrollBar::handle:vertical:hover { background:#3E3E4E; }
        QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height:0; border:0; }
        QScrollBar:horizontal { background:transparent; height:6px; margin:0 1px; border:0; }
        QScrollBar::handle:horizontal { background:#2A2A36; border-radius:3px; min-width:24px; }
        QScrollBar::handle:horizontal:hover { background:#3E3E4E; }
        QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal { width:0; border:0; }
        QScrollBar::up-arrow:vertical, QScrollBar::down-arrow:vertical, QScrollBar::left-arrow:horizontal, QScrollBar::right-arrow:horizontal { width:0; height:0; }
        QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical, QScrollBar::add-page:horizontal, QScrollBar::sub-page:horizontal { background:transparent; }
        QSlider#uiSoundVolume { background:transparent; min-height:22px; }
        QSlider#uiSoundVolume::groove:horizontal { height:6px; background:#282436; border:1px solid #393249; border-radius:4px; }
        QSlider#uiSoundVolume::sub-page:horizontal { background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 #7040C0,stop:1 #B17BFF); border-radius:3px; }
        QSlider#uiSoundVolume::add-page:horizontal { background:#211F2D; border-radius:3px; }
        QSlider#uiSoundVolume::handle:horizontal { background:#F4EDFF; border:2px solid #A76BFF; width:13px; height:13px; margin:-5px 0; border-radius:8px; }
        QSlider#uiSoundVolume::handle:horizontal:hover { background:#FFFFFF; border-color:#C49AFF; }
        QSlider#uiSoundVolume::handle:horizontal:pressed { background:#DCC4FF; border-color:#8C50E8; }
        QSlider#uiSoundVolume:disabled::handle:horizontal { background:#6D6878; border-color:#464151; }
        QPushButton#dropsFilter { background:#171720; border:1px solid #302D3A; color:#AFAABD; padding:6px 8px; border-radius:7px; font-size:10px; font-weight:700; }
        QPushButton#dropsFilter:hover { background:#211D2D; border-color:#514064; color:#E6D9FF; }
        QPushButton#dropsFilter:checked { background:#302345; border-color:#7655A5; color:#E1D0FF; }
        QLabel#eventRow { color:#C2BCCD; padding:5px 0; border-bottom:1px solid #262331; font-size:10px; }
        QLabel#eventSuccess { color:#6FD7AE; padding:5px 0; border-bottom:1px solid #262331; font-size:10px; }
        QLabel#eventWarning { color:#F2C56E; padding:5px 0; border-bottom:1px solid #262331; font-size:10px; }
        QLabel#eventError { color:#FF8294; padding:5px 0; border-bottom:1px solid #262331; font-size:10px; }
        QLabel#eventReward { color:#C6A6FF; padding:5px 0; border-bottom:1px solid #262331; font-size:10px; }
        QLabel#rewardTitle, QLabel#streamerName { font-size:11px; font-weight:750; color:#F1EDF8; }
        QLabel#rewardCurrencyIcon { background:transparent; border:0; color:#D8C7F6; }
        QLabel#rewardAmount { color:#F6F2FF; font-size:12px; font-weight:800; }
        QLabel#followerMeta { color:#9E96B0; font-size:9px; }
        QLabel#statusHint { color:#AAA4B8; font-size:10px; }
        QTextEdit#logOutput { background:#0A0A10; border:1px solid #292737; border-radius:9px; color:#C7C1D1; font-family:Consolas; font-size:10px; padding:7px; }
        """.replace("@COMBO_ARROW@", combo_arrow)

    def _page(self, title, subtitle):
        page = QWidget()
        page.setObjectName("pageContent")
        page_layout = QVBoxLayout(page)
        page_layout.setContentsMargins(18, 15, 18, 14)
        page_layout.setSpacing(9)
        header = QVBoxLayout()
        header.setSpacing(3)
        label = QLabel(title)
        label.setObjectName("pageTitle")
        header.addWidget(label)
        sub = QLabel(subtitle)
        sub.setObjectName("pageSubtitle")
        sub.setWordWrap(True)
        header.addWidget(sub)
        page_layout.addLayout(header)
        scroll = QScrollArea()
        scroll.setObjectName("pageScroll")
        scroll.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll_content = QWidget()
        scroll_content.setObjectName("scrollContent")
        scroll_content.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        scroll_layout = QVBoxLayout(scroll_content)
        scroll_layout.setContentsMargins(0, 3, 7, 7)
        scroll_layout.setSpacing(10)
        scroll.setWidget(scroll_content)
        page_layout.addWidget(scroll, 1)
        if title == "Инвентарь Drops":
            self.drops_scroll = scroll
        elif title == "Настройки":
            self.settings_scroll = scroll
        elif title == "Настройки прогнозов":
            self.bets_scroll = scroll
        elif title == "Фолловеры":
            self.followers_scroll = scroll
        self.stack.addWidget(page)
        return scroll_layout

    def _build_channels_page(self):
        page = QWidget()
        page.setObjectName("pageContent")
        page.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        page.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        layout = QVBoxLayout(page)
        layout.setContentsMargins(18, 14, 18, 12)
        layout.setSpacing(7)
        header = QVBoxLayout()
        header.setSpacing(2)
        title = QLabel("Каналы")
        title.setObjectName("pageTitle")
        header.addWidget(title)
        subtitle = QLabel(translate_text("Twitch: официальный фарм. Kick: отдельный фармер через веб-плеер. Обе платформы запускаются вместе."))
        subtitle.setObjectName("pageSubtitle")
        subtitle.setWordWrap(True)
        header.addWidget(subtitle)
        layout.addLayout(header)

        top = QHBoxLayout()
        self.farm_status = QLabel()
        self.farm_status.hide()
        self.session_label = QLabel()
        self.session_label.hide()
        top.addStretch()
        self.add_channel_button = QPushButton("Добавить канал")
        self.add_channel_button.setSvgIcon("plus", 15)
        self.add_channel_button.setObjectName("secondaryButton")
        self.add_channel_button.clicked.connect(self._add_channels)
        top.addWidget(self.add_channel_button)
        self.farm_button = QPushButton("Запустить фарм")
        self.farm_button.setSvgIcon("play", 15)
        self.farm_button.setObjectName("primaryButton")
        self.farm_button.clicked.connect(self._toggle_farm)
        top.addWidget(self.farm_button)
        layout.addLayout(top)

        self.active_panel = QFrame()
        self.active_panel.setObjectName("panel")
        panel_layout = QVBoxLayout(self.active_panel)
        panel_layout.setContentsMargins(12, 9, 12, 9)
        panel_layout.setSpacing(5)
        heading_row = QHBoxLayout()
        heading_row.setSpacing(10)
        heading = QLabel("АКТИВНЫЙ ФАРМ СЕЙЧАС")
        heading.setObjectName("sectionEyebrow")
        heading_row.addWidget(heading)
        heading_row.addStretch(1)
        self.active_rotation_label = QLabel("")
        self.active_rotation_label.setObjectName("rotationTimer")
        self.active_rotation_label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.active_rotation_label.hide()
        heading_row.addWidget(self.active_rotation_label)
        panel_layout.addLayout(heading_row)
        slots = QHBoxLayout()
        slots.setSpacing(8)
        self.slot_layout = slots
        self.slot_cards = []
        for number in (1, 2):
            card = ActiveSlotCard(number, "", {}, 0, self.image_cache)
            self.slot_cards.append(card)
            slots.addWidget(card, 1)
        panel_layout.addLayout(slots)
        self.active_panel.setMaximumHeight(0)
        self.active_panel.setVisible(False)
        self.active_animation = QPropertyAnimation(self.active_panel, b"maximumHeight", self)
        self.active_animation.setDuration(260)
        self.active_animation.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.active_animation.finished.connect(self._active_panel_animation_finished)
        layout.addWidget(self.active_panel)

        self.kick_active_panel = QFrame()
        self.kick_active_panel.setObjectName("panel")
        kick_panel_layout = QVBoxLayout(self.kick_active_panel)
        kick_panel_layout.setContentsMargins(12, 9, 12, 9)
        kick_panel_layout.setSpacing(5)
        kick_heading = QHBoxLayout()
        kick_title = QLabel("АКТИВНЫЙ ФАРМ KICK")
        kick_title.setObjectName("sectionEyebrow")
        kick_heading.addWidget(kick_title)
        kick_heading.addStretch(1)
        self.kick_active_status = QLabel("ОЖИДАНИЕ ЭФИРОВ KICK")
        self.kick_active_status.setObjectName("rotationTimer")
        self.kick_active_status.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        kick_heading.addWidget(self.kick_active_status)
        kick_panel_layout.addLayout(kick_heading)
        self.kick_slot_layout = QHBoxLayout()
        self.kick_slot_layout.setSpacing(8)
        self.kick_slot_cards = []
        for number in (1, 2):
            card = ActiveSlotCard(number, "", {}, 0, self.image_cache, currency_name="баллов Kick")
            self.kick_slot_cards.append(card)
            self.kick_slot_layout.addWidget(card, 1)
        kick_panel_layout.addLayout(self.kick_slot_layout)
        self.kick_active_panel.setVisible(False)
        self._last_kick_slot_signature = None
        layout.addWidget(self.kick_active_panel)

        row = QHBoxLayout()
        channel_heading = QLabel("Список каналов")
        channel_heading.setObjectName("sectionTitle")
        row.addWidget(channel_heading)
        row.addStretch()
        self.selection_hint = QLabel("Выбери две карточки по очереди, чтобы поменять их местами.")
        self.selection_hint.setObjectName("smallMuted")
        row.addWidget(self.selection_hint)
        layout.addLayout(row)

        self.channels_grid = QGridLayout()
        self.channels_grid.setContentsMargins(0, 0, 0, 0)
        self.channels_grid.setHorizontalSpacing(12)
        self.channels_grid.setVerticalSpacing(12)
        self.channels_grid.setAlignment(Qt.AlignmentFlag.AlignTop)
        for column in range(10):
            self.channels_grid.setColumnStretch(column, 1 if column < 6 else 0)
        self._channel_columns = 0
        self._channel_row_count = 0
        self.channels_wrap = QWidget()
        self.channels_wrap.setObjectName("scrollContent")
        self.channels_wrap.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)
        self.channels_wrap.setLayout(self.channels_grid)
        self.channels_scroll = QScrollArea()
        self.channels_scroll.setObjectName("channelsScroll")
        self.channels_scroll.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.channels_scroll.setWidgetResizable(True)
        self.channels_scroll.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.channels_scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.channels_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.channels_scroll.setWidget(self.channels_wrap)
        layout.addWidget(self.channels_scroll, 1)

        feeds = QHBoxLayout()
        feeds.setContentsMargins(0, 0, 0, 0)
        feeds.setSpacing(10)
        self.rewards_feed = self._feed_panel("Последние награды")
        self.events_feed = self._feed_panel("События")
        feeds.addWidget(self.rewards_feed, 1)
        feeds.addWidget(self.events_feed, 1)
        feeds_row = QWidget()
        feeds_row.setLayout(feeds)
        feeds_row.setFixedHeight(135)
        layout.addWidget(feeds_row)
        self.stack.addWidget(page)


    def _feed_panel(self, title):
        frame = QFrame()
        frame.setObjectName("feedCard")
        box = QVBoxLayout(frame)
        box.setContentsMargins(10, 8, 10, 7)
        box.setSpacing(5)
        heading = QLabel(title)
        heading.setObjectName("sectionTitle")
        box.addWidget(heading)
        scroll = QScrollArea()
        scroll.setObjectName("feedScroll")
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        content = QWidget()
        content.setObjectName("feedContent")
        content.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        frame.feed_layout = QVBoxLayout(content)
        frame.feed_layout.setContentsMargins(10 if title == "Последние награды" else 0, 0, 4, 0)
        frame.feed_layout.setSpacing(6)
        scroll.setWidget(content)
        box.addWidget(scroll, 1)
        frame.feed_scroll = scroll
        return frame

    def _build_drops_page(self):
        layout = self._page("Инвентарь Drops", "Кампании Twitch и Kick с наградами за просмотр. Источник каждой кампании помечен отдельно.")

        self.drops_summary = QFrame()
        self.drops_summary.setObjectName("dropsSummary")
        summary_row = QHBoxLayout(self.drops_summary)
        summary_row.setContentsMargins(16, 11, 16, 11)
        summary_row.setSpacing(20)

        active_box = QVBoxLayout()
        active_box.setSpacing(1)
        self.drops_active_value = QLabel("0")
        self.drops_active_value.setObjectName("dropSummaryValue")
        active_box.addWidget(self.drops_active_value)
        active_caption = QLabel("АКТИВНЫЕ КАМПАНИИ")
        active_caption.setObjectName("dropSummaryCaption")
        active_box.addWidget(active_caption)
        summary_row.addLayout(active_box)

        rewards_box = QVBoxLayout()
        rewards_box.setSpacing(1)
        self.drops_progress_value = QLabel("0")
        self.drops_progress_value.setObjectName("dropSummaryValue")
        rewards_box.addWidget(self.drops_progress_value)
        rewards_caption = QLabel("НАГРАД В ПРОГРЕССЕ")
        rewards_caption.setObjectName("dropSummaryCaption")
        rewards_box.addWidget(rewards_caption)
        summary_row.addLayout(rewards_box)
        summary_row.addStretch(1)

        updated_box = QVBoxLayout()
        updated_box.setSpacing(2)
        updated_caption = QLabel("ПОСЛЕДНЕЕ ОБНОВЛЕНИЕ")
        updated_caption.setObjectName("dropSummaryCaption")
        updated_box.addWidget(updated_caption, 0, Qt.AlignmentFlag.AlignRight)
        self.drops_updated_label = QLabel("Ещё не обновлялось")
        self.drops_updated_label.setObjectName("dropSummaryUpdated")
        updated_box.addWidget(self.drops_updated_label, 0, Qt.AlignmentFlag.AlignRight)
        summary_row.addLayout(updated_box)
        layout.addWidget(self.drops_summary)

        self.drops_focus_banner = QFrame()
        self.drops_focus_banner.setObjectName("dropsFocusBanner")
        self.drops_focus_banner.setVisible(False)
        focus_banner_row = QHBoxLayout(self.drops_focus_banner)
        focus_banner_row.setContentsMargins(12, 8, 12, 8)
        focus_banner_row.setSpacing(8)
        self.drops_focus_caption = QLabel("ЦЕЛЕВОЙ ФАРМ")
        self.drops_focus_caption.setObjectName("dropsFocusCaption")
        focus_banner_row.addWidget(self.drops_focus_caption)
        self.drops_focus_text = QLabel("")
        self.drops_focus_text.setObjectName("dropsFocusText")
        self.drops_focus_text.setWordWrap(False)
        focus_banner_row.addWidget(self.drops_focus_text, 1)
        self.drops_focus_clear = QPushButton("Снять фокус")
        self.drops_focus_clear.setObjectName("dropsFocusClearButton")
        self.drops_focus_clear.setFixedHeight(25)
        self.drops_focus_clear.clicked.connect(lambda: self._call("clear_drops_campaign_focus", message="Фокус кампании снят."))
        focus_banner_row.addWidget(self.drops_focus_clear)
        layout.addWidget(self.drops_focus_banner)

        row = QHBoxLayout()
        self.drops_filter_index = 1
        self.drops_filter_group = QButtonGroup(self)
        self.drops_filter_group.setExclusive(True)
        button = QPushButton("Активные Drops")
        button.setSvgIcon("inventory", 14)
        button.setObjectName("dropsFilter")
        button.setCheckable(True)
        button.setChecked(True)
        self.drops_filter_group.addButton(button, 1)
        row.addWidget(button)
        self.drops_filter_group.idClicked.connect(self._set_drops_filter)
        row.addStretch()
        refresh = QPushButton("Обновить кампании")
        refresh.setSvgIcon("refresh", 15)
        refresh.setObjectName("primaryButton")
        refresh.clicked.connect(lambda: self._call("refresh_drops_inventory", True, message="Обновление кампаний Twitch и Kick запущено."))
        row.addWidget(refresh)
        layout.addLayout(row)

        self.drops_status = QLabel("Подключи Twitch или Kick и нажми «Обновить кампании».")
        self.drops_status.setObjectName("statusHint")
        layout.addWidget(self.drops_status)
        self.drops_cards_area = QWidget()
        self.drops_cards_area.setObjectName("dropsCardsArea")
        self.drops_cards_area.setMinimumHeight(84)
        self.drops_cards_area.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)
        self.drops_grid = QGridLayout(self.drops_cards_area)
        self.drops_grid.setContentsMargins(0, 0, 0, 0)
        self.drops_grid.setHorizontalSpacing(12)
        self.drops_grid.setVerticalSpacing(12)
        self.drops_grid.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
        self.drops_card_columns = []
        self.drops_card_column_widgets = []
        self.drops_card_widgets = []
        self._drops_card_width = 0
        self._drops_layout_capacity = 0
        self._drops_reflow_pending = False
        self._drops_reflow_running = False
        self.drops_list = self.drops_grid
        layout.addWidget(self.drops_cards_area)
        layout.addStretch()


    def _build_followers_page(self):
        layout = self._page("Фолловеры", "Подписки Twitch и Kick. Платформа каждого канала отмечена отдельным значком.")
        row = QHBoxLayout()
        refresh = QPushButton("Обновить")
        refresh.setSvgIcon("refresh", 15)
        refresh.setObjectName("primaryButton")
        refresh.clicked.connect(lambda: self._call("refresh_followed_channels", True, message="Загрузка списка подписок запущена."))
        row.addWidget(refresh)
        self.followed_input = QLineEdit()
        self.followed_input.setPlaceholderText("Логин Twitch или Kick")
        row.addWidget(self.followed_input, 1)
        add = QPushButton("Добавить")
        add.setSvgIcon("plus", 15)
        add.setObjectName("secondaryButton")
        add.clicked.connect(self._add_followed)
        row.addWidget(add)
        layout.addLayout(row)
        self.followers_status = QLabel("Список ещё не загружен.")
        self.followers_status.setObjectName("statusHint")
        layout.addWidget(self.followers_status)
        self.followers_wrap = QWidget()
        self.followers_wrap.setObjectName("followersVirtualContent")
        self.followers_wrap.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.followers_outer = QVBoxLayout(self.followers_wrap)
        self.followers_outer.setContentsMargins(0, 0, 0, 0)
        self.followers_outer.setSpacing(0)
        self.followers_top_spacer = QWidget()
        self.followers_top_spacer.setFixedHeight(0)
        self.followers_outer.addWidget(self.followers_top_spacer)
        self.followers_grid_host = QWidget()
        self.followers_grid_host.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.followers_grid = QGridLayout(self.followers_grid_host)
        self.followers_grid.setContentsMargins(0, 0, 0, 0)
        self.followers_grid.setHorizontalSpacing(10)
        self.followers_grid.setVerticalSpacing(10)
        for column in range(3):
            self.followers_grid.setColumnStretch(column, 1)
        self.followers_outer.addWidget(self.followers_grid_host)
        self.followers_empty_label = QLabel("Подписок не найдено. Подключи Twitch или Kick и обнови список.")
        self.followers_empty_label.setObjectName("mutedText")
        self.followers_empty_label.hide()
        self.followers_outer.addWidget(self.followers_empty_label)
        self.followers_bottom_spacer = QWidget()
        self.followers_bottom_spacer.setFixedHeight(0)
        self.followers_outer.addWidget(self.followers_bottom_spacer)
        layout.addWidget(self.followers_wrap)
        layout.addStretch()
        self.followers_scroll.verticalScrollBar().valueChanged.connect(self._schedule_followers_render)

    def _build_settings_page(self):
        layout = self._page("Настройки", "Аккаунты Twitch и Kick, поведение фарма и обслуживание приложения.")
        grid_wrap = QWidget()
        columns = QHBoxLayout(grid_wrap)
        columns.setContentsMargins(0, 0, 0, 0)
        columns.setSpacing(10)
        left_column_widget = QWidget()
        left_column = QVBoxLayout(left_column_widget)
        left_column.setContentsMargins(0, 0, 0, 0)
        left_column.setSpacing(10)
        left_column.setAlignment(Qt.AlignmentFlag.AlignTop)
        right_column_widget = QWidget()
        right_column = QVBoxLayout(right_column_widget)
        right_column.setContentsMargins(0, 0, 0, 0)
        right_column.setSpacing(10)
        right_column.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.settings_left_column_widget = left_column_widget
        self.settings_right_column_widget = right_column_widget
        columns.addWidget(left_column_widget, 1)
        columns.addWidget(right_column_widget, 1)
        account = self._setting_panel("АККАУНТ TWITCH", "Подключение и сохранённая сессия.")
        identity_row = QHBoxLayout()
        identity_row.setSpacing(10)
        self.account_avatar = QLabel("T")
        self.account_avatar.setObjectName("accountAvatarLarge")
        self.account_avatar.setFixedSize(52, 52)
        self.account_avatar.setAlignment(Qt.AlignmentFlag.AlignCenter)
        identity_row.addWidget(self.account_avatar)
        identity_text = QVBoxLayout()
        identity_text.setSpacing(3)
        self.account_display_name = QLabel("Аккаунт не подключён")
        self.account_display_name.setObjectName("sectionTitle")
        identity_text.addWidget(self.account_display_name)
        self.account_status = QLabel("АККАУНТ НЕ ПОДКЛЮЧЁН")
        self.account_status.setObjectName("statusHint")
        identity_text.addWidget(self.account_status)
        identity_row.addLayout(identity_text, 1)
        account.layout().addLayout(identity_row)
        account_row = QHBoxLayout()
        self.username_input = QLineEdit()
        self.username_input.setPlaceholderText("Логин Twitch")
        account_row.addWidget(self.username_input, 1)
        self.login_button = QPushButton("Подключить")
        self.login_button.setSvgIcon("login", 15)
        self.login_button.setObjectName("primaryButton")
        self.login_button.clicked.connect(self._login)
        account_row.addWidget(self.login_button)
        account.layout().addLayout(account_row)
        account_actions = QHBoxLayout()
        self.logout_button = QPushButton("Выйти")
        self.logout_button.setSvgIcon("logout", 15)
        self.logout_button.setObjectName("secondaryButton")
        self.logout_button.clicked.connect(lambda: self._call("logout", message="Сессия Twitch завершена."))
        account_actions.addWidget(self.logout_button)
        open_folder = QPushButton("Папка с данными")
        open_folder.setSvgIcon("folder", 15)
        open_folder.setObjectName("secondaryButton")
        open_folder.clicked.connect(lambda: self._call("open_app_folder", message="Папка данных открыта."))
        account_actions.addWidget(open_folder)
        account.layout().addLayout(account_actions)
        kick_heading = QLabel(translate_text("АККАУНТ KICK"))
        kick_heading.setObjectName("sectionEyebrow")
        account.layout().addWidget(kick_heading)
        kick_identity = QHBoxLayout()
        kick_identity.setSpacing(9)
        self.kick_account_avatar = QLabel("K")
        self.kick_account_avatar.setObjectName("accountAvatar")
        self.kick_account_avatar.setFixedSize(44, 44)
        self.kick_account_avatar.setAlignment(Qt.AlignmentFlag.AlignCenter)
        kick_identity.addWidget(self.kick_account_avatar)
        kick_identity_text = QVBoxLayout()
        kick_identity_text.setSpacing(3)
        self.kick_account_name = QLabel("Аккаунт Kick не подключён")
        self.kick_account_name.setObjectName("sectionTitle")
        kick_identity_text.addWidget(self.kick_account_name)
        self.kick_account_status = QLabel(translate_text("KICK НЕ ПОДКЛЮЧЁН"))
        self.kick_account_status.setObjectName("statusHint")
        kick_identity_text.addWidget(self.kick_account_status)
        kick_identity.addLayout(kick_identity_text, 1)
        account.layout().addLayout(kick_identity)
        self.kick_account_error = QLabel("")
        self.kick_account_error.setObjectName("mutedText")
        self.kick_account_error.setWordWrap(True)
        account.layout().addWidget(self.kick_account_error)
        kick_auth_help = QLabel(translate_text("Нажми «Подключить Kick» и отсканируй QR-код камерой телефона. Официальное приложение Kick откроется для подтверждения входа."))
        kick_auth_help.setObjectName("smallMuted")
        kick_auth_help.setWordWrap(True)
        account.layout().addWidget(kick_auth_help)
        kick_warning = QLabel(translate_text("Kick-фарм использует внутренний WebSocket веб-плеера, а не официальный API. Это экспериментальная функция: Kick может изменить её или ограничить аккаунт."))
        kick_warning.setObjectName("mutedText")
        kick_warning.setWordWrap(True)
        account.layout().addWidget(kick_warning)
        kick_actions = QHBoxLayout()
        self.kick_login_button = QPushButton(translate_text("Подключить Kick"))
        self.kick_login_button.setObjectName("primaryButton")
        self.kick_login_button.clicked.connect(self._login_kick)
        kick_actions.addWidget(self.kick_login_button)
        self.kick_logout_button = QPushButton(translate_text("Отключить"))
        self.kick_logout_button.setObjectName("secondaryButton")
        self.kick_logout_button.clicked.connect(self._logout_kick)
        kick_actions.addWidget(self.kick_logout_button)
        account.layout().addLayout(kick_actions)
        self.account_settings_panel = account
        left_column.addWidget(account, 0, Qt.AlignmentFlag.AlignTop)
        updater = self._setting_panel("ОБНОВЛЕНИЕ", "Проверка GitHub Releases и установка новой версии.")
        self.update_version = QLabel("Текущая версия: v" + APP_VERSION)
        self.update_version.setObjectName("statusHint")
        updater.layout().addWidget(self.update_version)
        self.update_status = QLabel("Проверить наличие новой версии.")
        self.update_status.setObjectName("mutedText")
        self.update_status.setWordWrap(True)
        updater.layout().addWidget(self.update_status)
        update_actions = QHBoxLayout()
        self.update_check_button = QPushButton("Проверить")
        self.update_check_button.setSvgIcon("refresh", 15)
        self.update_check_button.setObjectName("primaryButton")
        self.update_check_button.clicked.connect(lambda: self._call("check_for_updates", message="Проверка GitHub Releases запущена."))
        update_actions.addWidget(self.update_check_button)
        self.update_download_button = QPushButton("Установить")
        self.update_download_button.setSvgIcon("download", 15)
        self.update_download_button.setObjectName("primaryButton")
        self.update_download_button.setVisible(False)
        self.update_download_button.clicked.connect(self._download_update)
        update_actions.addWidget(self.update_download_button)
        updater.layout().addLayout(update_actions)
        self.update_progress = QProgressBar()
        self.update_progress.setRange(0, 100)
        self.update_progress.setValue(0)
        self.update_progress.setTextVisible(False)
        self.update_progress.setVisible(False)
        updater.layout().addWidget(self.update_progress)
        self.update_speed = QLabel("")
        self.update_speed.setObjectName("smallMuted")
        updater.layout().addWidget(self.update_speed)
        right_column.addWidget(updater, 0, Qt.AlignmentFlag.AlignTop)
        self.settings_update_panel = updater
        options = self._setting_panel("ДЕЙСТВИЯ ФАРМА", "Включи только нужные автоматические действия.")
        self.farm_actions_panel = options
        self.option_checks = {}
        checks_grid = QGridLayout()
        checks_grid.setHorizontalSpacing(12)
        checks_grid.setVerticalSpacing(2)
        for index, (key, title) in enumerate(OPTION_NAMES):
            check = SwitchCheckBox(title)
            check.setObjectName("optionCheck")
            self.option_checks[key] = check
            check.toggled.connect(lambda value, target=check: target.setProperty("dirty", True))
            checks_grid.addWidget(check, index // 2, index % 2)
        options.layout().addLayout(checks_grid)
        left_column.addWidget(options, 0, Qt.AlignmentFlag.AlignTop)
        app_settings = self._setting_panel("ПРИЛОЖЕНИЕ", "Поведение окна и локальный кэш.")
        self.application_settings_panel = app_settings
        language_row = QHBoxLayout()
        language_label = QLabel("Язык интерфейса")
        language_label.setObjectName("statusHint")
        language_row.addWidget(language_label, 1)
        self.settings_language_combo = QComboBox()
        self.settings_language_combo.addItem("Русский", "ru")
        self.settings_language_combo.addItem("English", "en")
        self.settings_language_combo.currentIndexChanged.connect(lambda index: self._change_language(str(self.settings_language_combo.itemData(index) or "ru")))
        self.settings_language_combo.setMinimumWidth(110)
        language_row.addWidget(self.settings_language_combo)
        app_settings.layout().addLayout(language_row)
        self.ui_sounds_check = SwitchCheckBox("Звуки интерфейса")
        self.ui_sounds_check.setChecked(self.ui_sounds_enabled)
        self.ui_sounds_check.toggled.connect(self._set_ui_sounds_enabled)
        app_settings.layout().addWidget(self.ui_sounds_check)
        sound_volume_row = QHBoxLayout()
        sound_volume_label = QLabel("Громкость звуков")
        sound_volume_label.setObjectName("statusHint")
        sound_volume_row.addWidget(sound_volume_label, 1)
        self.ui_sound_volume_slider = QSlider(Qt.Orientation.Horizontal)
        self.ui_sound_volume_slider.setObjectName("uiSoundVolume")
        self.ui_sound_volume_slider.setRange(0, 100)
        self.ui_sound_volume_slider.setFixedWidth(165)
        self.ui_sound_volume_slider.setValue(self.ui_sound_volume)
        self.ui_sound_volume_slider.setToolTip("Громкость звуков интерфейса")
        self.ui_sound_volume_slider.valueChanged.connect(self._set_ui_sound_volume)
        sound_volume_row.addWidget(self.ui_sound_volume_slider)
        self.ui_sound_volume_label = QLabel(str(self.ui_sound_volume) + "%")
        self.ui_sound_volume_label.setObjectName("statusHint")
        self.ui_sound_volume_label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.ui_sound_volume_label.setFixedWidth(34)
        sound_volume_row.addWidget(self.ui_sound_volume_label)
        app_settings.layout().addLayout(sound_volume_row)
        self.app_setting_checks = {}
        app_labels = {
            "minimize_to_tray": "Сворачивать в трей",
            "auto_start_farm": "Запускать фарм автоматически"
        }
        app_grid = QGridLayout()
        app_grid.setHorizontalSpacing(10)
        for index, (key, default) in enumerate(DEFAULT_APP_SETTINGS.items()):
            check = SwitchCheckBox(translate_text(app_labels.get(key, key)))
            self.app_setting_checks[key] = check
            check.toggled.connect(lambda value, target=check: target.setProperty("dirty", True))
            app_grid.addWidget(check, index // 2, index % 2)
        app_settings.layout().addLayout(app_grid)
        cache_grid = QGridLayout()
        cache_grid.setHorizontalSpacing(6)
        clear_avatars = QPushButton("Кэш аватарок")
        clear_avatars.setSvgIcon("image", 15)
        clear_avatars.setObjectName("secondaryButton")
        clear_avatars.clicked.connect(lambda: self._clear_image_cache("clear_avatar_cache", "avatars"))
        cache_grid.addWidget(clear_avatars, 0, 0)
        clear_currency = QPushButton("Кэш валют")
        clear_currency.setSvgIcon("trash", 15, danger=True)
        clear_currency.setObjectName("secondaryButton")
        clear_currency.clicked.connect(lambda: self._clear_image_cache("clear_currency_cache", "currency"))
        cache_grid.addWidget(clear_currency, 0, 1)
        refresh_branding = QPushButton("Обновить валюты")
        refresh_branding.setSvgIcon("palette", 15)
        refresh_branding.setObjectName("secondaryButton")
        refresh_branding.clicked.connect(lambda: self._call("refresh_channel_points_branding", message="Обновление оформления запущено."))
        cache_grid.addWidget(refresh_branding, 1, 0, 1, 2)
        app_settings.layout().addLayout(cache_grid)
        right_column.addWidget(app_settings, 0, Qt.AlignmentFlag.AlignTop)
        left_column.addStretch(1)
        right_column.addStretch(1)
        layout.addWidget(grid_wrap)
        save = QPushButton("Сохранить настройки")
        save.setSvgIcon("save", 15)
        save.setObjectName("primaryButton")
        save.clicked.connect(self._save_settings)
        layout.addWidget(save)
        layout.addStretch()

    def _setting_panel(self, eyebrow, description):
        frame = QFrame()
        frame.setObjectName("settingCard")
        frame.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Maximum)
        box = QVBoxLayout(frame)
        box.setContentsMargins(12, 10, 12, 10)
        box.setSpacing(6)
        heading = QLabel(eyebrow)
        heading.setObjectName("sectionEyebrow")
        box.addWidget(heading)
        text = QLabel(description)
        text.setObjectName("mutedText")
        text.setWordWrap(True)
        if description:
            box.addWidget(text)
        return frame

    def _build_bets_page(self):
        layout = self._page("Настройки прогнозов", "Автоматическое размещение ставок и фильтры участников.")
        presets = self._setting_panel("ПРЕСЕТЫ", "")
        presets.layout().setContentsMargins(10, 6, 10, 6)
        presets.layout().setSpacing(3)
        presets.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        preset_row = QHBoxLayout()
        self.bet_preset = QComboBox()
        self.bet_preset.setEditable(False)
        self.bet_preset.setMaxVisibleItems(12)
        self.bet_preset.setMinimumHeight(30)
        self.bet_preset.setContextMenuPolicy(Qt.ContextMenuPolicy.NoContextMenu)
        self.bet_preset.addItem("Оптимальный")
        self.bet_preset.currentIndexChanged.connect(lambda index: self._select_bet_preset(self.bet_preset.currentText()))
        preset_row.addWidget(self.bet_preset, 1)
        self.bet_preset_name = QLineEdit()
        self.bet_preset_name.setPlaceholderText("Название пресета")
        preset_row.addWidget(self.bet_preset_name, 1)
        save_preset = QPushButton("Сохранить")
        save_preset.setSvgIcon("save", 14)
        save_preset.setObjectName("secondaryButton")
        save_preset.clicked.connect(self._save_bet_preset)
        preset_row.addWidget(save_preset)
        delete_preset = QPushButton("Удалить")
        delete_preset.setSvgIcon("trash", 14, danger=True)
        delete_preset.setObjectName("dangerButton")
        delete_preset.clicked.connect(self._delete_bet_preset)
        preset_row.addWidget(delete_preset)
        presets.layout().addLayout(preset_row)
        layout.addWidget(presets)
        grid_wrap = QWidget()
        grid = QGridLayout(grid_wrap)
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setHorizontalSpacing(10)
        grid.setVerticalSpacing(10)
        grid.setAlignment(Qt.AlignmentFlag.AlignTop)
        grid.setColumnStretch(0, 1)
        grid.setColumnStretch(1, 1)
        panel = self._setting_panel("СТРАТЕГИЯ И ЛИМИТЫ", "Основные параметры ставки.")
        self.bet_strategy_panel = panel
        self.bet_strategy = QComboBox()
        self.bet_strategy.setEditable(False)
        self.bet_strategy.setMaxVisibleItems(12)
        self.bet_strategy.setMinimumHeight(30)
        self.bet_strategy.setContextMenuPolicy(Qt.ContextMenuPolicy.NoContextMenu)
        self.bet_strategy.addItems(STRATEGIES)
        panel.layout().addWidget(QLabel("Стратегия"))
        panel.layout().addWidget(self.bet_strategy)
        values_grid = QGridLayout()
        values_grid.setHorizontalSpacing(8)
        values_grid.setVerticalSpacing(4)
        self.bet_percentage = QLineEdit()
        self.bet_gap = QLineEdit()
        self.bet_max = QLineEdit()
        self.bet_minimum = QLineEdit()
        self.bet_delay = QLineEdit()
        fields = (
            ("Процент баланса", self.bet_percentage),
            ("Разница процентов", self.bet_gap),
            ("Максимум баллов", self.bet_max),
            ("Минимум баллов", self.bet_minimum)
        )
        for index, (title, widget) in enumerate(fields):
            label = QLabel(title)
            label.setObjectName("smallMuted")
            values_grid.addWidget(label, (index // 2) * 2, index % 2)
            values_grid.addWidget(widget, (index // 2) * 2 + 1, index % 2)
        delay_label = QLabel("Задержка")
        delay_label.setObjectName("smallMuted")
        values_grid.addWidget(delay_label, 4, 0)
        values_grid.addWidget(self.bet_delay, 5, 0)
        self.bet_delay_mode = QComboBox()
        self.bet_delay_mode.addItems(["FROM_START", "FROM_END", "PERCENTAGE"])
        mode_label = QLabel("Отсчёт задержки")
        mode_label.setObjectName("smallMuted")
        values_grid.addWidget(mode_label, 4, 1)
        values_grid.addWidget(self.bet_delay_mode, 5, 1)
        panel.layout().addLayout(values_grid)
        self.bet_stealth = SwitchCheckBox("Скрытый режим")
        panel.layout().addWidget(self.bet_stealth)
        grid.addWidget(panel, 0, 0, Qt.AlignmentFlag.AlignTop)
        filters = self._setting_panel("ФИЛЬТР УЧАСТНИКОВ", "Ставка размещается только при совпадении условия.")
        self.bet_filter_panel = filters
        self.bet_filter_enabled = SwitchCheckBox("Включить фильтр")
        filters.layout().setAlignment(Qt.AlignmentFlag.AlignTop)
        filters.layout().addWidget(self.bet_filter_enabled)
        self.bet_filter_by = QComboBox()
        self.bet_filter_by.setEditable(False)
        self.bet_filter_by.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        self.bet_filter_by.setMaxVisibleItems(12)
        self.bet_filter_by.setMinimumHeight(30)
        self.bet_filter_by.setContextMenuPolicy(Qt.ContextMenuPolicy.NoContextMenu)
        self.bet_filter_by.addItems(FILTER_KEYS)
        self.bet_filter_condition = QComboBox()
        self.bet_filter_condition.setEditable(False)
        self.bet_filter_condition.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        self.bet_filter_condition.setMaxVisibleItems(8)
        self.bet_filter_condition.setMinimumHeight(30)
        self.bet_filter_condition.setContextMenuPolicy(Qt.ContextMenuPolicy.NoContextMenu)
        self.bet_filter_condition.addItems(["GT", "LT", "GTE", "LTE"])
        self.bet_filter_value = QLineEdit()
        self.bet_filter_value.setPlaceholderText("Значение")
        filter_fields = QGridLayout()
        filter_fields.setHorizontalSpacing(7)
        filter_fields.addWidget(QLabel("Показатель"), 0, 0, 1, 2)
        filter_fields.addWidget(self.bet_filter_by, 1, 0, 1, 2)
        filter_fields.addWidget(QLabel("Условие"), 2, 0)
        filter_fields.addWidget(QLabel("Значение"), 2, 1)
        filter_fields.addWidget(self.bet_filter_condition, 3, 0)
        filter_fields.addWidget(self.bet_filter_value, 3, 1)
        filters.layout().addLayout(filter_fields)
        grid.addWidget(filters, 0, 1, Qt.AlignmentFlag.AlignTop)
        self.bet_filter_by.setEnabled(False)
        self.bet_filter_condition.setEnabled(False)
        self.bet_filter_value.setEnabled(False)
        self.bet_filter_enabled.toggled.connect(self._set_bet_filter_enabled)
        tracked_widgets = [
            self.bet_strategy, self.bet_percentage, self.bet_gap, self.bet_max,
            self.bet_minimum, self.bet_delay, self.bet_delay_mode,
            self.bet_stealth, self.bet_filter_enabled, self.bet_filter_by,
            self.bet_filter_condition, self.bet_filter_value
        ]
        for widget in tracked_widgets:
            if isinstance(widget, QLineEdit):
                widget.textEdited.connect(lambda value, target=widget: target.setProperty("dirty", True))
            elif isinstance(widget, QComboBox):
                widget.currentTextChanged.connect(lambda value, target=widget: target.setProperty("dirty", True))
            else:
                widget.toggled.connect(lambda value, target=widget: target.setProperty("dirty", True))
        layout.addWidget(grid_wrap)
        save = QPushButton("Сохранить параметры прогнозов")
        save.setSvgIcon("save", 15)
        save.setObjectName("primaryButton")
        save.clicked.connect(self._save_bets)
        layout.addWidget(save)
        layout.addStretch()

    def _build_logs_page(self):
        layout = self._page("События и журнал", "Важные события и технический журнал фарма.")
        row = QHBoxLayout()
        self.log_search = QLineEdit()
        self.log_search.setPlaceholderText("Фильтр по тексту...")
        self.log_search.textChanged.connect(self._render_logs)
        row.addWidget(self.log_search, 1)
        self.log_level = QComboBox()
        self.log_level.addItems(["INFO / Важные", "Все уровни", "INFO", "WARNING", "ERROR", "DEBUG"])
        self.log_level.setCurrentIndex(0)
        self.log_level.currentIndexChanged.connect(self._render_logs)
        row.addWidget(self.log_level)
        clear = QPushButton("Очистить журнал")
        clear.setSvgIcon("trash", 15, danger=True)
        clear.setObjectName("secondaryButton")
        clear.clicked.connect(self._clear_logs)
        row.addWidget(clear)
        layout.addLayout(row)
        self.log_output = QTextEdit()
        self.log_output.setObjectName("logOutput")
        self.log_output.setReadOnly(True)
        layout.addWidget(self.log_output, 1)

    def _build_about_page(self):
        layout = self._page("О проекте", "Twitch Farming — приложение для сбора Channel Points и Drops.")
        panel = self._setting_panel("TWITCH FARMING", "Нативное приложение на PySide6-Essentials (Qt6).")
        version = QLabel("Версия v" + APP_VERSION)
        version.setObjectName("sectionTitle")
        panel.layout().addWidget(version)
        author = QLabel("Автор и дизайн: Dv4roka")
        author.setObjectName("statusHint")
        panel.layout().addWidget(author)
        assistants = QLabel("AI-ассистенты: ChatGPT & Google Gemini")
        assistants.setObjectName("statusHint")
        panel.layout().addWidget(assistants)
        repository = QPushButton("Открыть репозиторий GitHub")
        repository.setSvgIcon("github", 15)
        repository.setObjectName("primaryButton")
        repository.clicked.connect(lambda: QDesktopServices.openUrl(QUrl(REPOSITORY_URL)))
        panel.layout().addWidget(repository)
        layout.addWidget(panel)
        layout.addStretch()

    def _sync_language_selectors(self):
        language = get_language()
        for combo in (getattr(self, "settings_language_combo", None), getattr(self.title_bar, "language_combo", None), getattr(self, "welcome_language_combo", None)):
            if combo is None:
                continue
            combo.blockSignals(True)
            index = combo.findData(language)
            if index >= 0:
                combo.setCurrentIndex(index)
            combo.blockSignals(False)

    def _change_language(self, language):
        selected = set_language(language)
        for widget in self.findChildren(QWidget):
            if isinstance(widget, QLabel) and (widget.property("avatarUrl") or widget.property("imageUrl")):
                continue
            source = getattr(widget, "_i18n_source_text", None)
            if source is not None and isinstance(widget, (QLabel, QPushButton, SwitchCheckBox, QLineEdit)):
                widget.setText(source)
            tooltip = getattr(widget, "_i18n_source_tooltip", None)
            if tooltip is not None and isinstance(widget, (QLabel, QPushButton, QLineEdit, QComboBox)):
                widget.setToolTip(tooltip)
            placeholder = getattr(widget, "_i18n_source_placeholder", None)
            if placeholder is not None and isinstance(widget, QLineEdit):
                widget.setPlaceholderText(placeholder)
            if isinstance(widget, QComboBox):
                for index, item_source in enumerate(widget._i18n_item_sources):
                    if item_source is not None and index < widget.count():
                        widget.setItemText(index, item_source)
        self._sync_language_selectors()
        self._last_channel_signature = None
        self._last_campaign_signature = None
        self._last_slot_signature = None
        self._last_followed_signature = None
        self._last_log_html = None
        self._last_events_signature = None
        self._last_reward_signature = None
        self._last_preset_signature = None
        if self.latest_state:
            self._render_state()
        if self._tutorial_active:
            QTimer.singleShot(80, self._update_tutorial_spotlights)
        self._notify(translate_text("Язык интерфейса изменён: {language}").format(language=translate_text("Русский") if selected == "ru" else "English"))

    def _load_settings_defaults(self):
        for key, check in self.option_checks.items():
            check.blockSignals(True)
            check.setChecked(DEFAULT_OPTIONS.get(key, True))
            check.setProperty("dirty", False)
            check.blockSignals(False)
        for key, check in self.app_setting_checks.items():
            check.blockSignals(True)
            check.setChecked(DEFAULT_APP_SETTINGS.get(key, False))
            check.setProperty("dirty", False)
            check.blockSignals(False)

    def _setup_timers(self):
        self.poll_timer = QTimer(self)
        self.poll_timer.timeout.connect(self._poll_state)
        self.poll_timer.start(650)
        self.clock_timer = QTimer(self)
        self.clock_timer.timeout.connect(self._update_session_clock)
        self.clock_timer.timeout.connect(self._update_rotation_timer)
        self.clock_timer.start(1000)
        self.drops_refresh_timer = QTimer(self)
        self.drops_refresh_timer.setInterval(60000)
        self.drops_refresh_timer.timeout.connect(self._refresh_drops_inventory_if_stale)
        self.drops_refresh_timer.start()
        QTimer.singleShot(80, self._poll_state)

    def _setup_tray(self):
        self.tray = None
        if not QSystemTrayIcon.isSystemTrayAvailable():
            return
        self.tray = QSystemTrayIcon(QIcon(str(ICON_FILE)), self)
        menu = QMenu()
        show_action = QAction(translate_text("Открыть Twitch Farming"), self)
        show_action.triggered.connect(self._restore_from_tray)
        menu.addAction(show_action)
        exit_action = QAction(translate_text("Выход"), self)
        exit_action.triggered.connect(self._exit_from_tray)
        menu.addAction(exit_action)
        self.tray.setContextMenu(menu)
        self.tray.activated.connect(lambda reason: self._restore_from_tray() if reason == QSystemTrayIcon.ActivationReason.DoubleClick else None)
        self.tray.setToolTip("Twitch Farming")
        self.tray.show()

    def _run_task(self, key, function, args=(), callback=None):
        token = key + ":" + str(time.monotonic_ns())
        task = ApiTask(token, function, args)
        self.pending_callbacks[token] = (key, callback)
        task.signals.finished.connect(self._task_finished)
        self.pool.start(task)

    def _task_finished(self, token, result, error):
        item = self.pending_callbacks.pop(token, None)
        if item is None:
            return
        key, callback = item
        if error and key not in ("startup", "session-restore"):
            self._notify("Ошибка: " + error)
        if callback:
            try:
                callback(result, error)
            except Exception as callback_error:
                _log_ui_exception("callback " + str(key), callback_error)
                try:
                    if key in ("startup", "session-restore"):
                        self._show_initialization_error("Ошибка интерфейса: " + str(callback_error))
                    else:
                        self._notify("Ошибка интерфейса: " + str(callback_error))
                except Exception as notify_error:
                    _log_ui_exception("показ ошибки callback", notify_error)
        elif result and isinstance(result, dict) and result.get("message"):
            self._notify(str(result.get("message")))

    def _safe_ui_call(self, context, function, *args):
        try:
            result = function(*args)
            return result if isinstance(result, bool) else True
        except Exception as error:
            _log_ui_exception(context, error)
            return False

    def _call(self, method, *args, message=""):
        function = getattr(self.api, method)
        def completed(result, error):
            if error:
                return
            result_message = str(result.get("message") or "").strip() if isinstance(result, dict) else ""
            notification = result_message or str(message or "").strip()
            if notification:
                self._notify(notification)
        self._run_task(method, function, args, completed)


    def _startup_finished(self, result, error):
        if error:
            self._show_initialization_error("Не удалось подготовить backend: " + error)
            return
        startup_info = self.api.get_startup_status()
        if startup_info.get("error"):
            self._show_initialization_error(startup_info.get("error"))
            return
        self.initialization_text.setText("Проверяем сохранённую сессию Twitch...")
        self._run_task("session-restore", self.api.begin_session_restore, (), self._session_restore_finished)

    def _session_restore_finished(self, result, error):
        if error:
            self._show_initialization_error("Не удалось проверить сохранённую сессию: " + error)
            return
        self._startup_restore_requested = True
        self._poll_state()

    def _poll_state(self):
        if self.poll_running:
            return
        self.poll_running = True
        def collect():
            state = self.api.get_state(self.last_log_id)
            drops = self.api.get_drops_inventory_state()
            followed_at = float(self.followed_state.get("updated_at") or 0)
            followed = self.api.get_followed_channels_state(followed_at)
            update = self.api.get_update_state()
            auth = self.api.get_auth_state()
            return state, drops, followed, update, auth
        self._run_task("poll", collect, (), self._apply_snapshot)

    def _apply_snapshot(self, result, error):
        self.poll_running = False
        if error or not result:
            return
        state, drops, followed, update, auth = result
        state = state or {}
        incoming_logs = state.get("logs") or []
        known_ids = {int(item.get("id") or 0) for item in self._log_cache}
        for item in incoming_logs:
            item_id = int(item.get("id") or 0)
            if item_id and item_id not in known_ids:
                self._log_cache.append(dict(item))
                known_ids.add(item_id)
        self._log_cache = self._log_cache[-500:]
        state["logs"] = list(self._log_cache)
        if incoming_logs:
            self.last_log_id = max(self.last_log_id, max(int(item.get("id") or 0) for item in incoming_logs))
        self.latest_state = state
        self.latest_auth_state = auth if isinstance(auth, dict) else {}
        self._startup_snapshot_received = True
        self.drops_state = drops or {}
        followed = followed or {}
        if isinstance(followed, dict) and followed.get("unchanged"):
            followed = dict(followed)
            followed["channels"] = self.followed_state.get("channels") or []
        self.followed_state = followed
        self.update_state = update or {}
        auth = auth or {}
        has_drops_account = bool(auth.get("authenticated") or state.get("kick_authenticated"))
        needs_twitch_drops = bool(auth.get("authenticated") and not self.drops_state.get("loaded") and not self.drops_state.get("loading"))
        needs_kick_drops = bool(state.get("kick_authenticated") and not self.drops_state.get("kick_loaded") and not self.drops_state.get("kick_loading"))
        if not has_drops_account:
            self._drops_auto_initial_requested = False
        elif not self._drops_auto_initial_requested and (needs_twitch_drops or needs_kick_drops):
            self._drops_auto_initial_requested = True
            self._call("refresh_drops_inventory", True)
        self._safe_ui_call("синхронизация кэша Twitch Drops", self._sync_drop_reward_cache, self.drops_state, auth, state)
        self._safe_ui_call("обновление аккаунта", self._update_account_identity, state.get("account_profile") or {}, auth)
        self._safe_ui_call("запрос профиля аккаунта", self._request_account_profile, state.get("account_profile") or {}, auth)
        self._safe_ui_call("контроль первого запуска", self._update_first_run_gate, auth)
        self._safe_ui_call("отрисовка основного состояния", self._render_state)
        self._safe_ui_call("отрисовка инвентаря Drops", self._render_drops)
        self._safe_ui_call("отрисовка подписок", self._render_followers)
        self._safe_ui_call("отрисовка обновления", self._render_update)
        if self._tutorial_active:
            QTimer.singleShot(60, self._update_tutorial_spotlights)
        self._safe_ui_call("обновление статуса аккаунта", self.account_status.setText, str(auth.get("auth_status") or ""))
        if auth.get("auth_error"):
            self.account_status.setToolTip(str(auth.get("auth_error")))
        username = str(self.latest_state.get("username") or "")
        if username and not self.username_input.hasFocus():
            self.username_input.setText(username)
        for key, check in self.option_checks.items():
            try:
                if not check.property("dirty"):
                    check.blockSignals(True)
                    check.setChecked(bool(self.latest_state.get("options", {}).get(key, DEFAULT_OPTIONS.get(key, True))))
                    check.blockSignals(False)
            except Exception as ui_error:
                _log_ui_exception("обновление настройки " + str(key), ui_error)
        for key, check in self.app_setting_checks.items():
            try:
                if not check.property("dirty"):
                    check.blockSignals(True)
                    check.setChecked(bool(self.latest_state.get("app_settings", {}).get(key, DEFAULT_APP_SETTINGS.get(key, False))))
                    check.blockSignals(False)
            except Exception as ui_error:
                _log_ui_exception("обновление параметра приложения " + str(key), ui_error)
        self._safe_ui_call("загрузка настроек ставок", self._load_bet_values, self.latest_state.get("bet_settings") or DEFAULT_BET_SETTINGS)
        self._safe_ui_call("загрузка профилей ставок", self._load_bet_presets, self.latest_state.get("custom_presets") or {}, self.latest_state.get("selected_preset") or "Оптимальный")
        self._safe_ui_call("обновление версии приложения", self.version_sidebar.setText, "v" + str(self.latest_state.get("app_version") or APP_VERSION))

    def _set_avatar_label(self, label, url, fallback):
        image_url = str(url or "")
        previous = str(label.property("avatarUrl") or "")
        if previous == image_url:
            return
        label.setProperty("avatarUrl", image_url)
        label.clear()
        label.setText(str(fallback or "T")[:1].upper())
        if image_url.startswith("https://"):
            self.image_cache.request(label, image_url, True)

    def _update_account_identity(self, profile, auth):
        username = str(auth.get("username") or self.latest_state.get("authenticated_username") or self.latest_state.get("username") or "")
        display_name = str(profile.get("display_name") or username or "Аккаунт не подключён")
        avatar_url = str(profile.get("avatar_url") or "")
        self.account_display_name.setText(display_name)
        self.account_sidebar.setText(display_name if username else "АККАУНТ НЕ ПОДКЛЮЧЁН")
        self._set_avatar_label(self.account_avatar, avatar_url, display_name or username or "T")
        self._set_avatar_label(self.account_avatar_sidebar, avatar_url, display_name or username or "T")

    def _request_account_profile(self, profile, auth):
        username = str(auth.get("username") or self.latest_state.get("authenticated_username") or "").strip().lower()
        if not auth.get("authenticated"):
            self._account_profile_request_user = ""
            return
        if not username or username == self._account_profile_request_user:
            return
        self._account_profile_request_user = username
        if not profile.get("loaded"):
            self._run_task("account-profile", self.api.refresh_channel_profiles, ([],), lambda result, error: None)

    def _update_initialization_state(self, auth):
        if not self._startup_restore_requested or not self.initialization_overlay.isVisible():
            return
        state = str(auth.get("worker_state") or "").lower()
        waiting = bool(auth.get("worker_alive") or auth.get("restore_pending") or state in ("restoring", "running"))
        if not waiting:
            self.initialization_overlay.hide()

    def _render_state(self):
        state = self.latest_state if isinstance(self.latest_state, dict) else {}
        status = str(state.get("status_text") or "● НЕ ЗАПУЩЕН")
        color = str(state.get("status_color") or "#9BA3B4")
        try:
            self.title_bar.set_status(status, color)
            self.farm_status.setText(status)
            if hasattr(self, "kick_account_status"):
                raw_kick_status = str(state.get("kick_status") or "KICK НЕ ПОДКЛЮЧЁН")
                if raw_kick_status.startswith("KICK ПОДКЛЮЧЁН · "):
                    kick_status = translate_text("KICK ПОДКЛЮЧЁН") + raw_kick_status[len("KICK ПОДКЛЮЧЁН"):]
                else:
                    kick_status = translate_text(raw_kick_status)
                self.kick_account_status.setText(kick_status)
                kick_profile = state.get("kick_account_profile") if isinstance(state.get("kick_account_profile"), dict) else {}
                kick_name = str(kick_profile.get("display_name") or state.get("kick_username") or "Аккаунт Kick не подключён")
                self.kick_account_name.setText(kick_name)
                self._set_avatar_label(self.kick_account_avatar, kick_profile.get("avatar_url"), kick_name or "K")
                kick_error = str(state.get("kick_error") or "")
                kick_auth_code = str(state.get("kick_auth_code") or "").strip()
                if kick_auth_code:
                    kick_error = "Код подтверждения: " + kick_auth_code + "\nПодтверди вход в приложении Kick на телефоне."
                self.kick_account_error.setText(kick_error)
                kick_authenticated = bool(state.get("kick_authenticated"))
                self.kick_login_button.setEnabled(not bool(state.get("kick_worker_alive")) and not kick_authenticated)
                self.kick_logout_button.setEnabled(kick_authenticated or bool(state.get("kick_token_saved")))
            self.farm_status.setStyleSheet("color:" + color + ";")
            running = bool(state.get("session_running"))
            self.farm_button.setText("Остановить фарм" if running else "Запустить фарм")
            self.farm_button.setSvgIcon("stop" if running else "play", 15)
            channels = state.get("channels") or []
            has_twitch_channels = any(not str(item).startswith("kick:") for item in channels)
            has_kick_channels = any(str(item).startswith("kick:") for item in channels)
            can_farm_kick = bool(state.get("kick_authenticated") and has_kick_channels)
            self.farm_button.setEnabled(running or has_twitch_channels or can_farm_kick)
            self.farm_button.setToolTip("" if running or has_twitch_channels or can_farm_kick else translate_text("Для фарма Kick добавь Kick-канал и подключи аккаунт в настройках."))
            self.add_channel_button.setEnabled(not running)
            self.add_channel_button.setToolTip("Остановите фарм, чтобы изменить список каналов." if running else "")
            self.username_input.setEnabled(not running)
            self.login_button.setEnabled(not running)
            self.logout_button.setEnabled(not running)
            account_tip = "Остановите фарм, чтобы сменить аккаунт" if running else ""
            self.login_button.setToolTip(account_tip)
            self.logout_button.setToolTip(account_tip)
        except Exception as error:
            _log_ui_exception("обновление статуса и элементов управления", error)
        self._safe_ui_call("обновление часов сессии", self._update_session_clock)
        try:
            self.title_bar.set_gained_total(state.get("gained_total", 0))
        except Exception as error:
            _log_ui_exception("обновление счётчика очков", error)
        self._safe_ui_call("отрисовка активных слотов", self._render_active_slots)
        self._update_channel_card_balances(state)
        try:
            channels_signature = tuple(str(item).strip().lower() for item in state.get("channels") or [] if str(item).strip())
            profiles = state.get("channel_profiles")
            profiles = profiles if isinstance(profiles, dict) else {}
            profiles_signature = tuple(
                (
                    login,
                    str((profiles.get(login) or {}).get("display_name") or ""),
                    str((profiles.get(login) or {}).get("avatar_url") or ""),
                    bool((profiles.get(login) or {}).get("is_live")),
                    int((profiles.get(login) or {}).get("viewer_count") or 0),
                    str((profiles.get(login) or {}).get("game_name") or (profiles.get(login) or {}).get("category_name") or ""),
                    str((profiles.get(login) or {}).get("game_id") or ""),
                    str((profiles.get(login) or {}).get("stream_title") or ""),
                    str((profiles.get(login) or {}).get("error") or ""),
                )
                for login in channels_signature
                if isinstance(profiles.get(login) if isinstance(profiles, dict) else None, dict)
            )
            currency = state.get("channel_currency")
            currency = currency if isinstance(currency, dict) else {}
            currency_signature = tuple(
                (login, str((currency.get(login) or {}).get("name") or ""), str((currency.get(login) or {}).get("icon_url") or ""))
                for login in channels_signature
                if isinstance(currency.get(login) if isinstance(currency, dict) else None, dict)
            )
            watch_status = state.get("watch_status") or {}
            watch_signature = tuple(
                (login, str((watch_status.get(login) or {}).get("state") or ""), str((watch_status.get(login) or {}).get("detail") or ""))
                for login in sorted(watch_status)
                if isinstance(watch_status.get(login), dict)
            ) if isinstance(watch_status, dict) else ()
            signature = (
                channels_signature,
                profiles_signature,
                currency_signature,
                watch_signature,
                tuple(sorted(self._watch_slot_map().items())),
                tuple(str(item).strip().lower() for item in state.get("temporary_channels") or []),
                tuple(sorted(str(item).strip().lower() for item in state.get("online_channels") or [] if str(item).strip())),
                self._loading_channel_login(state),
                str(state.get("drops_focus_login") or ""),
                bool(state.get("session_running")),
                tuple(str((item or {}).get("login") or "").strip().lower() for item in state.get("kick_watch_slots") or [] if isinstance(item, dict)),
                bool(state.get("kick_authenticated")),
            )
        except Exception as error:
            _log_ui_exception("подготовка данных карточек каналов", error)
            signature = None
        if signature is not None and signature != self._last_channel_signature:
            if self._safe_ui_call("отрисовка карточек каналов", self._render_channels):
                self._last_channel_signature = signature
        self._safe_ui_call("отрисовка ленты наград", self._render_reward_feed, state.get("rewards", []))
        self._safe_ui_call("отрисовка ленты событий", self._render_event_feed, state.get("events", []))
        self._safe_ui_call("отрисовка журнала событий", self._render_logs)

    def _render_reward_feed(self, rewards):
        all_items = [dict(item) for item in (rewards or []) if isinstance(item, dict)]
        items = []
        for item in all_items:
            drop_references = self._drop_feed_references(item)
            if drop_references and not any(self._allow_drop_notification(reference) for reference in drop_references):
                continue
            items.append(item)
        items = items[-5:]
        signature = json.dumps(items, sort_keys=True, ensure_ascii=False)
        if signature == self._last_reward_signature:
            return
        self._last_reward_signature = signature
        self._clear_layout(self.rewards_feed.feed_layout)
        if not items:
            label = QLabel("Пока нет наград.")
            label.setObjectName("mutedText")
            self.rewards_feed.feed_layout.addWidget(label)
            return
        for item in reversed(items):
            row = QHBoxLayout()
            row.setContentsMargins(0, 1, 0, 1)
            row.setSpacing(9)
            icon = QLabel()
            icon.setFixedSize(30, 30)
            icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
            icon.setObjectName("rewardCurrencyIcon")
            icon.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
            row.addWidget(icon, 0, Qt.AlignmentFlag.AlignVCenter)
            details = QVBoxLayout()
            details.setContentsMargins(0, 0, 0, 0)
            details.setSpacing(2)
            details.setAlignment(Qt.AlignmentFlag.AlignVCenter)
            title = QLabel(str(item.get("title") or item.get("channel_login") or "Награда"))
            title.setObjectName("rewardTitle")
            title.setWordWrap(True)
            title.setMinimumWidth(0)
            title.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
            details.addWidget(title)
            description = str(item.get("description") or "").strip()
            currency_name = str(item.get("currency_name") or "").strip()
            amount_text = description or currency_name or str(item.get("channel_login") or "")
            if currency_name and description and currency_name.lower() not in description.lower() and description.startswith("+"):
                amount_text = description + " " + currency_name
            amount = QLabel(amount_text)
            amount.setObjectName("rewardAmount")
            amount.setWordWrap(True)
            amount.setMinimumWidth(0)
            amount.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
            details.addWidget(amount)
            row.addLayout(details, 1)
            self.rewards_feed.feed_layout.addLayout(row)
            self.image_cache.request(icon, item.get("currency_icon") or item.get("icon_url") or "", False)



    def _render_event_feed(self, events):
        all_items = [str(item) for item in (events or [])]
        items = []
        for item in all_items:
            references = self._drop_feed_references(item)
            if references:
                if any(self._allow_drop_notification(reference) for reference in references):
                    items.append(item)
            else:
                items.append(item)
        items = items[-5:]
        signature = tuple(items)
        if signature == self._last_events_signature:
            return
        self._last_events_signature = signature
        self._clear_layout(self.events_feed.feed_layout)
        if not items:
            label = QLabel("Пока нет событий.")
            label.setObjectName("mutedText")
            self.events_feed.feed_layout.addWidget(label)
            return
        for item in reversed(items):
            label = QLabel(item)
            lower = item.lower()
            if any(word in lower for word in ("ошибка", "error", "failed", "не удалось")):
                label.setObjectName("eventError")
            elif any(word in lower for word in ("warning", "предупреждение", "огранич")):
                label.setObjectName("eventWarning")
            elif any(word in lower for word in ("награда", "drop", "балл", "reward")):
                label.setObjectName("eventReward")
            elif any(word in lower for word in ("запущен", "работает", "подключ", "заверш")):
                label.setObjectName("eventSuccess")
            else:
                label.setObjectName("eventRow")
            label.setWordWrap(True)
            self.events_feed.feed_layout.addWidget(label)


    def _watch_slot_map(self):
        result = {}
        slots = self.latest_state.get("watch_slots") or []
        for index, item in enumerate(slots[:2], 1):
            if isinstance(item, dict):
                login = str(item.get("username") or item.get("login") or "").lower()
            else:
                login = str(getattr(item, "username", item) or "").lower()
            if login:
                result[login] = index
        return result

    def _loading_channel_login(self, state=None):
        state = state if isinstance(state, dict) else self.latest_state
        if not state.get("twitch_farm_running"):
            return ""
        active = ""
        active_event = ""
        for event in state.get("events") or []:
            line = str(event or "")
            lower = line.lower()
            loading_match = re.search(
                r"(?:loading channel\s+\d+\s*/\s*\d+\s*:\s*|загружаю канал\s*[·•:]\s*)@?([a-z0-9_]{1,25})",
                line,
                re.IGNORECASE,
            )
            if loading_match:
                active = loading_match.group(1).lower()
                active_event = line
                continue
            if any(marker in lower for marker in ("monitoring started for ", "no valid twitch channels", "нет доступных каналов")):
                active = ""
                continue
            checked_match = re.search(
                r"\b([a-z0-9_]{1,25})\s*[·•]\s*(?:в эфире|не в эфире)\b",
                line,
                re.IGNORECASE,
            )
            if active and checked_match and checked_match.group(1).lower() == active:
                active = ""
        if active:
            slots = state.get("watch_slots") or []
            active_slots = {
                str(item.get("username") or item.get("login") or "").strip().lower()
                if isinstance(item, dict) else str(getattr(item, "username", item) or "").strip().lower()
                for item in slots
            }
            if active in active_slots:
                return ""
            watch_entry = (state.get("watch_status") or {}).get(active, {})
            if isinstance(watch_entry, dict):
                status_name = str(watch_entry.get("state") or "").lower()
                updated_at = float(watch_entry.get("updated_at") or 0)
                session_started = float(state.get("session_started_at") or 0)
                if status_name in ("accepted", "error") and updated_at >= session_started:
                    return ""
            for item in state.get("logs") or []:
                line = str(item.get("line") or item.get("message") or item) if isinstance(item, dict) else str(item)
                missing_match = re.search(
                    r"streamer\s+@?([a-z0-9_]{1,25})\s+does not exist",
                    line,
                    re.IGNORECASE,
                )
                if missing_match and missing_match.group(1).lower() == active:
                    active = ""
            if active and active_event:
                stamp = re.match(r"^\s*(\d{2}):(\d{2}):(\d{2})", active_event)
                if stamp:
                    event_seconds = int(stamp.group(1)) * 3600 + int(stamp.group(2)) * 60 + int(stamp.group(3))
                    now = datetime.now()
                    now_seconds = now.hour * 3600 + now.minute * 60 + now.second
                    if (now_seconds - event_seconds) % 86400 > 25:
                        active = ""
        return active

    def _active_panel_animation_finished(self):
        if self._active_panel_target == 0:
            self.active_panel.setVisible(False)

    def _update_rotation_timer(self):
        if not hasattr(self, "active_rotation_label"):
            return
        if not self.latest_state.get("twitch_farm_running"):
            self.active_rotation_label.hide()
            return
        self.active_rotation_label.show()
        if self._rotation_mode == "rotating":
            remaining = max(0, int(math.ceil(self._rotation_deadline - time.monotonic())))
            minutes, seconds = divmod(remaining, 60)
            text = translate_text("До следующего круга: {timer}").format(timer=f"{minutes:02d}:{seconds:02d}")
        elif self._rotation_mode == "all":
            text = "Все онлайн-каналы в слотах"
        elif self._rotation_mode == "pinned":
            text = translate_text("Слоты закреплены за Drops")
        else:
            text = translate_text("Ожидание онлайна")
        if self.active_rotation_label.text() != text:
            self.active_rotation_label.setText(text)

    def _render_active_slots(self):
        state = self.latest_state if isinstance(self.latest_state, dict) else {}
        self._render_kick_active_slots(state)
        channels = [
            str(item).strip().lower()
            for item in (state.get("channels") or [])
            if str(item).strip() and not str(item).strip().lower().startswith("kick:")
        ]
        twitch_running = bool(state.get("twitch_farm_running"))
        auth = self.latest_auth_state if isinstance(self.latest_auth_state, dict) else {}
        auth_state = str(auth.get("worker_state") or "").lower()
        auth_waiting = bool(auth.get("worker_alive") or auth.get("restore_pending") or auth_state in ("restoring", "running"))
        stored_account = str(auth.get("username") or "").strip()
        account_ready = bool(auth.get("authenticated")) or (not stored_account and not auth_waiting)
        data_ready = bool(self._startup_snapshot_received)
        overlay_ready = not hasattr(self, "initialization_overlay") or not self.initialization_overlay.isVisible()
        slots_ready = data_ready and account_ready and not auth_waiting and overlay_ready
        target = 118 if slots_ready and (channels or twitch_running) else 0
        if target != self._active_panel_target:
            self._active_panel_target = target
            self.active_animation.stop()
            if target > 0:
                self.active_panel.setVisible(True)
            current = self.active_panel.maximumHeight()
            self.active_animation.setStartValue(current)
            self.active_animation.setEndValue(target)
            self.active_animation.start()
        session_running = twitch_running
        rotation = state.get("watch_rotation") if isinstance(state.get("watch_rotation"), dict) else {}
        self._rotation_deadline = float(rotation.get("deadline_monotonic") or 0.0)
        if rotation.get("can_rotate") and self._rotation_deadline:
            self._rotation_mode = "rotating"
        elif rotation.get("all_online_in_slots"):
            self._rotation_mode = "all"
        elif int(rotation.get("online_count") or 0) > 0:
            self._rotation_mode = "pinned"
        else:
            self._rotation_mode = "waiting"
        self._update_rotation_timer()
        watch_map = self._watch_slot_map()
        profiles = state.get("channel_profiles", {})
        balances = state.get("channel_balances", {})
        currencies = state.get("channel_currency", {})
        temporary = {
            str(item).strip().lower()
            for item in (state.get("temporary_channels") or [])
            if str(item).strip()
        }
        focus_login = str(state.get("drops_focus_login") or "").strip().lower()
        if focus_login:
            temporary.add(focus_login)
        profiles = profiles if isinstance(profiles, dict) else {}
        balances = balances if isinstance(balances, dict) else {}
        currencies = currencies if isinstance(currencies, dict) else {}
        slot_data = []
        for number in (1, 2):
            if session_running:
                login = next((key for key, value in watch_map.items() if value == number), "")
                watching = bool(login)
            else:
                login = channels[number - 1] if len(channels) >= number else ""
                watching = False
            profile = profiles.get(login, {}) if login else {}
            if not isinstance(profile, dict):
                profile = {}
            currency_info = currencies.get(login, {}) if login else {}
            if not isinstance(currency_info, dict):
                currency_info = {}
            slot_data.append((
                login,
                str(profile.get("display_name") or ""),
                str(profile.get("avatar_url") or ""),
                _ui_int(balances.get(login, 0)),
                watching,
                login in temporary,
                str(currency_info.get("name") or "").strip()
            ))
        signature = tuple(slot_data) + (session_running,)
        if signature == self._last_slot_signature:
            return
        completed = True
        for number, card in enumerate(list(self.slot_cards), 1):
            login, display_name, avatar_url, balance, watching, is_temporary, currency_name = slot_data[number - 1]
            profile = profiles.get(login, {}) if login else {}
            if not isinstance(profile, dict):
                profile = {}
            try:
                replacement = ActiveSlotCard(
                    number,
                    login,
                    profile,
                    balance,
                    self.image_cache,
                    watching=watching,
                    temporary=is_temporary,
                    currency_name=currency_name
                )
                index = self.slot_layout.indexOf(card)
                self.slot_layout.removeWidget(card)
                card.deleteLater()
                self.slot_layout.insertWidget(max(0, index), replacement, 1)
                replacement.setProperty("login", login)
                self.slot_cards[number - 1] = replacement
            except Exception as error:
                _log_ui_exception("обновление активного слота " + str(number), error)
                completed = False
        if completed:
            self._last_slot_signature = signature

    def _render_kick_active_slots(self, state):
        if not hasattr(self, "kick_active_panel"):
            return
        kick_running = bool(state.get("kick_farm_running"))
        self.kick_active_panel.setVisible(kick_running)
        if not kick_running:
            return
        profiles = state.get("channel_profiles") if isinstance(state.get("channel_profiles"), dict) else {}
        balances = state.get("channel_balances") if isinstance(state.get("channel_balances"), dict) else {}
        temporary = {
            str(item).strip().lower()
            for item in (state.get("temporary_channels") or [])
            if str(item).strip()
        }
        channels = [
            str(item).strip().lower()
            for item in (state.get("channels") or [])
            if str(item).strip().lower().startswith("kick:")
        ]
        active_slots = [dict(item) for item in (state.get("kick_watch_slots") or []) if isinstance(item, dict)]
        slot_data = []
        used = set()
        for number in (1, 2):
            active_item = active_slots[number - 1] if len(active_slots) >= number else {}
            login = str(active_item.get("login") or "").strip().lower()
            if login and not login.startswith("kick:"):
                login = "kick:" + login
            if not login:
                login = next((value for value in channels if value not in used), "")
            used.add(login)
            profile = profiles.get(login, {}) if login else {}
            profile = dict(profile) if isinstance(profile, dict) else {}
            display_name = str(
                profile.get("display_name")
                or active_item.get("display_name")
                or active_item.get("username")
                or login.split(":", 1)[-1]
                or ""
            )
            if display_name:
                profile["display_name"] = display_name
            avatar = str(profile.get("avatar_url") or active_item.get("avatar_url") or "")
            if avatar:
                profile["avatar_url"] = avatar
            balance = _ui_int(balances.get(login, active_item.get("points", 0)))
            watching = bool(active_item and login)
            slot_data.append((login, profile, balance, watching, login in temporary))
        status = str(state.get("kick_farm_status") or "ОЖИДАНИЕ ЭФИРОВ KICK")
        self.kick_active_status.setText(status)
        signature = tuple(
            (login, profile.get("display_name"), profile.get("avatar_url"), balance, watching, is_temporary)
            for login, profile, balance, watching, is_temporary in slot_data
        ) + (status, kick_running)
        if signature == self._last_kick_slot_signature:
            return
        completed = True
        for number, card in enumerate(list(self.kick_slot_cards), 1):
            login, profile, balance, watching, is_temporary = slot_data[number - 1]
            try:
                replacement = ActiveSlotCard(
                    number,
                    login,
                    profile,
                    balance,
                    self.image_cache,
                    watching=watching,
                    temporary=is_temporary,
                    currency_name="баллов Kick",
                )
                replacement.setProperty("login", login)
                index = self.kick_slot_layout.indexOf(card)
                self.kick_slot_layout.removeWidget(card)
                card.deleteLater()
                self.kick_slot_layout.insertWidget(max(0, index), replacement, 1)
                self.kick_slot_cards[number - 1] = replacement
            except Exception as error:
                _log_ui_exception("обновление активного Kick-слота " + str(number), error)
                completed = False
        if completed:
            self._last_kick_slot_signature = signature

    def _choose_slot_channel(self, slot_number):
        if self.latest_state.get("session_running"):
            self._notify("Останови фарм перед изменением приоритета слотов.")
            return
        channels = [str(item).strip().lower() for item in self.latest_state.get("channels", []) if str(item).strip()]
        if not channels:
            self._notify("Сначала добавь каналы в список.")
            return
        profiles = self.latest_state.get("channel_profiles") or {}
        menu = QMenu(self)
        menu.setObjectName("slotChannelMenu")
        for login in channels:
            profile = profiles.get(login, {}) if isinstance(profiles, dict) else {}
            display_name = str(profile.get("display_name") or "").strip() if isinstance(profile, dict) else ""
            title = "@" + login + ((" · " + display_name) if display_name and display_name.lower() != login else "")
            action = menu.addAction(title)
            action.triggered.connect(
                lambda checked=False, value=login, number=int(slot_number): self._set_slot_priority(number, value)
            )
        menu.exec(QCursor.pos())

    def _set_slot_priority(self, slot_number, login):
        if self.latest_state.get("session_running"):
            self._notify("Останови фарм перед изменением приоритета слотов.")
            return
        order = [str(item).strip().lower() for item in self.latest_state.get("channels", []) if str(item).strip()]
        if login not in order:
            return
        order.remove(login)
        position = max(0, min(int(slot_number) - 1, len(order)))
        order.insert(position, login)
        self._call("reorder_channels", order, message=translate_text("Приоритет слота {number} обновлён.").format(number=slot_number))

    def _clear_slot_priority(self, slot_number, login):
        if self.latest_state.get("session_running"):
            self._notify("Останови фарм перед изменением приоритета слотов.")
            return
        order = [str(item).strip().lower() for item in self.latest_state.get("channels", []) if str(item).strip()]
        if login not in order:
            return
        order.remove(login)
        order.append(login)
        self._call("reorder_channels", order, message=translate_text("@{login} перемещён в конец очереди каналов.").format(login=login))

    def _clear_layout(self, layout):
        while layout.count():
            item = layout.takeAt(0)
            widget = item.widget()
            child = item.layout()
            if widget is not None:
                widget.deleteLater()
            if child is not None:
                self._clear_layout(child)

    def _channel_grid_column_count(self):
        viewport_width = self.channels_scroll.viewport().width() if hasattr(self, "channels_scroll") else 0
        width = viewport_width if viewport_width > 0 else max(1, self.width() - 316)
        spacing = max(12, self.channels_grid.horizontalSpacing() if hasattr(self, "channels_grid") else 12)
        minimum_card_width = 190
        return max(1, min(6, int((max(1, width) + spacing) // (minimum_card_width + spacing))))

    def _schedule_channel_grid_columns(self):
        if hasattr(self, "_channel_grid_timer"):
            self._channel_grid_timer.start()
        else:
            QTimer.singleShot(70, self._update_channel_grid_columns)

    def _update_channel_grid_columns(self):
        if not hasattr(self, "channels_grid"):
            return
        columns = self._channel_grid_column_count()
        for c in range(10):
            self.channels_grid.setColumnStretch(c, 1 if c < columns else 0)
        self.channels_grid.setAlignment(Qt.AlignmentFlag.AlignTop)
        if columns == self._channel_columns:
            return
        self._channel_columns = columns
        self._render_channels()

    def _channel_watch_state(self, login, slot, queued, loading, state):
        if not state.get("session_running"):
            return "", ""
        statuses = state.get("watch_status") or {}
        entry = statuses.get(login, {}) if isinstance(statuses, dict) else {}
        if not isinstance(entry, dict):
            entry = {}
        status_name = str(entry.get("state") or "").strip().lower()
        detail = str(entry.get("detail") or "").strip()
        updated_at = float(entry.get("updated_at") or 0)
        fresh = not updated_at or time.time() - updated_at <= 150
        if slot and fresh and status_name == "error":
            return "error", detail
        if slot and fresh and status_name == "accepted":
            return "accepted", detail
        if slot:
            return "watching", detail
        if loading:
            return "checking", "Подготавливается подключение к просмотру."
        if queued:
            return "queued", "Эфир найден. Канал ожидает свободный слот просмотра."
        return "", ""

    def _update_channel_card_balances(self, state):
        balances = state.get("channel_balances") or {}
        currency = state.get("channel_currency") or {}
        if not isinstance(balances, dict):
            balances = {}
        if not isinstance(currency, dict):
            currency = {}
        for login, card in tuple(self._channel_card_widgets.items()):
            if isinstance(card, ChannelCard):
                card.set_balance(balances.get(login, 0), currency.get(login, {}))

    def _render_channels(self):
        try:
            state = self.latest_state if isinstance(self.latest_state, dict) else {}
            channels = state.get("channels") or []
            if not isinstance(channels, (list, tuple)):
                channels = []
            channels = [str(item).strip().lower() for item in channels if str(item).strip()]
            profiles = state.get("channel_profiles")
            balances = state.get("channel_balances")
            currency = state.get("channel_currency")
            profiles = profiles if isinstance(profiles, dict) else {}
            balances = balances if isinstance(balances, dict) else {}
            currency = currency if isinstance(currency, dict) else {}
            temporary = set(state.get("temporary_channels") or [])
            focus_login = str(state.get("drops_focus_login") or "").lower()
            if focus_login:
                temporary.add(focus_login)
            watch = self._watch_slot_map()
            kick_watch = state.get("kick_watch_slots") or []
            for slot_number, item in enumerate(kick_watch[:2], 1):
                kick_login = str(item.get("login") or "").strip().lower() if isinstance(item, dict) else ""
                if kick_login:
                    watch[kick_login] = slot_number
            online_channels = {
                str(item).strip().lower()
                for item in (state.get("online_channels") or [])
                if str(item).strip()
            }
            session_running = bool(state.get("twitch_farm_running"))
            loading_login = self._loading_channel_login(state)
            search = str(getattr(self, "channel_search_text", "") or "").strip().lower()
            visible = []
            for login in channels:
                profile = profiles.get(login)
                if not isinstance(profile, dict):
                    profile = {}
                if not search or search in login or search in str(profile.get("display_name") or "").lower():
                    visible.append(login)

            for row in range(getattr(self, "_channel_row_count", 0)):
                self.channels_grid.setRowMinimumHeight(row, 0)
            if self._channels_empty_widget is not None:
                self.channels_grid.removeWidget(self._channels_empty_widget)
                self._channels_empty_widget.hide()
            for card in tuple(self._channel_card_widgets.values()):
                self.channels_grid.removeWidget(card)
                card.hide()

            channel_set = set(channels)
            for login in tuple(self._channel_card_widgets):
                if login not in channel_set:
                    card = self._channel_card_widgets.pop(login)
                    self._channel_card_signatures.pop(login, None)
                    card.deleteLater()

            columns = self._channel_grid_column_count()
            self._channel_columns = columns
            for column in range(10):
                self.channels_grid.setColumnStretch(column, 1 if column < columns else 0)

            visible_cards = []
            for index, login in enumerate(visible):
                try:
                    profile = profiles.get(login)
                    if not isinstance(profile, dict):
                        profile = {}
                    if login.startswith("kick:") and not state.get("kick_authenticated"):
                        profile = dict(profile)
                        profile["auth_required"] = True
                    currency_info = currency.get(login)
                    if not isinstance(currency_info, dict):
                        currency_info = {}
                    slot = watch.get(login)
                    queued = bool(session_running and not login.startswith("kick:") and login in online_channels and login not in watch and login != loading_login)
                    loading = login == loading_login
                    watch_state, watch_detail = self._channel_watch_state(login, slot, queued, loading, state)
                    profile_signature = (
                        str(profile.get("display_name") or ""),
                        str(profile.get("avatar_url") or ""),
                        bool(profile.get("is_live")),
                        int(profile.get("viewer_count") or 0),
                        str(profile.get("game_name") or profile.get("category_name") or ""),
                        str(profile.get("game_id") or ""),
                        str(profile.get("stream_title") or ""),
                        str(profile.get("error") or ""),
                        bool(profile.get("auth_required")),
                    )
                    card_signature = (
                        profile_signature,
                        slot,
                        login in temporary,
                        loading,
                        queued,
                        watch_state,
                        watch_detail if watch_state == "error" else "",
                        str(currency_info.get("name") or "Channel Points"),
                        str(currency_info.get("icon_url") or ""),
                    )
                    card = self._channel_card_widgets.get(login)
                    if card is None or self._channel_card_signatures.get(login) != card_signature:
                        if card is not None:
                            card.deleteLater()
                        card = ChannelCard(
                            login,
                            profile,
                            balances.get(login, 0),
                            currency_info,
                            slot,
                            login in temporary,
                            self.image_cache,
                            self._remove_channel,
                            self._edit_channel,
                            self._select_channel,
                            loading=loading,
                            queued=queued,
                            watch_state=watch_state,
                            watch_detail=watch_detail,
                        )
                        card.selected.connect(self._select_channel)
                        self._channel_card_widgets[login] = card
                        self._channel_card_signatures[login] = card_signature
                    card.set_balance(balances.get(login, 0), currency_info)
                    selected = login == self.selected_channel
                    if bool(card.property("selected")) != selected:
                        card.setProperty("selected", selected)
                        card.style().unpolish(card)
                        card.style().polish(card)
                    card.show()
                    self.channels_grid.addWidget(card, index // columns, index % columns, Qt.AlignmentFlag.AlignTop)
                    visible_cards.append(card)
                except Exception as error:
                    _log_ui_exception("создание карточки канала @" + login, error)
                    fallback = QLabel("@" + login + " · Ошибка отображения")
                    fallback.setObjectName("mutedText")
                    fallback.setMinimumHeight(72)
                    self.channels_grid.addWidget(fallback, index // columns, index % columns, Qt.AlignmentFlag.AlignTop)

            if not channels:
                empty_text = translate_text("Список каналов пуст. Добавь Twitch- или Kick-канал.")
            elif not visible:
                empty_text = "По запросу ничего не найдено."
            else:
                empty_text = ""
            if empty_text:
                if self._channels_empty_widget is None:
                    self._channels_empty_widget = QLabel()
                    self._channels_empty_widget.setObjectName("mutedText")
                self._channels_empty_widget.setText(empty_text)
                self.channels_grid.addWidget(self._channels_empty_widget, 0, 0)
                self._channels_empty_widget.show()
            elif self._channels_empty_widget is not None:
                self.channels_grid.removeWidget(self._channels_empty_widget)
                self._channels_empty_widget.hide()

            rows_count = (len(visible) + columns - 1) // columns if visible else 0
            row_heights = []
            row_spacing = max(0, self.channels_grid.verticalSpacing())
            for row in range(rows_count):
                row_cards = visible_cards[row * columns:(row + 1) * columns]
                row_height = max((card.height() for card in row_cards), default=200)
                self.channels_grid.setRowMinimumHeight(row, row_height)
                row_heights.append(row_height)
            self._channel_row_count = rows_count
            self.channels_grid.activate()
            required_height = sum(row_heights) + max(0, rows_count - 1) * row_spacing + 8
            if not rows_count:
                required_height = max(56, self.channels_grid.sizeHint().height() + 8)
            self.channels_wrap.setMinimumHeight(max(required_height, self.channels_grid.sizeHint().height() + 8))
            self.channels_wrap.updateGeometry()
            self.channels_scroll.updateGeometry()
            self._schedule_channel_grid_columns()
            return True
        except Exception as error:
            _log_ui_exception("отрисовка списка каналов", error)
            return False

    def _search_channels(self, value):
        self.channel_search_text = str(value or "").strip().lower()
        if self.channel_search_text and self.current_page != 0:
            self._navigate(0)
        self._render_channels()


    def _channel_mutation_blocked(self, action):
        if bool(self.latest_state.get("session_running")):
            messages = {
                "перемещать": "Нельзя перемещать канал во время фарма. Сначала останови фарм.",
                "удалять": "Нельзя удалять канал во время фарма. Сначала останови фарм.",
                "редактировать": "Нельзя редактировать канал во время фарма. Сначала останови фарм.",
                "добавлять": "Нельзя добавлять каналы во время фарма. Сначала останови фарм."
            }
            self._notify(messages.get(str(action), "Останови фарм перед изменением каналов."))
            return True
        return False

    def _select_channel(self, login):
        if self._channel_mutation_blocked("перемещать"):
            return
        if not self.selected_channel:
            self.selected_channel = login
            self.selection_hint.setText(translate_text("Выбран @{login}. Теперь выбери вторую карточку.").format(login=str(login).split(":", 1)[-1]))
            self._render_channels()
            return
        if self.selected_channel == login:
            self.selected_channel = ""
            self.selection_hint.setText("Выбор отменён.")
            self._render_channels()
            return
        order = list(self.latest_state.get("channels", []))
        first = self.selected_channel
        second = login
        if first in order and second in order:
            a, b = order.index(first), order.index(second)
            order[a], order[b] = order[b], order[a]
            self._call("reorder_channels", order, message="Порядок каналов изменён.")
        self.selected_channel = ""
        self.selection_hint.setText("Выбери две карточки по очереди, чтобы поменять их местами.")

    def _remove_channel(self, login):
        if self._channel_mutation_blocked("удалять"):
            return
        self._show_dialog(
            "Удалить канал",
            translate_text("Удалить @{login} из списка?").format(login=str(login).split(":", 1)[-1]),
            buttons=[("Отмена", False), ("Удалить", True)],
            danger=True,
            callback=lambda accepted, value: self._call("remove_channel", login, message="Канал удалён.") if accepted else None
        )

    def _edit_channel(self, login):
        if self._channel_mutation_blocked("редактировать"):
            return
        is_kick = str(login).startswith("kick:")
        slug = str(login).split(":", 1)[1] if is_kick else str(login)
        initial_value = "https://kick.com/" + slug if is_kick else slug
        self._show_dialog(
            "Редактировать канал",
            translate_text("Укажи новый логин или ссылку Twitch/Kick для @{login}:").format(login=slug),
            input_mode="single",
            initial_value=initial_value,
            callback=lambda accepted, value: self._call("save_channel_editor", "edit", login, value, [], message="Канал сохранён.") if accepted and value.strip() else None
        )

    def _add_channels(self):
        if self._channel_mutation_blocked("добавлять"):
            return
        self._show_dialog(
            "Добавить каналы",
            translate_text("Вставь Twitch-логины или ссылки twitch.tv и kick.com, по одной на строку:"),
            buttons=[("Отмена", False), ("Добавить", True)],
            input_mode="multiline",
            callback=lambda accepted, value: self._call("save_channel_editor", "add", "", value, [], message="Каналы добавлены.") if accepted and value.strip() else None
        )

    def _toggle_farm(self):
        if self.latest_state.get("session_running"):
            self._call("stop_farm", message="Остановка фарма запрошена.")
        else:
            self._call("start_farm", self._collect_payload(), message="Запуск фарма запрошен.")

    def _collect_payload(self):
        state = self.latest_state
        return {
            "username": self.username_input.text().strip() or str(state.get("username") or ""),
            "channels": list(state.get("channels") or []),
            "settings": {key: check.isChecked() for key, check in self.option_checks.items()},
            "app_settings": {key: check.isChecked() for key, check in self.app_setting_checks.items()},
            "bet_settings": dict(state.get("bet_settings") or DEFAULT_BET_SETTINGS),
            "custom_presets": dict(state.get("custom_presets") or {}),
            "selected_preset": str(state.get("selected_preset") or "Оптимальный")
        }

    def _login_kick(self):
        self.kick_login_button.setEnabled(False)
        def completed(result, error):
            if error or not isinstance(result, dict) or not result.get("ok"):
                self.kick_login_button.setEnabled(True)
                self._notify(str(error or (result or {}).get("message") or "Не удалось подключить Kick."))
                return
            verification_url = str(result.get("verification_url") or "").strip()
            user_code = str(result.get("user_code") or "").strip()
            try:
                qr_buffer = io.BytesIO()
                qrcode.make(verification_url).save(qr_buffer, format="PNG")
                qr_pixmap = QPixmap()
                if not qr_pixmap.loadFromData(qr_buffer.getvalue(), "PNG"):
                    raise RuntimeError("Не удалось подготовить QR-код Kick.")
            except Exception as qr_error:
                self.kick_login_button.setEnabled(True)
                self._notify(str(qr_error))
                return
            QApplication.clipboard().setText(verification_url)
            message = "Отсканируй QR-код камерой телефона. Ссылка откроет официальное приложение Kick, где нужно подтвердить вход в нужный аккаунт."
            if user_code:
                message += "\n\nКод подтверждения: " + user_code
            message += "\n\nКод действует 5 минут. Не отправляй QR-код или ссылку другим людям. После подтверждения аккаунт подключится автоматически."
            self._show_dialog("Подтверждение Kick", message, buttons=[("Понятно", True)], image_pixmap=qr_pixmap)
        self._run_task("kick-login", self.api.login_kick, (), completed)

    def _logout_kick(self):
        self._run_task("kick-logout", self.api.logout_kick, (), lambda result, error: self._notify(str(error or (result or {}).get("message") or "Kick отключён.")))

    def _login(self):
        if self.latest_state.get("session_running"):
            self._notify("Остановите фарм, чтобы сменить аккаунт.")
            return
        username = self.username_input.text().strip()
        if not username:
            self._show_dialog("Twitch", "Укажи логин Twitch.")
            return
        self._call("login", username, message="Запрос авторизации Twitch отправлен.")

    def _save_settings(self):
        def completed(result, error):
            if not error and isinstance(result, dict) and result.get("ok"):
                for check in list(self.option_checks.values()) + list(self.app_setting_checks.values()):
                    check.setProperty("dirty", False)
                self._notify(str(result.get("message") or "Настройки сохранены."))
            elif not error:
                self._notify(str((result or {}).get("message") or "Не удалось сохранить настройки."))
        self._run_task("save-settings", self.api.save_settings, (self._collect_payload(),), completed)

    def _collect_bet_values(self):
        return {
            "strategy": self.bet_strategy.currentText(),
            "percentage": float(self.bet_percentage.text()),
            "percentage_gap": float(self.bet_gap.text()),
            "max_points": int(self.bet_max.text()),
            "minimum_points": int(self.bet_minimum.text()),
            "delay": float(self.bet_delay.text()),
            "delay_mode": self.bet_delay_mode.currentText(),
            "stealth_mode": self.bet_stealth.isChecked(),
            "filter_enabled": self.bet_filter_enabled.isChecked(),
            "filter_by": self.bet_filter_by.currentText(),
            "filter_condition": self.bet_filter_condition.currentText(),
            "filter_value": float(self.bet_filter_value.text() or 0)
        }

    def _reset_bet_dirty(self):
        for widget in (
            self.bet_strategy, self.bet_percentage, self.bet_gap, self.bet_max,
            self.bet_minimum, self.bet_delay, self.bet_delay_mode,
            self.bet_stealth, self.bet_filter_enabled, self.bet_filter_by,
            self.bet_filter_condition, self.bet_filter_value
        ):
            widget.setProperty("dirty", False)

    def _save_bets(self):
        try:
            values = self._collect_bet_values()
        except ValueError:
            self._show_dialog("Прогнозы", "Проверь числовые параметры.")
            return
        selected = self.bet_preset.currentText() or "Оптимальный"
        def completed(result, error):
            if not error and isinstance(result, dict) and result.get("ok"):
                self._reset_bet_dirty()
                self._notify(str(result.get("message") or "Параметры прогнозов сохранены."))
            elif not error:
                self._notify(str((result or {}).get("message") or "Не удалось сохранить параметры."))
        self._run_task("apply-bet-settings", self.api.apply_bet_settings, (values, selected), completed)

    def _save_bet_preset(self):
        name = self.bet_preset_name.text().strip()
        if not name:
            self._show_dialog("Пресеты", "Введи название пресета.")
            return
        try:
            values = self._collect_bet_values()
        except ValueError:
            self._show_dialog("Пресеты", "Проверь числовые параметры.")
            return
        def completed(result, error):
            if not error and isinstance(result, dict) and result.get("ok"):
                self._reset_bet_dirty()
                self._last_preset_signature = None
                self._poll_state()
                self._notify(str(result.get("message") or "Пресет сохранён."))
            elif not error:
                self._notify(str((result or {}).get("message") or "Не удалось сохранить пресет."))
        self._run_task("save-bet-preset", self.api.save_preset, (name, values), completed)
        self.bet_preset_name.clear()

    def _delete_bet_preset(self):
        selected = self.bet_preset.currentText()
        if selected == "Оптимальный":
            self._show_dialog("Пресеты", "Стандартный пресет нельзя удалить.")
            return
        def completed(result, error):
            if not error and isinstance(result, dict) and result.get("ok"):
                self._reset_bet_dirty()
                self._last_preset_signature = None
                self._poll_state()
                self._notify(str(result.get("message") or "Пресет удалён."))
            elif not error:
                self._notify(str((result or {}).get("message") or "Не удалось удалить пресет."))
        self._run_task("delete-bet-preset", self.api.delete_preset, (selected,), completed)

    def _select_bet_preset(self, name):
        if not name:
            return
        presets = self.latest_state.get("custom_presets") or {}
        values = presets.get(name) if name != "Оптимальный" else DEFAULT_BET_SETTINGS
        if isinstance(values, dict):
            self._reset_bet_dirty()
            self._load_bet_values(values)

    def _load_bet_presets(self, presets, selected):
        signature = json.dumps([presets, selected], sort_keys=True, ensure_ascii=False)
        if signature == self._last_preset_signature:
            return
        self._last_preset_signature = signature
        self.bet_preset.blockSignals(True)
        self.bet_preset.clear()
        self.bet_preset.addItem("Оптимальный")
        for name in sorted(presets):
            if name and name != "Оптимальный":
                self.bet_preset.addItem(name)
        self.bet_preset.setCurrentText(selected if self.bet_preset.findText(selected) >= 0 else "Оптимальный")
        self.bet_preset.blockSignals(False)

    def _set_bet_filter_enabled(self, enabled):
        enabled = bool(enabled)
        self.bet_filter_by.setEnabled(enabled)
        self.bet_filter_condition.setEnabled(enabled)
        self.bet_filter_value.setEnabled(enabled)

    def _load_bet_values(self, values):
        mapping = (
            (self.bet_strategy, "strategy"),
            (self.bet_percentage, "percentage"),
            (self.bet_gap, "percentage_gap"),
            (self.bet_max, "max_points"),
            (self.bet_minimum, "minimum_points"),
            (self.bet_delay, "delay"),
            (self.bet_delay_mode, "delay_mode"),
            (self.bet_filter_by, "filter_by"),
            (self.bet_filter_condition, "filter_condition"),
            (self.bet_filter_value, "filter_value")
        )
        for widget, key in mapping:
            if widget.property("dirty") or (isinstance(widget, QLineEdit) and widget.hasFocus()):
                continue
            value = str(values.get(key, DEFAULT_BET_SETTINGS.get(key, "")))
            if isinstance(widget, QComboBox):
                widget.blockSignals(True)
                widget.setCurrentText(value)
                widget.blockSignals(False)
            else:
                widget.setText(value)
        if not self.bet_stealth.property("dirty"):
            self.bet_stealth.blockSignals(True)
            self.bet_stealth.setChecked(bool(values.get("stealth_mode", False)))
            self.bet_stealth.blockSignals(False)
        if not self.bet_filter_enabled.property("dirty"):
            self.bet_filter_enabled.blockSignals(True)
            self.bet_filter_enabled.setChecked(bool(values.get("filter_enabled", False)))
            self.bet_filter_enabled.blockSignals(False)
        enabled = self.bet_filter_enabled.isChecked()
        self.bet_filter_by.setEnabled(enabled)
        self.bet_filter_condition.setEnabled(enabled)
        self.bet_filter_value.setEnabled(enabled)

    def _set_drops_filter(self, index):
        self.drops_filter_index = int(index)
        self._last_campaign_signature = None
        self._render_drops()

    def _update_drops_card_widths(self):
        if not hasattr(self, "drops_grid") or not hasattr(self, "drops_scroll"):
            return
        width = max(
            self.drops_scroll.viewport().width(),
            self.drops_cards_area.width() if hasattr(self, "drops_cards_area") else 0,
            self.width() - 280,
        )
        if width <= 0:
            return
        raw_campaigns = list(self.drops_state.get("campaigns", []) or [])
        raw_campaigns.extend(list(self.drops_state.get("kick_campaigns", []) or []))
        campaigns = started_watch_campaigns(eligible_watch_campaigns(raw_campaigns))
        fit_columns = max(1, min(3, (width + 12) // 232))
        column_count = min(fit_columns, len(campaigns))
        card_width = max(220, min(440, int((width - 12 * (column_count - 1)) // column_count))) if column_count else 0
        if card_width != int(getattr(self, "_drops_card_width", 0) or 0) or column_count != int(getattr(self, "_drops_layout_capacity", 0) or 0):
            self._last_campaign_signature = None
            QTimer.singleShot(0, self._render_drops)

    def _render_drops(self):
        if not hasattr(self, "drops_grid"):
            return
        raw_campaigns = list(self.drops_state.get("campaigns", []) or [])
        raw_campaigns.extend(list(self.drops_state.get("kick_campaigns", []) or []))
        watch_campaigns = eligible_watch_campaigns(raw_campaigns)
        campaigns = started_watch_campaigns(watch_campaigns)

        progress_count = 0
        for campaign in campaigns:
            for drop in campaign.get("visible_drops", []):
                percentage = drop.get("percentage")
                if percentage is None:
                    watched = _ui_int(drop.get("watched_minutes", drop.get("current_minutes", 0)))
                    required = _ui_int(drop.get("required_minutes", drop.get("requiredMinutes", 0)))
                    percentage = (watched * 100.0 / required) if required > 0 else 0
                if int(float(percentage or 0)) < 100 and not _drop_is_claimed(drop):
                    progress_count += 1
        self.drops_active_value.setText(str(len(campaigns)))
        self.drops_progress_value.setText(str(progress_count))
        updated_at = self.drops_state.get("updated_at")
        updated_text = "Ещё не обновлялось"
        try:
            if updated_at:
                timestamp = float(updated_at)
                updated_text = datetime.fromtimestamp(timestamp).strftime("%H:%M · %d.%m.%Y")
        except (TypeError, ValueError, OverflowError, OSError):
            updated_text = "Ещё не обновлялось"
        self.drops_updated_label.setText(updated_text)

        session_running = bool(self.latest_state.get("session_running"))
        focus = self.drops_state.get("focus") if isinstance(self.drops_state.get("focus"), dict) else {}
        focus_campaign_id = str(focus.get("campaign_id") or "")
        focus_name = str(focus.get("campaign_name") or "")
        focus_login = str(focus.get("login") or "")
        focus_status = str(focus.get("status") or "")
        focus_active = bool(focus_campaign_id)
        self.drops_focus_banner.setVisible(focus_active)
        if focus_active:
            target_text = focus_name or "Drops"
            if focus_login:
                target_text += " · @" + focus_login
            if focus_status:
                target_text += " · " + focus_status
            self.drops_focus_text.setText(target_text)
        signature = json.dumps([
            campaigns,
            self.drops_state.get("loading"),
            self.drops_state.get("error"),
            self.drops_state.get("updated_at"),
            self.drops_state.get("kick_loading"),
            self.drops_state.get("kick_error"),
            self.drops_state.get("kick_updated_at"),
            session_running,
            focus_campaign_id,
            focus_login,
            focus_status
        ], sort_keys=True, ensure_ascii=False)
        if signature == self._last_campaign_signature:
            return
        self._last_campaign_signature = signature
        self._clear_layout(self.drops_grid)
        self.drops_card_columns = []
        self.drops_card_column_widgets = []
        self.drops_card_widgets = []
        self._drops_card_width = 0
        self._drops_layout_capacity = 0

        loading_sources = []
        errors = []
        if self.drops_state.get("loading"):
            loading_sources.append("Twitch")
        if self.drops_state.get("kick_loading"):
            loading_sources.append("Kick")
        if loading_sources:
            self.drops_status.setText("Загрузка Drops: " + " + ".join(loading_sources) + "…")
        else:
            if self.drops_state.get("error"):
                errors.append("Twitch: " + str(self.drops_state.get("error")))
            if self.drops_state.get("kick_error"):
                errors.append("Kick: " + str(self.drops_state.get("kick_error")))
            if errors:
                self.drops_status.setText(" · ".join(errors))
            else:
                twitch_count = len([item for item in campaigns if str(item.get("platform") or "twitch") != "kick"])
                kick_count = len([item for item in campaigns if str(item.get("platform") or "").lower() == "kick"])
                self.drops_status.setText("Twitch: " + str(twitch_count) + " · Kick: " + str(kick_count) + " · Всего: " + str(len(campaigns)))

        if not campaigns:
            empty = QLabel("Активных кампаний Twitch и Kick с наградами за просмотр пока нет.")
            empty.setObjectName("mutedText")
            empty.setWordWrap(True)
            self.drops_grid.addWidget(empty, 0, 0, 1, 3)
        else:
            width = max(
                self.drops_scroll.viewport().width() if hasattr(self, "drops_scroll") else 0,
                self.drops_cards_area.width(),
                self.width() - 280,
            )
            fit_columns = max(1, min(3, (max(1, width) + 12) // 232))
            column_count = min(fit_columns, len(campaigns))
            card_width = max(220, min(440, int((max(1, width) - 12 * (column_count - 1)) // column_count)))
            self._drops_card_width = card_width
            self._drops_layout_capacity = column_count
            for column in range(column_count):
                column_widget = QWidget()
                column_widget.setObjectName("dropsCardColumn")
                column_widget.setFixedWidth(card_width)
                column_widget.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Minimum)
                column_layout = QVBoxLayout(column_widget)
                column_layout.setContentsMargins(0, 0, 0, 0)
                column_layout.setSpacing(12)
                column_layout.addStretch(1)
                self.drops_grid.addWidget(
                    column_widget,
                    0,
                    column,
                    Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop,
                )
                self.drops_card_columns.append(column_layout)
                self.drops_card_column_widgets.append(column_widget)
            for campaign in campaigns:
                card = CampaignCard(
                    campaign,
                    self.image_cache,
                    self._add_drop_streamer,
                    add_enabled=not session_running,
                    focus_callback=self._toggle_drops_campaign_focus,
                    focused_campaign_id=focus_campaign_id,
                )
                card.setFixedWidth(card_width)
                card.resized.connect(self._schedule_drops_reflow)
                self.drops_card_widgets.append(card)
            self._reflow_drops_columns()

    def _schedule_drops_reflow(self):
        if self._drops_reflow_running or self._drops_reflow_pending or not self.drops_card_columns:
            return
        self._drops_reflow_pending = True
        QTimer.singleShot(0, self._reflow_drops_columns)

    def _reflow_drops_columns(self):
        self._drops_reflow_pending = False
        if self._drops_reflow_running or not self.drops_card_columns or not self.drops_card_widgets:
            return
        self._drops_reflow_running = True
        try:
            for column_layout in self.drops_card_columns:
                while column_layout.count():
                    column_layout.takeAt(0)
                column_layout.addStretch(1)
            column_heights = [0 for _ in self.drops_card_columns]
            for card in self.drops_card_widgets:
                card_layout = card.layout()
                if card_layout is not None:
                    card_layout.invalidate()
                    card_layout.activate()
                card.updateGeometry()
                target_column = min(range(len(column_heights)), key=lambda value: column_heights[value])
                column_layout = self.drops_card_columns[target_column]
                column_layout.insertWidget(
                    column_layout.count() - 1,
                    card,
                    0,
                    Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop,
                )
                column_heights[target_column] += max(1, card.sizeHint().height()) + 12
        finally:
            self._drops_reflow_running = False

    def _toggle_drops_campaign_focus(self, campaign_id):
        self._call("set_drops_campaign_focus", str(campaign_id or ""), message="Целевой фарм кампании запущен.")

    def _add_drop_streamer(self, login, campaign_id):
        if self.latest_state.get("session_running"):
            self._notify("Останови текущий фарм перед запуском Drops-канала.")
            return
        self._call("add_drop_channel_to_farm", login, campaign_id, message="Запуск временного Drops-фарма отправлен.")

    def _create_follower_card(self):
        frame = QFrame()
        frame.setObjectName("followerCard")
        frame.setProperty("added", False)
        frame.setProperty("live", False)
        frame.setFixedHeight(72)
        row = QHBoxLayout(frame)
        row.setContentsMargins(7, 6, 7, 6)
        row.setSpacing(5)
        avatar = QLabel()
        avatar.setFixedSize(40, 40)
        avatar.setObjectName("miniAvatar")
        avatar.setAlignment(Qt.AlignmentFlag.AlignCenter)
        row.addWidget(avatar)
        details = QVBoxLayout()
        details.setSpacing(3)
        details.setContentsMargins(0, 0, 0, 0)
        details.setAlignment(Qt.AlignmentFlag.AlignVCenter)
        title_row = QHBoxLayout()
        title_row.setContentsMargins(0, 0, 0, 0)
        title_row.setSpacing(4)
        name = ElidedLabel("Канал")
        name.setObjectName("streamerName")
        name.setMinimumWidth(0)
        name.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
        title_row.addWidget(name, 1)
        platform = QLabel("TWITCH")
        platform.setObjectName("followerTwitchBadge")
        platform.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        title_row.addWidget(platform, 0, Qt.AlignmentFlag.AlignVCenter)
        live = QLabel("● В ЭФИРЕ")
        live.setObjectName("followerLiveBadge")
        live.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        live.hide()
        title_row.addWidget(live, 0, Qt.AlignmentFlag.AlignVCenter)
        details.addLayout(title_row)
        meta = QLabel("")
        meta.setObjectName("followerMeta")
        details.addWidget(meta)
        row.addLayout(details, 1)
        add = QPushButton("Добавить")
        add.setSvgIcon("plus", 14)
        add.setObjectName("followerAddButton")
        add.setFixedWidth(76)
        add.setFixedHeight(25)
        row.addWidget(add)
        frame._follower_avatar = avatar
        frame._follower_name = name
        frame._follower_platform = platform
        frame._follower_live = live
        frame._follower_meta = meta
        frame._follower_add = add
        frame._follower_login = ""
        frame._follower_avatar_url = ""
        frame._follower_added = None
        add.clicked.connect(lambda checked=False, target=frame: self._add_followed_channel(target._follower_login))
        frame.hide()
        return frame

    def _update_follower_card(self, frame, item, configured, session_running):
        login = str(item.get("login") or "").strip().lower()
        added = login in configured
        platform = "kick" if str(item.get("platform") or "").lower() == "kick" or login.startswith("kick:") else "twitch"
        is_live = bool(item.get("is_live"))
        display_name = str(item.get("display_name") or login or "Канал")
        avatar_url = str(item.get("avatar_url") or "").strip()
        category = str(item.get("game_name") or item.get("category_name") or "").strip()
        followed_at = str(item.get("followed_at") or "").strip()
        if bool(frame.property("added")) != added or bool(frame.property("live")) != is_live:
            frame.setProperty("added", added)
            frame.setProperty("live", is_live)
            frame.style().unpolish(frame)
            frame.style().polish(frame)
        if frame._follower_name.text() != display_name:
            frame._follower_name.setText(display_name)
        platform_text = "KICK" if platform == "kick" else "TWITCH"
        platform_object = "followerKickBadge" if platform == "kick" else "followerTwitchBadge"
        if frame._follower_platform.text() != platform_text or frame._follower_platform.objectName() != platform_object:
            frame._follower_platform.setText(platform_text)
            frame._follower_platform.setObjectName(platform_object)
            frame._follower_platform.style().unpolish(frame._follower_platform)
            frame._follower_platform.style().polish(frame._follower_platform)
        if frame._follower_live.isHidden() == is_live:
            frame._follower_live.setVisible(is_live)
        display_login = login.split(":", 1)[-1] if platform == "kick" else login
        meta_text = platform_text + " · @" + display_login
        if platform == "twitch" and followed_at:
            try:
                meta_text += " · с " + datetime.fromisoformat(followed_at.replace("Z", "+00:00")).strftime("%d.%m.%Y")
            except (TypeError, ValueError):
                meta_text += " · с " + followed_at[:10]
        if is_live and category:
            meta_text += " · " + category[:28]
        if frame._follower_meta.text() != meta_text:
            frame._follower_meta.setText(meta_text)
        frame._follower_meta.setToolTip(str(item.get("stream_title") or category))
        add = frame._follower_add
        if frame._follower_added is None or frame._follower_added != added:
            add.setText("Добавлен" if added else "Добавить")
            add.setSvgIcon("check" if added else "plus", 14)
            add.setObjectName("followerAddedButton" if added else "followerAddButton")
            add.style().unpolish(add)
            add.style().polish(add)
            add.setEnabled(not added)
            frame._follower_added = added
        add.setToolTip("Канал уже находится в списке." if added else ("Останови фарм, чтобы добавить канал." if session_running else "Добавить " + platform_text.title() + "-канал в список фарма"))
        frame._follower_login = login
        if frame._follower_avatar_url != avatar_url:
            frame._follower_avatar_url = avatar_url
            avatar = frame._follower_avatar
            avatar.clear()
            avatar.setText(display_name[:1].upper() if display_name else "?")
            if avatar_url.startswith("https://"):
                self.image_cache.request(avatar, avatar_url, True)
            else:
                avatar.setProperty("imageUrl", "")
        frame.show()

    def _schedule_followers_render(self, *args):
        if hasattr(self, "_followers_render_timer") and not self._followers_render_timer.isActive():
            self._followers_render_timer.start()

    def _render_followers(self):
        if not hasattr(self, "followers_grid"):
            return
        configured = {str(login).strip().lower() for login in self.latest_state.get("channels", [])}
        session_running = bool(self.latest_state.get("session_running"))
        raw_items = self.followed_state.get("channels") or []
        updated_at = float(self.followed_state.get("updated_at") or 0)
        data_signature = (
            updated_at,
            len(raw_items),
            bool(self.followed_state.get("loading")),
            str(self.followed_state.get("error") or ""),
            tuple(sorted(configured)),
            session_running,
        )
        if data_signature != self._followers_data_signature:
            items = [dict(item) for item in raw_items if isinstance(item, dict)]
            items.sort(
                key=lambda item: (
                    str(item.get("login") or "").strip().lower() in configured,
                    bool(item.get("is_live")),
                    max(0, int(item.get("viewer_count") or 0)),
                ),
                reverse=True,
            )
            self._followers_items = items
            self._followers_data_signature = data_signature
            self.followers_status.setText(
                "Загрузка подписок…" if self.followed_state.get("loading")
                else str(self.followed_state.get("error") or f"Найдено подписок: {len(items)}")
            )
            self._followers_window_signature = None

        items = self._followers_items
        total_rows = (len(items) + 2) // 3
        row_height = 72
        row_spacing = max(0, self.followers_grid.verticalSpacing())
        row_extent = row_height + row_spacing
        scroll_value = self.followers_scroll.verticalScrollBar().value()
        content_offset = max(0, scroll_value - self.followers_wrap.y())
        viewport_height = max(1, self.followers_scroll.viewport().height())
        first_row = max(0, int(content_offset // max(1, row_extent)) - 1)
        visible_rows = max(8, int(math.ceil(viewport_height / max(1, row_extent))) + 2)
        first_row = min(first_row, max(0, total_rows - visible_rows))
        last_row = min(total_rows, first_row + visible_rows)
        required_pool_size = visible_rows * 3
        window_signature = (first_row, last_row, data_signature, required_pool_size)
        if window_signature == self._followers_window_signature:
            return
        self._followers_window_signature = window_signature

        while len(self._follower_card_pool) < required_pool_size:
            pool_index = len(self._follower_card_pool)
            frame = self._create_follower_card()
            self._follower_card_pool.append(frame)
            self.followers_grid.addWidget(frame, pool_index // 3, pool_index % 3)

        if not items:
            for frame in self._follower_card_pool:
                frame.hide()
            self.followers_top_spacer.setFixedHeight(0)
            self.followers_bottom_spacer.setFixedHeight(0)
            self.followers_grid_host.setFixedHeight(0)
            if not self.followed_state.get("loading") and not self.followed_state.get("error"):
                self.followers_empty_label.show()
            else:
                self.followers_empty_label.hide()
            self.followers_wrap.updateGeometry()
            return

        self.followers_empty_label.hide()
        top_height = first_row * row_extent
        rendered_rows = max(0, last_row - first_row)
        grid_height = rendered_rows * row_height + max(0, rendered_rows - 1) * row_spacing
        total_height = total_rows * row_height + max(0, total_rows - 1) * row_spacing
        bottom_height = max(0, total_height - top_height - grid_height)
        if self.followers_top_spacer.minimumHeight() != top_height:
            self.followers_top_spacer.setFixedHeight(top_height)
        if self.followers_bottom_spacer.minimumHeight() != bottom_height:
            self.followers_bottom_spacer.setFixedHeight(bottom_height)
        if self.followers_grid_host.minimumHeight() != grid_height:
            self.followers_grid_host.setFixedHeight(grid_height)

        pool_index = 0
        for row_index in range(first_row, last_row):
            for column in range(3):
                index = row_index * 3 + column
                if index >= len(items):
                    break
                self._update_follower_card(
                    self._follower_card_pool[pool_index],
                    items[index],
                    configured,
                    session_running,
                )
                pool_index += 1
        for frame in self._follower_card_pool[pool_index:]:
            frame.hide()
        for row_index in range(rendered_rows):
            if self.followers_grid.rowMinimumHeight(row_index) != row_height:
                self.followers_grid.setRowMinimumHeight(row_index, row_height)
        self.followers_wrap.updateGeometry()


    def _clear_image_cache(self, method, category):
        def completed(result, error):
            if error:
                return
            self.image_cache.data.clear()
            self._last_channel_signature = None
            self._poll_state()
            self._notify(str((result or {}).get("message") or "Кэш изображений очищен."))
        self._run_task(method, getattr(self.api, method), (), completed)

    def _add_followed_channel(self, login):
        if self._channel_mutation_blocked("добавлять"):
            return
        self._call("add_followed_channel", login, message="Канал добавлен.")

    def _add_followed(self):
        login = self.followed_input.text().strip()
        if login:
            if self._channel_mutation_blocked("добавлять"):
                return
            self._add_followed_channel(login)
            self.followed_input.clear()

    def _render_update(self):
        if not hasattr(self, "update_status"):
            return
        state = self.update_state or {}
        phase = str(state.get("phase") or "idle")
        self.update_version.setText(translate_text("Текущая версия: v{version}").format(version=str(state.get("current_version") or APP_VERSION)))
        self.update_status.setText(str(state.get("status") or "Нажмите кнопку, чтобы проверить наличие новой версии на GitHub."))
        busy = phase in ("checking", "downloading", "extracting", "stopping", "installing")
        self.update_check_button.setEnabled(not busy and phase != "downloaded")
        action_visible = phase in ("available", "downloading", "extracting", "downloaded", "stopping", "installing")
        self.update_download_button.setVisible(action_visible)
        if phase == "downloaded":
            button_text = "Перезапустить и обновить"
        elif phase == "stopping":
            button_text = "Остановка фарма…"
        elif phase == "installing":
            button_text = "Перезапуск…"
        elif phase in ("downloading", "extracting"):
            button_text = "Скачивание…"
        else:
            button_text = "Скачать обновление"
        self.update_download_button.setText(button_text)
        self.update_download_button.setEnabled(phase in ("available", "downloaded"))
        if hasattr(self, "farm_button"):
            self.farm_button.setEnabled(phase not in ("stopping", "installing"))
        progress_visible = busy
        self.update_progress.setVisible(progress_visible)
        self.update_progress.setValue(max(0, min(100, int(float(state.get("percent") or 0)))))
        downloaded = int(state.get("downloaded_bytes") or 0) / (1024 * 1024)
        total = int(state.get("total_bytes") or 0) / (1024 * 1024)
        speed = float(state.get("speed_bps") or 0) / (1024 * 1024)
        if phase == "downloading":
            self.update_speed.setText(translate_text("Скачивание: {percent}% · {downloaded} / {total} МБ · {speed} МБ/с").format(percent=self.update_progress.value(), downloaded=f"{downloaded:.1f}", total=f"{total:.1f}", speed=f"{speed:.2f}"))
        else:
            self.update_speed.setText(str(state.get("error") or state.get("latest_version") or ""))
    def _download_update(self):
        phase = str((self.update_state or {}).get("phase") or "")
        if phase == "downloaded":
            self._call("install_update", message="Обновление будет применено автоматически. Текущая сессия фарма завершится перед перезапуском.")
            return
        if phase == "available":
            self._call("download_update", message="Загрузка обновления запущена. Фарм продолжает работать до применения обновления.")

    def _clear_logs(self):
        def completed(result, error):
            if error or not isinstance(result, dict) or not result.get("ok"):
                if not error:
                    self._notify(str((result or {}).get("message") or "Не удалось очистить журнал."))
                return
            self.last_log_id = max(self.last_log_id, int(result.get("last_log_id") or 0))
            self._log_cache.clear()
            self.latest_state["logs"] = []
            self.log_output.clear()
            self._last_log_html = None
            self._notify(str(result.get("message") or "Журнал очищен."))
        self._run_task("clear-logs", self.api.clear_logs, (), completed)

    def _render_logs(self):
        if not hasattr(self, "log_output"):
            return
        rows = self.latest_state.get("logs", [])
        search = self.log_search.text().strip().lower()
        level = self.log_level.currentText()
        colors = {
            "DEBUG": "#777185",
            "INFO": "#C8C2D4",
            "WARNING": "#F0C36B",
            "ERROR": "#FF8294",
            "CRITICAL": "#FF657E",
            "FATAL": "#FF657E"
        }
        rendered = []
        for item in rows[-500:]:
            line = str(item.get("line") or item.get("message") or item)
            lower_line = line.lower()
            fallback_level = item.get("level") if isinstance(item, dict) else "INFO"
            severity = _log_entry_severity(line, fallback_level)
            if search and search not in lower_line:
                continue
            if not log_entry_matches_level(line, level, fallback_level):
                continue
            color = colors.get(severity, "#C8C2D4")
            rendered.append(f'<div style="color:{color}; white-space:pre-wrap;">{html.escape(line)}</div>')
        document = '<html><body style="background:#0A0A10; margin:0; font-family:Consolas; font-size:10px;">' + "".join(rendered) + "</body></html>"
        if document != self._last_log_html:
            self._last_log_html = document
            self.log_output.setHtml(document)
            scrollbar = self.log_output.verticalScrollBar()
            scrollbar.setValue(scrollbar.maximum())



    def _update_session_clock(self):
        started = float(self.latest_state.get("session_started_at") or 0)
        elapsed = max(0, int(time.time() - started)) if started else 0
        hours, remainder = divmod(elapsed, 3600)
        minutes, seconds = divmod(remainder, 60)
        value = f"{hours:02d}:{minutes:02d}:{seconds:02d}"
        self.title_bar.set_timer(value)
        self.session_label.setText(translate_text("Сессия: {clock}").format(clock=value))

    def _refresh_drops_inventory_if_stale(self):
        if not self.latest_state.get("authenticated") or self.drops_state.get("loading"):
            return
        if not self.drops_state.get("loaded"):
            return
        try:
            updated_at = float(self.drops_state.get("updated_at") or 0)
        except (TypeError, ValueError):
            updated_at = 0.0
        if not updated_at or time.time() - updated_at >= 600:
            self._call("refresh_drops_inventory", False)

    def _navigate(self, index):
        self.current_page = index
        self.stack.setCurrentIndex(index)
        for current, button in enumerate(self.nav_buttons):
            button.setChecked(current == index)
        if index == 1 and self.latest_state.get("authenticated") and not self.drops_state.get("loaded"):
            self._call("refresh_drops_inventory", False)
        if index == 2 and (self.latest_state.get("authenticated") or self.latest_state.get("kick_authenticated")) and not self.followed_state.get("loaded") and not self.followed_state.get("loading"):
            self._call("refresh_followed_channels", False)

    def _toggle_maximize(self):
        if self.isMaximized():
            self.showNormal()
        else:
            self.showMaximized()
        self.title_bar.set_maximized(self.isMaximized())

    def _show_dialog(self, title, message, buttons=None, input_mode="", initial_value="", danger=False, callback=None, image_pixmap=None):
        if self._modal_overlay is not None:
            self._modal_overlay.hide()
            self._modal_overlay.deleteLater()
        parent = self.centralWidget()
        overlay = ModalOverlay(parent, title, message, buttons, input_mode, initial_value, danger, image_pixmap)
        self._modal_overlay = overlay
        def finished(accepted, value):
            if self._modal_overlay is overlay:
                self._modal_overlay = None
            if callback:
                callback(accepted, value)
        overlay.completed.connect(finished)
        overlay.setGeometry(parent.rect())
        overlay.raise_()
        overlay.show()
        if overlay.editor is not None:
            overlay.editor.setFocus()
        else:
            overlay.setFocus()

    def _position_toast(self):
        if not hasattr(self, "toast") or self.toast is None:
            return
        text_value = self._toast_current_text or self.toast.text()
        if not text_value:
            return
        parent = self.centralWidget()
        if parent is None:
            return
        available_width = max(240, min(620, parent.width() - 32))
        metrics = self.toast.fontMetrics()
        longest_line = max((metrics.horizontalAdvance(line) for line in text_value.splitlines()), default=0)
        width = min(max(240, longest_line + 34), available_width)
        self.toast.setFixedWidth(width)
        self.toast.adjustSize()
        x = max(12, (parent.width() - self.toast.width()) // 2)
        y = max(12, parent.height() - self.toast.height() - 20)
        self.toast.move(x, y)
        if self.toast.isVisible():
            self.toast.raise_()

    def _show_next_toast(self):
        if not hasattr(self, "toast") or self.toast is None:
            return
        self.toast_timer.stop()
        if not self._toast_queue:
            self.toast.hide()
            self._toast_current_text = ""
            return
        self._toast_current_text = self._toast_queue.pop(0)
        self.toast.setTextFormat(Qt.TextFormat.PlainText)
        self.toast.setText(self._toast_current_text)
        self.toast.show()
        self._position_toast()
        self.toast.raise_()
        message = self._toast_current_text.casefold()
        if any(value in message for value in ("ошиб", "не удалось", "не получилось", "сбой", "error")):
            _play_ui_sound("error")
        elif any(value in message for value in ("получен", "сохран", "добавлен", "запущен", "завершен", "успеш", "подключен", "обновлен", "установлен", "награда", "готово")):
            _play_ui_sound("success")
        else:
            _play_ui_sound("notification")
        duration = min(10000, max(4000, 3000 + len(self._toast_current_text) * 18))
        self.toast_timer.start(duration)

    def _notify(self, message):
        if not hasattr(self, "toast"):
            return
        text_value = str(message or "").strip()
        if not text_value:
            return
        if text_value == self._toast_current_text or text_value in self._toast_queue:
            return
        self._toast_queue.append(text_value)
        if not self.toast_timer.isActive():
            self._show_next_toast()

    def _install_ready(self):
        QTimer.singleShot(400, self._quit_for_update)

    def _quit_for_update(self):
        self.api.update_install_callback = None
        self._shutdown_and_exit()

    def _activate_after_update(self):
        self.showNormal()
        self.show()
        self.raise_()
        self.activateWindow()
        if sys.platform == "win32":
            try:
                import ctypes
                user32 = ctypes.windll.user32
                hwnd = int(self.winId())
                user32.AllowSetForegroundWindow(-1)
                user32.ShowWindow(hwnd, 9)
                user32.SetWindowPos(hwnd, -1, 0, 0, 0, 0, 0x0043)
                user32.BringWindowToTop(hwnd)
                user32.SetForegroundWindow(hwnd)
                QTimer.singleShot(900, lambda: user32.SetWindowPos(hwnd, -2, 0, 0, 0, 0, 0x0043))
            except Exception:
                pass

    def _restore_from_tray(self):
        self.showNormal()
        self.show()
        self.raise_()
        self.activateWindow()

    def _exit_from_tray(self):
        if self._tutorial_active or (hasattr(self, "welcome_overlay") and self.welcome_overlay.isVisible()):
            self._notify("Заверши вход и обязательное обучение, чтобы продолжить.")
            return
        self._shutdown_and_exit()

    def _shutdown_and_exit(self):
        if _UI_SOUND_PLAYER is not None:
            _UI_SOUND_PLAYER.shutdown()
        self.poll_timer.stop()
        self.clock_timer.stop()
        self._run_task("shutdown", self.api.shutdown, (), lambda result, error: QApplication.quit())
        QTimer.singleShot(2500, QApplication.quit)

    def _center_on_primary_screen(self):
        screen = QGuiApplication.primaryScreen()
        if screen is None:
            return
        available = screen.availableGeometry()
        x = available.x() + (available.width() - self.width()) // 2
        y = available.y() + (available.height() - self.height()) // 2
        self.move(x, y)
        self._primary_screen_centered = True

    def showEvent(self, event):
        super().showEvent(event)
        if self._initial_show_center_pending:
            self._initial_show_center_pending = False
            QTimer.singleShot(0, self._center_on_primary_screen)
            QTimer.singleShot(100, self._center_on_primary_screen)
        if hasattr(self, "channels_grid"):
            self._schedule_channel_grid_columns()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        parent = self.centralWidget()
        if hasattr(self, "initialization_overlay"):
            self.initialization_overlay.setGeometry(parent.rect())
            if self.initialization_overlay.isVisible():
                self.initialization_overlay.raise_()
        if self._modal_overlay is not None:
            self._modal_overlay.setGeometry(parent.rect())
            self._modal_overlay.raise_()
        if hasattr(self, "welcome_overlay"):
            self.welcome_overlay.setGeometry(parent.rect())
            if self.welcome_overlay.isVisible():
                self.welcome_overlay.raise_()
        if hasattr(self, "tutorial_overlay"):
            self.tutorial_overlay.setGeometry(parent.rect())
            if self.tutorial_overlay.isVisible():
                self.tutorial_overlay.raise_()
        self._position_toast()
        if hasattr(self, "channels_grid"):
            self._schedule_channel_grid_columns()
        if hasattr(self, "followers_grid"):
            self._schedule_followers_render()
        if hasattr(self, "drops_grid"):
            QTimer.singleShot(0, self._update_drops_card_widths)
        if self._tutorial_active and self.tutorial_overlay.isVisible():
            QTimer.singleShot(50, self._update_tutorial_spotlights)

    def eventFilter(self, watched, event):
        if event.type() == QEvent.Type.KeyPress and event.key() == Qt.Key.Key_Escape:
            if self._tutorial_active or (hasattr(self, "welcome_overlay") and self.welcome_overlay.isVisible()):
                event.accept()
                return True
        return super().eventFilter(watched, event)

    def closeEvent(self, event):
        if self._tutorial_active or (hasattr(self, "welcome_overlay") and self.welcome_overlay.isVisible()):
            event.ignore()
            return
        if self.latest_state.get("app_settings", {}).get("minimize_to_tray") and self.tray and self.tray.isVisible():
            self.hide()
            event.ignore()
            return
        event.accept()
        self._shutdown_and_exit()


def main():
    restore_after_update = "--restore-window" in sys.argv[1:]
    if restore_after_update:
        sys.argv = [sys.argv[0]] + [value for value in sys.argv[1:] if value != "--restore-window"]
    if not acquire_single_instance():
        return
    if not getattr(sys, "frozen", False):
        generate_ui_sounds(Path(__file__).resolve().parent / "assets" / "sounds")
    QApplication.setAttribute(Qt.ApplicationAttribute.AA_UseHighDpiPixmaps, True)
    app = QApplication(sys.argv)
    app.setApplicationName(APP_TITLE)
    if APP_ICON_FILE.is_file():
        app.setWindowIcon(QIcon(str(APP_ICON_FILE)))
    app.setQuitOnLastWindowClosed(False)
    window = MainWindow()
    window.showNormal()
    window.show()
    if restore_after_update:
        QTimer.singleShot(150, window._activate_after_update)
        QTimer.singleShot(650, window._activate_after_update)
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
