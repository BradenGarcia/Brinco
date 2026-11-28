"""Averigua qué aplicación tiene el usuario en primer plano (solo Windows)."""
import ctypes
import sys
from pathlib import Path
from typing import Optional

PROCESS_QUERY_LIMITED_INFORMATION = 0x1000


def active_app_name() -> Optional[str]:
    """Nombre del programa activo, por ejemplo "chrome" o "Code". None si no se sabe."""
    if sys.platform != "win32":
        return None
    try:
        user32, kernel32 = ctypes.windll.user32, ctypes.windll.kernel32
        hwnd = user32.GetForegroundWindow()
        if not hwnd:
            return None
        pid = ctypes.c_ulong()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        process = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid.value)
        if not process:
            return None
        try:
            buffer = ctypes.create_unicode_buffer(1024)
            size = ctypes.c_ulong(len(buffer))
            if not kernel32.QueryFullProcessImageNameW(process, 0, buffer, ctypes.byref(size)):
                return None
            return Path(buffer.value).stem
        finally:
            kernel32.CloseHandle(process)
    except (OSError, AttributeError):
        return None
