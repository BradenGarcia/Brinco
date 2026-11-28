"""Información del escritorio de Windows: ventana activa, ausencia y pantalla completa.

Todo devuelve valores "vacíos" en otros sistemas operativos, así la app
sigue funcionando (sin estas funciones extra).
"""
import ctypes
import os
import sys
from ctypes import wintypes
from dataclasses import dataclass
from pathlib import Path
from typing import Optional, Tuple

IS_WINDOWS = sys.platform == "win32"
PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
DWMWA_EXTENDED_FRAME_BOUNDS = 9
DWMWA_CLOAKED = 14

# Ventanas del sistema que no cuentan como "app" (escritorio, barra de tareas...).
IGNORED_CLASSES = {"Progman", "WorkerW", "Shell_TrayWnd", "Shell_SecondaryTrayWnd",
                   "NotifyIconOverflowWindow", "Windows.UI.Core.CoreWindow"}


@dataclass
class ForegroundWindow:
    app: str                          # nombre del ejecutable, ej. "chrome"
    title: str
    rect: Tuple[int, int, int, int]   # x, y, ancho, alto en píxeles físicos
    maximized: bool
    handle: int


if IS_WINDOWS:
    user32 = ctypes.windll.user32
    kernel32 = ctypes.windll.kernel32
    dwmapi = ctypes.windll.dwmapi

    class LASTINPUTINFO(ctypes.Structure):
        _fields_ = [("cbSize", wintypes.UINT), ("dwTime", wintypes.DWORD)]


def user_idle_seconds() -> float:
    """Segundos desde el último uso de teclado o mouse en TODA la PC."""
    if not IS_WINDOWS:
        return 0.0
    info = LASTINPUTINFO(cbSize=ctypes.sizeof(LASTINPUTINFO))
    if not user32.GetLastInputInfo(ctypes.byref(info)):
        return 0.0
    return max(0, (kernel32.GetTickCount() - info.dwTime) & 0xFFFFFFFF) / 1000


def _process_name(hwnd) -> str:
    pid = wintypes.DWORD()
    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    if pid.value == os.getpid():
        return ""
    process = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid.value)
    if not process:
        return ""
    try:
        buffer = ctypes.create_unicode_buffer(1024)
        size = wintypes.DWORD(len(buffer))
        if kernel32.QueryFullProcessImageNameW(process, 0, buffer, ctypes.byref(size)):
            return Path(buffer.value).stem
        return ""
    finally:
        kernel32.CloseHandle(process)


def _window_rect(hwnd):
    """Rectángulo visible real (sin la sombra invisible de Windows 10/11)."""
    rect = wintypes.RECT()
    if dwmapi.DwmGetWindowAttribute(hwnd, DWMWA_EXTENDED_FRAME_BOUNDS,
                                    ctypes.byref(rect), ctypes.sizeof(rect)) != 0:
        if not user32.GetWindowRect(hwnd, ctypes.byref(rect)):
            return None
    return rect.left, rect.top, rect.right - rect.left, rect.bottom - rect.top


def foreground_window() -> Optional[ForegroundWindow]:
    """La ventana que el usuario está usando, o None (escritorio, Brinco, etc.)."""
    if not IS_WINDOWS:
        return None
    try:
        hwnd = user32.GetForegroundWindow()
        if not hwnd or not user32.IsWindowVisible(hwnd) or user32.IsIconic(hwnd):
            return None
        class_name = ctypes.create_unicode_buffer(256)
        user32.GetClassNameW(hwnd, class_name, 256)
        if class_name.value in IGNORED_CLASSES:
            return None
        cloaked = wintypes.DWORD()
        dwmapi.DwmGetWindowAttribute(hwnd, DWMWA_CLOAKED, ctypes.byref(cloaked), ctypes.sizeof(cloaked))
        if cloaked.value:
            return None
        app = _process_name(hwnd)
        rect = _window_rect(hwnd)
        if not app or not rect:
            return None
        title = ctypes.create_unicode_buffer(512)
        user32.GetWindowTextW(hwnd, title, 512)
        return ForegroundWindow(app=app, title=title.value, rect=rect,
                                maximized=bool(user32.IsZoomed(hwnd)), handle=int(hwnd))
    except (OSError, AttributeError):
        return None
