# Sound Manager
# ==============
# A system-level audio controller built with PyQt6 and pycaw.
#
# Project Structure:
#   Sound Manager/
#   └── audio_manager.py  <-- this file
#
# Dependencies: run in CMD:
#   python -m pip install PyQt6 pycaw comtypes sounddevice psutil
#
# Run with administrator privileges for full system-hook access.

import sys
import subprocess
from pathlib import Path

# ── Dependency bootstrap ──────────────────────────────────────────────────────
# Installs any missing package automatically on first run.
REQUIRED = {
    "comtypes": "comtypes",
    "pycaw": "pycaw",
    "psutil": "psutil",
    "PyQt6": "PyQt6",
    "sounddevice": "sounddevice",
    "winappaudiorouter": "winappaudiorouter",
    "pywin32": "pywin32",
}


def _python_cmd() -> list[str]:
    exe = Path(sys.executable or "")
    if exe.name.lower() == "python.exe" and "WindowsApps" in str(exe):
        return ["py", "-3"]
    return [sys.executable]


_missing = []
for module, pkg in REQUIRED.items():
    try:
        __import__(module)
    except ImportError:
        _missing.append(pkg)

if _missing:
    print(f"[Sound Manager] Installing missing packages: {', '.join(_missing)}")
    subprocess.check_call(
        _python_cmd() + ["-m", "pip", "install", "--quiet"] + _missing
    )
    print("[Sound Manager] Packages installed — continuing startup...")

# ── Standard imports (safe after bootstrap) ───────────────────────────────────
import math
import psutil
from ctypes import cast, POINTER

try:
    import comtypes
    from comtypes import CLSCTX_ALL

    # CoInitialize / CoUninitialize live on the module itself
    CoInitialize = comtypes.CoInitialize
    CoUninitialize = comtypes.CoUninitialize
except ImportError as e:
    print(f"[Sound Manager] FATAL: comtypes could not be imported after install attempt.\n"
          f"  Run manually: {' '.join(_python_cmd())} -m pip install comtypes\n  Error: {e}")
    sys.exit(1)

try:
    from pycaw.pycaw import (
        AudioUtilities,
        IAudioEndpointVolume,
        ISimpleAudioVolume,
        EDataFlow,
        ERole,
    )
except ImportError as e:
    print(f"[Sound Manager] FATAL: pycaw could not be imported.\n"
          f"  Run manually: {' '.join(_python_cmd())} -m pip install pycaw\n  Error: {e}")
    sys.exit(1)

try:
    import winappaudiorouter as war
except ImportError as e:
    print(f"[Sound Manager] FATAL: winappaudiorouter could not be imported.\n"
          f"  Run manually: {' '.join(_python_cmd())} -m pip install winappaudiorouter\n  Error: {e}")
    sys.exit(1)

from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QTabWidget, QLabel, QSlider, QComboBox, QPushButton, QScrollArea,
    QFrame, QSizePolicy, QCheckBox, QSplitter, QListWidget, QListWidgetItem,
    QSpacerItem, QGraphicsDropShadowEffect, QMessageBox,
)
from PyQt6.QtCore import (
    Qt, QTimer, QThread, pyqtSignal, QSize, QPropertyAnimation,
    QEasingCurve, QPoint,
)
from PyQt6.QtGui import (
    QColor, QFont, QFontDatabase, QPalette, QIcon, QPainter,
    QLinearGradient, QRadialGradient, QPixmap, QPen, QBrush,
)

# ──────────────────────────────────────────────────────────────────────────────
# COLOUR PALETTE
# ──────────────────────────────────────────────────────────────────────────────
C = {
    "bg": "#0d0f14",
    "surface": "#141720",
    "surface2": "#1c2030",
    "border": "#252a3a",
    "accent": "#4f8ef7",
    "accent_dim": "#2a4a8a",
    "accent2": "#7c3aed",
    "green": "#22c55e",
    "red": "#ef4444",
    "amber": "#f59e0b",
    "text": "#e2e8f0",
    "text_dim": "#64748b",
    "text_muted": "#334155",
    "slider_bg": "#1e2535",
    "slider_fill": "#4f8ef7",
}

DARK_STYLE = f"""
QMainWindow, QWidget {{
    background-color: {C['bg']};
    color: {C['text']};
    font-family: "Segoe UI", "SF Pro Display", Arial;
    font-size: 13px;
}}

QTabWidget::pane {{
    border: 1px solid {C['border']};
    border-radius: 8px;
    background-color: {C['surface']};
    margin-top: -1px;
}}

QTabBar::tab {{
    background-color: {C['bg']};
    color: {C['text_dim']};
    border: 1px solid {C['border']};
    border-bottom: none;
    padding: 10px 24px;
    border-top-left-radius: 8px;
    border-top-right-radius: 8px;
    margin-right: 4px;
    font-size: 13px;
    font-weight: 500;
}}

QTabBar::tab:selected {{
    background-color: {C['surface']};
    color: {C['accent']};
    border-bottom: 2px solid {C['accent']};
}}

QTabBar::tab:hover:!selected {{
    background-color: {C['surface2']};
    color: {C['text']};
}}

QScrollArea {{
    border: none;
    background-color: transparent;
}}

QScrollBar:vertical {{
    background: {C['surface']};
    width: 6px;
    border-radius: 3px;
}}

QScrollBar::handle:vertical {{
    background: {C['border']};
    border-radius: 3px;
    min-height: 20px;
}}

QScrollBar::handle:vertical:hover {{
    background: {C['accent_dim']};
}}

QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
    height: 0;
}}

QComboBox {{
    background-color: {C['surface2']};
    border: 1px solid {C['border']};
    border-radius: 6px;
    padding: 6px 12px;
    color: {C['text']};
    min-width: 160px;
}}

QComboBox:hover {{
    border-color: {C['accent_dim']};
}}

QComboBox::drop-down {{
    border: none;
    width: 24px;
}}

QComboBox::down-arrow {{
    image: none;
    border-left: 4px solid transparent;
    border-right: 4px solid transparent;
    border-top: 6px solid {C['text_dim']};
    margin-right: 6px;
}}

QComboBox QAbstractItemView {{
    background-color: {C['surface2']};
    border: 1px solid {C['border']};
    selection-background-color: {C['accent_dim']};
    color: {C['text']};
    outline: none;
}}

QPushButton {{
    background-color: {C['surface2']};
    border: 1px solid {C['border']};
    border-radius: 6px;
    padding: 7px 16px;
    color: {C['text']};
    font-weight: 500;
}}

QPushButton:hover {{
    background-color: {C['accent_dim']};
    border-color: {C['accent']};
    color: {C['accent']};
}}

QPushButton:pressed {{
    background-color: {C['accent']};
    color: white;
}}

QPushButton#primary {{
    background-color: {C['accent']};
    border-color: {C['accent']};
    color: white;
}}

QPushButton#primary:hover {{
    background-color: #6ba3ff;
}}

QPushButton#danger {{
    background-color: transparent;
    border-color: {C['red']};
    color: {C['red']};
}}

QPushButton#danger:hover {{
    background-color: {C['red']};
    color: white;
}}

QCheckBox {{
    spacing: 8px;
    color: {C['text_dim']};
}}

QCheckBox::indicator {{
    width: 16px;
    height: 16px;
    border-radius: 4px;
    border: 1px solid {C['border']};
    background-color: {C['surface2']};
}}

QCheckBox::indicator:checked {{
    background-color: {C['accent']};
    border-color: {C['accent']};
}}

QLabel#header {{
    font-size: 11px;
    font-weight: 600;
    color: {C['text_dim']};
    letter-spacing: 1.5px;
    text-transform: uppercase;
}}

QLabel#session_name {{
    font-weight: 600;
    color: {C['text']};
    font-size: 13px;
}}

QLabel#vol_pct {{
    font-size: 12px;
    color: {C['text_dim']};
    min-width: 36px;
}}

QFrame#card {{
    background-color: {C['surface']};
    border: 1px solid {C['border']};
    border-radius: 10px;
    padding: 2px;
}}

QFrame#card:hover {{
    border-color: {C['accent_dim']};
}}

QFrame#divider {{
    background-color: {C['border']};
    max-height: 1px;
    min-height: 1px;
}}

QSlider::groove:horizontal {{
    height: 4px;
    background: {C['slider_bg']};
    border-radius: 2px;
}}

QSlider::sub-page:horizontal {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 {C['accent2']}, stop:1 {C['accent']});
    border-radius: 2px;
}}

QSlider::handle:horizontal {{
    background: {C['text']};
    border: 2px solid {C['accent']};
    width: 14px;
    height: 14px;
    margin: -5px 0;
    border-radius: 7px;
}}

QSlider::handle:horizontal:hover {{
    background: {C['accent']};
    border-color: white;
}}

QListWidget {{
    background-color: transparent;
    border: none;
    outline: none;
}}

QListWidget::item {{
    padding: 4px 0;
    border-radius: 6px;
}}

QListWidget::item:selected {{
    background-color: {C['accent_dim']};
}}
"""


# ──────────────────────────────────────────────────────────────────────────────
# AUDIO WORKER  (runs in background thread)
# ──────────────────────────────────────────────────────────────────────────────
class AudioWorker(QThread):
    """Polls pycaw every second and emits updated session/device data."""

    sessions_updated = pyqtSignal(list)  # list[dict]
    devices_updated = pyqtSignal(list, list)  # outputs, inputs
    input_apps_updated = pyqtSignal(list)  # list[dict]

    def __init__(self):
        super().__init__()
        self._running = True

    def run(self):
        print("[Audio Worker] Thread started")
        try:
            CoInitialize()
            print("[Audio Worker] COM initialized")
        except Exception as e:
            print(f"[Audio Worker] Error initializing COM: {e}")

        try:
            iteration = 0
            while self._running:
                iteration += 1
                print(f"\n[Audio Worker] === Poll iteration {iteration} ===")

                try:
                    sessions = self._get_sessions()
                    outputs, inputs = self._get_devices()
                    input_apps = self._get_input_apps()

                    self.sessions_updated.emit(sessions)
                    self.devices_updated.emit(outputs, inputs)
                    self.input_apps_updated.emit(input_apps)

                    print(
                        f"[Audio Worker] Emitted: {len(sessions)} sessions, {len(outputs)} outputs, {len(inputs)} inputs, {len(input_apps)} input apps")
                except Exception as e:
                    print(f"[Audio Worker] Error in poll iteration: {e}")
                    import traceback
                    traceback.print_exc()

                self.msleep(1200)
        finally:
            try:
                CoUninitialize()
                print("[Audio Worker] COM uninitialized")
            except Exception as e:
                print(f"[Audio Worker] Error uninitializing COM: {e}")

    def stop(self):
        self._running = False
        self.wait()

    # ── helpers ──────────────────────────────────────────────────────────────
    @staticmethod
    def _get_enriched_name(process_obj) -> str:
        """Get a better display name for processes like javaw, conhost, etc."""
        base_name = process_obj.name().replace(".exe", "")

        try:
            # Get command line
            cmd_line = ""
            try:
                cmd_line = " ".join(process_obj.cmdline())
            except:
                pass

            # ═══ Minecraft detection (Java) ═══
            if base_name.lower() == "javaw":
                # Look for .minecraft folder in command line
                if ".minecraft" in cmd_line:
                    # Try to extract version from path like: .minecraft\versions\1.20.1\
                    import re
                    match = re.search(r'\.minecraft[\\\/]versions[\\\/]([^\\\/]+)', cmd_line)
                    if match:
                        version = match.group(1)
                        print(f"[Audio Worker] Detected Minecraft version {version} from path")
                        return f"javaw / Minecraft [{version}]"

                    # Fallback: try window title
                    try:
                        import win32gui
                        import win32process

                        def find_window(hwnd, pids):
                            try:
                                _, pid = win32process.GetWindowThreadProcessId(hwnd)
                                if pid == process_obj.pid:
                                    title = win32gui.GetWindowText(hwnd)
                                    if "minecraft" in title.lower() or "★" in title:
                                        pids.append(title)
                            except:
                                pass
                            return True

                        titles = []
                        win32gui.EnumWindows(find_window, titles)
                        if titles:
                            title = titles[0]
                            # Extract version like "Minecraft* 1.20.1"
                            ver_match = re.search(r'(\d+\.\d+(?:\.\d+)?)', title)
                            if ver_match:
                                version = ver_match.group(1)
                                print(f"[Audio Worker] Detected Minecraft version {version} from window title")
                                return f"javaw / Minecraft [{version}]"
                    except Exception as e:
                        print(f"[Audio Worker] Could not get Minecraft version from window: {e}")

                    print(f"[Audio Worker] Detected Minecraft but version unknown")
                    return "javaw / Minecraft [unknown]"

        except Exception as e:
            print(f"[Audio Worker] Error enriching name for {base_name}: {e}")

        return base_name

    @staticmethod
    def _get_sessions() -> list:
        results = []
        try:
            sessions = AudioUtilities.GetAllSessions()
            print(f"[Audio Worker] Found {len(sessions)} total sessions")

            for s in sessions:
                try:
                    if s.Process is None:
                        print(f"[Audio Worker] Skipping session with no process")
                        continue

                    pid = s.Process.pid
                    name = AudioWorker._get_enriched_name(s.Process)
                    print(f"[Audio Worker] Processing session: {name} (PID {pid})")

                    try:
                        routed = war.get_app_output_device(process_id=pid)
                    except Exception as e:
                        print(f"[Audio Worker] Could not get routed device for {name}: {e}")
                        routed = {}

                    try:
                        vol_iface = s._ctl.QueryInterface(ISimpleAudioVolume)
                        vol = vol_iface.GetMasterVolume()
                        mute = vol_iface.GetMute()

                        results.append({
                            "pid": pid,
                            "name": name,
                            "volume": round(vol * 100),
                            "muted": bool(mute),
                            "routed_device_name": routed.get(pid) if routed else None,
                            "session": s,
                        })
                        print(f"[Audio Worker] ✓ Added {name} to results")
                    except Exception as e:
                        print(f"[Audio Worker] Error querying audio volume for {name}: {e}")

                except Exception as e:
                    print(f"[Audio Worker] Error processing session: {e}")

        except Exception as e:
            print(f"[Audio Worker] FATAL ERROR getting sessions: {e}")
            import traceback
            traceback.print_exc()

        print(f"[Audio Worker] Returning {len(results)} sessions")
        return results

    @staticmethod
    def _get_devices() -> tuple:
        outputs, inputs = [], []
        try:
            for dev in war.list_output_devices():
                outputs.append({"id": dev.id, "name": dev.name})
            print(f"[Audio Worker] Found {len(outputs)} output devices")
        except Exception as e:
            print(f"[Audio Worker] Error listing output devices: {e}")

        try:
            for dev in war.list_input_devices():
                inputs.append({"id": dev.id, "name": dev.name})
            print(f"[Audio Worker] Found {len(inputs)} input devices")
        except Exception as e:
            print(f"[Audio Worker] Error listing input devices: {e}")

        return outputs, inputs

    @staticmethod
    def _get_input_apps() -> list:
        results = []
        try:
            routed_by_pid = {}
            sessions_found = 0
            for session in war.list_input_sessions():
                sessions_found += 1
                pid = getattr(session, "process_id", 0) or 0
                process_name = getattr(session, "process_name", None)
                if pid <= 0 or not process_name:
                    continue
                if pid not in routed_by_pid:
                    try:
                        routed_by_pid[pid] = war.get_app_input_device(process_id=pid)
                    except Exception as e:
                        print(f"[Audio Worker] Could not get input device for {process_name}: {e}")
                        routed_by_pid[pid] = {}
                persisted = routed_by_pid[pid]
                results.append({
                    "pid": pid,
                    "name": process_name.replace(".exe", ""),
                    "process_name": process_name,
                    "active_device_id": getattr(session, "device_id", ""),
                    "active_device_name": getattr(session, "device_name", ""),
                    "routed_device_name": persisted.get(pid) if persisted else None,
                })
            print(f"[Audio Worker] Found {sessions_found} input sessions, {len(results)} valid apps")
        except Exception as e:
            print(f"[Audio Worker] Error listing input apps: {e}")
            import traceback
            traceback.print_exc()
            return []

        deduped = {}
        for app in results:
            deduped[app["pid"]] = app
        return sorted(deduped.values(), key=lambda app: app["name"].lower())


# ──────────────────────────────────────────────────────────────────────────────
# SESSION CARD
# ──────────────────────────────────────────────────────────────────────────────
class SessionCard(QFrame):
    volume_changed = pyqtSignal(object, int)  # session obj, new_vol 0-100
    mute_toggled = pyqtSignal(object, bool)
    route_changed = pyqtSignal(int, object)  # pid, device_id|None

    def __init__(self, session_data: dict, output_devices: list, parent=None):
        super().__init__(parent)
        self.setObjectName("card")
        self._session = session_data["session"]
        self._pid = session_data["pid"]
        self._name = session_data["name"]
        self._devices = output_devices
        self._routed_device_name = session_data.get("routed_device_name")
        self._building = True

        self._build(session_data)
        self._building = False

    def _build(self, d: dict):
        root = QVBoxLayout(self)
        root.setContentsMargins(14, 12, 14, 12)
        root.setSpacing(10)

        # ── top row ──────────────────────────────────────────────────────────
        top = QHBoxLayout()
        top.setSpacing(10)

        # coloured dot
        dot = QLabel("●")
        dot.setStyleSheet(f"color: {C['green']}; font-size: 9px;")
        top.addWidget(dot)

        # process name
        name_lbl = QLabel(self._name)
        name_lbl.setObjectName("session_name")
        top.addWidget(name_lbl, 1)

        # PID badge
        pid_lbl = QLabel(f"PID {self._pid}")
        pid_lbl.setStyleSheet(
            f"font-size: 10px; color: {C['text_muted']}; "
            f"background: {C['surface2']}; border-radius: 4px; padding: 2px 6px;"
        )
        top.addWidget(pid_lbl)

        # mute btn
        self._mute_btn = QPushButton("🔇" if d["muted"] else "🔊")
        self._mute_btn.setFixedSize(30, 30)
        self._mute_btn.setToolTip("Toggle mute")
        self._mute_btn.setStyleSheet(
            f"QPushButton {{ background: {C['surface2']}; border: 1px solid {C['border']}; "
            f"border-radius: 6px; font-size: 14px; }} "
            f"QPushButton:hover {{ background: {C['accent_dim']}; }}"
        )
        self._mute_btn.clicked.connect(self._on_mute)
        top.addWidget(self._mute_btn)

        root.addLayout(top)

        # ── volume row ───────────────────────────────────────────────────────
        vol_row = QHBoxLayout()
        vol_row.setSpacing(10)

        self._slider = QSlider(Qt.Orientation.Horizontal)
        self._slider.setRange(0, 100)
        self._slider.setValue(d["volume"])
        self._slider.valueChanged.connect(self._on_volume)
        vol_row.addWidget(self._slider, 1)

        self._vol_lbl = QLabel(f"{d['volume']}%")
        self._vol_lbl.setObjectName("vol_pct")
        self._vol_lbl.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        vol_row.addWidget(self._vol_lbl)

        root.addLayout(vol_row)

        # ── override row ─────────────────────────────────────────────────────
        ovr_row = QHBoxLayout()
        ovr_row.setSpacing(8)

        route_lbl = QLabel("Route to:")
        route_lbl.setStyleSheet(f"color: {C['text_dim']};")
        ovr_row.addWidget(route_lbl)

        self._dev_combo = QComboBox()
        self._dev_combo.setToolTip("Select which output device this app should use")
        ovr_row.addWidget(self._dev_combo, 1)

        self._dev_combo.currentIndexChanged.connect(self._on_route_selected)
        self.update_output_devices(self._devices, self._routed_device_name)
        root.addLayout(ovr_row)

    def update_data(self, d: dict):
        self._building = True
        self._slider.setValue(d["volume"])
        self._vol_lbl.setText(f"{d['volume']}%")
        self._mute_btn.setText("🔇" if d["muted"] else "🔊")
        routed_device_name = d.get("routed_device_name")
        if routed_device_name != self._routed_device_name:
            self._routed_device_name = routed_device_name
            self.update_output_devices(self._devices, self._routed_device_name)
        self._building = False

    def update_output_devices(self, output_devices: list, routed_device_name: str | None = None):
        self._devices = output_devices
        self._building = True
        if hasattr(self, "_dev_combo"):
            self._dev_combo.clear()
            self._dev_combo.addItem("System Default", "")
            for dev in self._devices:
                self._dev_combo.addItem(dev["name"], dev["id"])

            idx = 0
            if routed_device_name:
                for i in range(1, self._dev_combo.count()):
                    if self._dev_combo.itemText(i) == routed_device_name:
                        idx = i
                        break
            if self._dev_combo.count():
                self._dev_combo.setCurrentIndex(idx)
        self._building = False

    # ── internal slots ───────────────────────────────────────────────────────
    def _on_volume(self, val: int):
        if self._building:
            return
        self._vol_lbl.setText(f"{val}%")
        self.volume_changed.emit(self._session, val)

    def _on_mute(self):
        muted = self._mute_btn.text() == "🔊"  # about to mute
        self._mute_btn.setText("🔇" if muted else "🔊")
        self.mute_toggled.emit(self._session, muted)

    def _on_route_selected(self, _index: int):
        if self._building:
            return
        self.route_changed.emit(self._pid, self._dev_combo.currentData())


# ──────────────────────────────────────────────────────────────────────────────
# OUTPUT TAB
# ──────────────────────────────────────────────────────────────────────────────
class OutputTab(QWidget):
    def __init__(self):
        super().__init__()
        self._cards: dict[int, SessionCard] = {}  # pid → card
        self._devices: list = []
        self._route_overrides: dict[int, dict] = {}
        self._build()

    def _build(self):
        root = QHBoxLayout(self)
        root.setContentsMargins(16, 16, 16, 16)
        root.setSpacing(16)

        # ── LEFT: sessions ───────────────────────────────────────────────────
        left = QVBoxLayout()
        left.setSpacing(10)

        lbl = QLabel("ACTIVE SESSIONS")
        lbl.setObjectName("header")
        left.addWidget(lbl)

        self._no_sessions = QLabel("No active audio sessions detected.")
        self._no_sessions.setStyleSheet(f"color: {C['text_muted']}; padding: 20px 0;")
        self._no_sessions.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self._scroll_area = QScrollArea()
        self._scroll_area.setWidgetResizable(True)
        self._scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        self._sessions_container = QWidget()
        self._sessions_layout = QVBoxLayout(self._sessions_container)
        self._sessions_layout.setContentsMargins(0, 0, 0, 0)
        self._sessions_layout.setSpacing(8)
        self._sessions_layout.addWidget(self._no_sessions)
        self._sessions_layout.addStretch()

        self._scroll_area.setWidget(self._sessions_container)
        left.addWidget(self._scroll_area, 1)

        # global volume
        divider = QFrame()
        divider.setObjectName("divider")
        left.addWidget(divider)

        gvol_row = QHBoxLayout()
        gvol_row.addWidget(QLabel("🔊  System Volume"))
        self._global_slider = QSlider(Qt.Orientation.Horizontal)
        self._global_slider.setRange(0, 100)
        self._global_slider.valueChanged.connect(self._on_global_volume)
        self._global_vol_lbl = QLabel("–")
        self._global_vol_lbl.setObjectName("vol_pct")
        gvol_row.addWidget(self._global_slider, 1)
        gvol_row.addWidget(self._global_vol_lbl)
        left.addLayout(gvol_row)
        self._init_global_volume()

        # ── RIGHT: devices ───────────────────────────────────────────────────
        right = QVBoxLayout()
        right.setSpacing(10)

        lbl2 = QLabel("OUTPUT DEVICES")
        lbl2.setObjectName("header")
        right.addWidget(lbl2)

        self._device_list = QListWidget()
        self._device_list.setStyleSheet(
            f"QListWidget {{ background: {C['surface']}; border: 1px solid {C['border']}; "
            f"border-radius: 8px; padding: 6px; }}"
            f"QListWidget::item {{ padding: 8px 10px; border-radius: 6px; color: {C['text']}; }}"
            f"QListWidget::item:selected {{ background: {C['accent_dim']}; color: {C['accent']}; }}"
        )
        right.addWidget(self._device_list, 1)

        self._set_default_btn = QPushButton("Set as Default")
        self._set_default_btn.setObjectName("primary")
        self._set_default_btn.clicked.connect(self._on_set_default)
        right.addWidget(self._set_default_btn)

        self._refresh_btn = QPushButton("↻  Refresh Devices")
        self._refresh_btn.clicked.connect(self._refresh)
        right.addWidget(self._refresh_btn)

        # splitter
        left_w = QWidget();
        left_w.setLayout(left)
        right_w = QWidget();
        right_w.setLayout(right)
        right_w.setMaximumWidth(280)

        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.addWidget(left_w)
        splitter.addWidget(right_w)
        splitter.setStretchFactor(0, 2)
        splitter.setStretchFactor(1, 1)
        splitter.setStyleSheet("QSplitter::handle { background: transparent; }")

        root.addWidget(splitter)

    # ── public API ───────────────────────────────────────────────────────────
    def update_sessions(self, sessions: list):
        for s in sessions:
            override = self._route_overrides.get(s["pid"])
            if override:
                s["routed_device_name"] = override.get("name")

        current_pids = {s["pid"] for s in sessions}

        # remove stale cards
        for pid in list(self._cards.keys()):
            if pid not in current_pids:
                card = self._cards.pop(pid)
                self._sessions_layout.removeWidget(card)
                card.deleteLater()
                self._route_overrides.pop(pid, None)

        # add / update
        for s in sessions:
            pid = s["pid"]
            if pid in self._cards:
                self._cards[pid].update_data(s)
            else:
                card = SessionCard(s, self._devices)
                card.volume_changed.connect(self._apply_volume)
                card.mute_toggled.connect(self._apply_mute)
                card.route_changed.connect(self._apply_route)
                self._sessions_layout.insertWidget(
                    self._sessions_layout.count() - 1, card
                )
                self._cards[pid] = card

        self._no_sessions.setVisible(len(sessions) == 0)

    def update_devices(self, outputs: list):
        self._devices = outputs
        self._device_list.clear()
        for dev in outputs:
            item = QListWidgetItem(f"🔊  {dev['name']}")
            item.setData(Qt.ItemDataRole.UserRole, dev["id"])
            self._device_list.addItem(item)
        for card in self._cards.values():
            card.update_output_devices(self._devices, getattr(card, "_routed_device_name", None))

    # ── private ──────────────────────────────────────────────────────────────
    def _init_global_volume(self):
        try:
            devices = AudioUtilities.GetSpeakers()
            iface = devices.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
            self._master_vol = cast(iface, POINTER(IAudioEndpointVolume))
            vol = round(self._master_vol.GetMasterVolumeLevelScalar() * 100)
            self._global_slider.setValue(vol)
            self._global_vol_lbl.setText(f"{vol}%")
        except Exception:
            self._master_vol = None
            self._global_slider.setEnabled(False)
            self._global_vol_lbl.setText("N/A")

    def _on_global_volume(self, val: int):
        self._global_vol_lbl.setText(f"{val}%")
        if self._master_vol:
            try:
                self._master_vol.SetMasterVolumeLevelScalar(val / 100, None)
            except Exception:
                pass

    @staticmethod
    def _apply_volume(session, vol: int):
        try:
            iface = session._ctl.QueryInterface(ISimpleAudioVolume)
            iface.SetMasterVolume(vol / 100, None)
        except Exception:
            pass

    @staticmethod
    def _apply_mute(session, muted: bool):
        try:
            iface = session._ctl.QueryInterface(ISimpleAudioVolume)
            iface.SetMute(muted, None)
        except Exception:
            pass

    def _apply_route(self, pid: int, device_id):
        try:
            if device_id:
                selected_name = None
                for dev in self._devices:
                    if dev["id"] == device_id:
                        selected_name = dev["name"]
                        break
                self._route_overrides[pid] = {
                    "id": device_id,
                    "name": selected_name,
                }
                routed = war.set_app_output_device(process_id=pid, device=device_id)
                device_name = None
                if routed and pid in routed:
                    device_name = routed[pid].name
                if device_name and pid in self._route_overrides:
                    self._route_overrides[pid]["name"] = device_name
                if pid in self._cards:
                    final_name = self._route_overrides[pid]["name"]
                    self._cards[pid]._routed_device_name = final_name
                    self._cards[pid].update_output_devices(self._devices, final_name)
            else:
                war.clear_app_output_device(process_id=pid)
                self._route_overrides.pop(pid, None)
                if pid in self._cards:
                    self._cards[pid]._routed_device_name = None
                    self._cards[pid].update_output_devices(self._devices, None)
        except Exception as exc:
            QMessageBox.warning(
                self,
                "Output Routing",
                f"Failed to change the output device for PID {pid}.\n\n{exc}",
            )

    def _on_set_default(self):
        item = self._device_list.currentItem()
        if item:
            from PyQt6.QtWidgets import QMessageBox
            try:
                AudioUtilities.SetDefaultDevice(item.data(Qt.ItemDataRole.UserRole))
            except Exception as exc:
                QMessageBox.warning(
                    self,
                    "Set Default Device",
                    f"Failed to set the default output device.\n\n{exc}",
                )

    def _refresh(self):
        pass  # worker will emit updated devices automatically


# ──────────────────────────────────────────────────────────────────────────────
# INPUT TAB
# ──────────────────────────────────────────────────────────────────────────────
class InputTab(QWidget):
    def __init__(self):
        super().__init__()
        self._devices: list = []
        self._apps: list = []
        self._selected_pid: int | None = None
        self._building = False
        self._build()

    def _build(self):
        root = QHBoxLayout(self)
        root.setContentsMargins(16, 16, 16, 16)
        root.setSpacing(16)

        left = QVBoxLayout()
        left.setSpacing(10)

        lbl = QLabel("INPUT APPS")
        lbl.setObjectName("header")
        left.addWidget(lbl)

        self._apps_list = QListWidget()
        self._apps_list.setStyleSheet(
            f"QListWidget {{ background: {C['surface']}; border: 1px solid {C['border']}; "
            f"border-radius: 8px; padding: 6px; }}"
            f"QListWidget::item {{ padding: 10px 12px; border-radius: 6px; color: {C['text']}; }}"
            f"QListWidget::item:selected {{ background: {C['accent_dim']}; color: {C['accent']}; }}"
        )
        self._apps_list.currentRowChanged.connect(self._on_app_selected)
        left.addWidget(self._apps_list, 1)

        self._no_apps = QLabel("No apps are currently using a microphone.")
        self._no_apps.setStyleSheet(f"color: {C['text_muted']}; padding: 8px 0;")
        left.addWidget(self._no_apps)

        self._refresh_btn = QPushButton("Refresh App List")
        self._refresh_btn.clicked.connect(self._manual_refresh)
        left.addWidget(self._refresh_btn)

        right = QVBoxLayout()
        right.setSpacing(10)

        detail_lbl = QLabel("MIC ROUTING")
        detail_lbl.setObjectName("header")
        right.addWidget(detail_lbl)

        self._detail = QFrame()
        self._detail.setObjectName("card")
        self._detail.setVisible(False)
        detail_layout = QVBoxLayout(self._detail)
        detail_layout.setContentsMargins(16, 12, 16, 12)
        detail_layout.setSpacing(10)

        self._detail_name = QLabel()
        self._detail_name.setObjectName("session_name")
        detail_layout.addWidget(self._detail_name)

        self._detail_pid = QLabel()
        self._detail_pid.setStyleSheet(f"color: {C['text_dim']}; font-size: 12px;")
        detail_layout.addWidget(self._detail_pid)

        self._active_device_lbl = QLabel()
        self._active_device_lbl.setWordWrap(True)
        detail_layout.addWidget(self._active_device_lbl)

        self._routed_device_lbl = QLabel()
        self._routed_device_lbl.setWordWrap(True)
        detail_layout.addWidget(self._routed_device_lbl)

        route_row = QHBoxLayout()
        route_row.addWidget(QLabel("Input Device"))
        self._route_combo = QComboBox()
        route_row.addWidget(self._route_combo, 1)
        detail_layout.addLayout(route_row)

        btn_row = QHBoxLayout()
        self._apply_btn = QPushButton("Apply")
        self._apply_btn.setObjectName("primary")
        self._apply_btn.clicked.connect(self._apply_route)
        btn_row.addWidget(self._apply_btn)

        self._clear_btn = QPushButton("Use System Default")
        self._clear_btn.clicked.connect(self._clear_route)
        btn_row.addWidget(self._clear_btn)
        detail_layout.addLayout(btn_row)

        self._route_hint = QLabel(
            "Apps appear here automatically while they have an active microphone session."
        )
        self._route_hint.setWordWrap(True)
        self._route_hint.setStyleSheet(f"color: {C['text_dim']}; font-size: 12px;")
        detail_layout.addWidget(self._route_hint)

        right.addWidget(self._detail)
        right.addStretch()

        left_w = QWidget()
        left_w.setLayout(left)
        right_w = QWidget()
        right_w.setLayout(right)
        right_w.setMinimumWidth(360)

        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.addWidget(left_w)
        splitter.addWidget(right_w)
        splitter.setStretchFactor(0, 1)
        splitter.setStretchFactor(1, 1)
        splitter.setStyleSheet("QSplitter::handle { background: transparent; }")
        root.addWidget(splitter)

    def update_devices(self, inputs: list):
        self._devices = inputs
        self._rebuild_route_combo()

    def update_input_apps(self, apps: list):
        self._apps = apps
        current_pid = self._selected_pid

        self._apps_list.blockSignals(True)
        self._apps_list.clear()
        selected_row = -1
        for idx, app in enumerate(apps):
            item = QListWidgetItem(f"{app['name']}  (PID {app['pid']})")
            item.setData(Qt.ItemDataRole.UserRole, app["pid"])
            item.setToolTip(f"Active input: {app['active_device_name'] or 'Unknown'}")
            self._apps_list.addItem(item)
            if app["pid"] == current_pid:
                selected_row = idx
        self._apps_list.blockSignals(False)

        self._no_apps.setVisible(len(apps) == 0)

        if selected_row >= 0:
            self._apps_list.setCurrentRow(selected_row)
        elif apps:
            self._apps_list.setCurrentRow(0)
        else:
            self._selected_pid = None
            self._detail.setVisible(False)
            return

        self._refresh_selection()

    def _on_app_selected(self, row: int):
        if row < 0 or row >= len(self._apps):
            self._selected_pid = None
            self._detail.setVisible(False)
            return
        self._selected_pid = self._apps[row]["pid"]
        self._refresh_selection()

    def _manual_refresh(self):
        self.update_devices(AudioWorker._get_devices()[1])
        self.update_input_apps(AudioWorker._get_input_apps())

    def _refresh_selection(self):
        app = self._selected_app()
        if not app:
            self._detail.setVisible(False)
            return

        self._detail_name.setText(app["name"])
        self._detail_pid.setText(f"PID {app['pid']}  |  {app['process_name']}")
        self._active_device_lbl.setText(
            f"Currently capturing from: {app['active_device_name'] or 'Unknown'}"
        )
        self._routed_device_lbl.setText(
            "Saved route: "
            + (app["routed_device_name"] if app["routed_device_name"] else "System default")
        )
        self._rebuild_route_combo()
        self._detail.setVisible(True)

    def _rebuild_route_combo(self):
        app = self._selected_app()
        self._building = True
        self._route_combo.clear()
        self._route_combo.addItem("System Default", "")
        for dev in self._devices:
            self._route_combo.addItem(dev["name"], dev["id"])

        idx = 0
        if app and app["routed_device_name"]:
            for i in range(1, self._route_combo.count()):
                if self._route_combo.itemText(i) == app["routed_device_name"]:
                    idx = i
                    break
        self._route_combo.setCurrentIndex(idx)
        self._building = False

    def _apply_route(self):
        app = self._selected_app()
        if not app:
            return

        device_id = self._route_combo.currentData()
        if not device_id:
            self._clear_route()
            return

        try:
            war.set_app_input_device(process_id=app["pid"], device=device_id)
        except Exception as exc:
            QMessageBox.warning(
                self,
                "Input Routing",
                f"Failed to route {app['name']} to the selected microphone.\n\n{exc}",
            )
            return

        app["routed_device_name"] = self._route_combo.currentText()
        self._refresh_selection()

    def _clear_route(self):
        app = self._selected_app()
        if not app:
            return

        try:
            war.clear_app_input_device(process_id=app["pid"])
        except Exception as exc:
            QMessageBox.warning(
                self,
                "Input Routing",
                f"Failed to clear the saved microphone route for {app['name']}.\n\n{exc}",
            )
            return

        app["routed_device_name"] = None
        self._refresh_selection()

    def _selected_app(self) -> dict | None:
        if self._selected_pid is None:
            return None
        for app in self._apps:
            if app["pid"] == self._selected_pid:
                return app
        return None


# ──────────────────────────────────────────────────────────────────────────────
# STATUS BAR WIDGET
# ──────────────────────────────────────────────────────────────────────────────
class StatusBar(QWidget):
    def __init__(self):
        super().__init__()
        self.setFixedHeight(32)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(16, 0, 16, 0)
        layout.setSpacing(20)

        self._status = QLabel("● Live")
        self._status.setStyleSheet(f"color: {C['green']}; font-size: 12px;")
        layout.addWidget(self._status)

        self._sessions_count = QLabel("0 active sessions")
        self._sessions_count.setStyleSheet(f"color: {C['text_dim']}; font-size: 12px;")
        layout.addWidget(self._sessions_count)

        layout.addStretch()

        self._admin_lbl = QLabel()
        self._admin_lbl.setStyleSheet(f"font-size: 12px;")
        layout.addWidget(self._admin_lbl)
        self._check_admin()

    def _check_admin(self):
        try:
            import ctypes
            is_admin = ctypes.windll.shell32.IsUserAnAdmin()
        except Exception:
            is_admin = False
        if is_admin:
            self._admin_lbl.setText("🛡 Administrator")
            self._admin_lbl.setStyleSheet(f"color: {C['green']}; font-size: 12px;")
        else:
            self._admin_lbl.setText("⚠ Not Administrator")
            self._admin_lbl.setStyleSheet(f"color: {C['amber']}; font-size: 12px;")

    def set_count(self, n: int):
        self._sessions_count.setText(f"{n} active session{'s' if n != 1 else ''}")


# ──────────────────────────────────────────────────────────────────────────────
# MAIN WINDOW
# ──────────────────────────────────────────────────────────────────────────────
class AudioManagerWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Sound Manager")
        self.setMinimumSize(350, 240)
        self.resize(1020, 660)
        self.setWindowFlags(
            self.windowFlags() | Qt.WindowType.WindowStaysOnTopHint
        )
        self.setStyleSheet(DARK_STYLE)
        self._build_ui()
        self._start_worker()

    # ── UI construction ──────────────────────────────────────────────────────
    def _build_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QVBoxLayout(central)
        main_layout.setContentsMargins(12, 12, 12, 0)
        main_layout.setSpacing(0)

        # title bar area
        title_row = QHBoxLayout()
        title_row.setContentsMargins(4, 0, 4, 10)

        icon_lbl = QLabel("🎛")
        icon_lbl.setStyleSheet("font-size: 20px;")
        title_row.addWidget(icon_lbl)

        title_lbl = QLabel("Sound Manager")
        title_lbl.setStyleSheet(
            f"font-size: 16px; font-weight: 700; color: {C['text']}; margin-left: 4px;"
        )
        title_row.addWidget(title_lbl)
        title_row.addStretch()

        always_on_top = QCheckBox("Always on Top")
        always_on_top.setChecked(True)
        always_on_top.toggled.connect(self._toggle_on_top)
        title_row.addWidget(always_on_top)

        main_layout.addLayout(title_row)

        # tabs
        self._tabs = QTabWidget()
        self._output_tab = OutputTab()
        self._input_tab = InputTab()
        self._tabs.addTab(self._output_tab, "🔊  Output")
        self._tabs.addTab(self._input_tab, "🎤  Input")
        main_layout.addWidget(self._tabs, 1)

        # status bar
        divider = QFrame()
        divider.setObjectName("divider")
        main_layout.addWidget(divider)

        self._status_bar = StatusBar()
        main_layout.addWidget(self._status_bar)

    # ── worker ───────────────────────────────────────────────────────────────
    def _start_worker(self):
        self._worker = AudioWorker()
        self._worker.sessions_updated.connect(self._on_sessions)
        self._worker.devices_updated.connect(self._on_devices)
        self._worker.input_apps_updated.connect(self._on_input_apps)
        self._worker.start()

    def _on_sessions(self, sessions: list):
        self._output_tab.update_sessions(sessions)
        self._status_bar.set_count(len(sessions))

    def _on_devices(self, outputs: list, inputs: list):
        self._output_tab.update_devices(outputs)
        self._input_tab.update_devices(inputs)

    def _on_input_apps(self, apps: list):
        self._input_tab.update_input_apps(apps)

    def _toggle_on_top(self, enabled: bool):
        flags = self.windowFlags()
        if enabled:
            flags |= Qt.WindowType.WindowStaysOnTopHint
        else:
            flags &= ~Qt.WindowType.WindowStaysOnTopHint
        self.setWindowFlags(flags)
        self.show()

    # ── cleanup ──────────────────────────────────────────────────────────────
    def closeEvent(self, event):
        self._worker.stop()
        event.accept()


# ──────────────────────────────────────────────────────────────────────────────
# ENTRY POINT
# ──────────────────────────────────────────────────────────────────────────────
def main():
    print("[Sound Manager] Starting application...")

    # Request admin re-launch on Windows if not already elevated
    try:
        import ctypes
        if not ctypes.windll.shell32.IsUserAnAdmin():
            print("[Sound Manager] Not running as admin, requesting elevation...")
            python_cmd = _python_cmd()
            executable = python_cmd[0]
            params = subprocess.list2cmdline(python_cmd[1:] + sys.argv)
            ctypes.windll.shell32.ShellExecuteW(
                None, "runas", executable, params, None, 1
            )
            sys.exit(0)
    except Exception as e:
        print(f"[Sound Manager] Admin check error: {e}")
        pass  # Non-Windows or already admin

    print("[Sound Manager] Creating QApplication...")
    app = QApplication(sys.argv)
    app.setApplicationName("Sound Manager")

    # Qt 6 handles high-DPI by default; only set the attribute when available.
    if hasattr(Qt.ApplicationAttribute, "AA_UseHighDpiPixmaps"):
        app.setAttribute(Qt.ApplicationAttribute.AA_UseHighDpiPixmaps)

    print("[Sound Manager] Creating main window...")
    window = AudioManagerWindow()
    window.show()
    print("[Sound Manager] Window shown, entering event loop...")
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
