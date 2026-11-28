"""Atajo global de teclado (funciona aunque Brinco no tenga el foco). Solo Windows.

Uso: register_quit_hotkey(window.winId()) y luego, en nativeEvent de esa
ventana, llamar a is_quit_hotkey(...) para saber si se apretó el atajo.
"""
import ctypes
import sys
from ctypes import wintypes

WM_HOTKEY = 0x0312
MOD_ALT, MOD_CONTROL, MOD_NOREPEAT = 0x0001, 0x0002, 0x4000
HOTKEY_ID = 1


def register_quit_hotkey(window_id: int) -> bool:
    """Registra Ctrl+Alt+Q para la ventana dada."""
    if sys.platform != "win32":
        return False
    return bool(ctypes.windll.user32.RegisterHotKey(
        wintypes.HWND(window_id), HOTKEY_ID, MOD_CONTROL | MOD_ALT | MOD_NOREPEAT, ord("Q")))


def unregister_quit_hotkey(window_id: int):
    if sys.platform == "win32":
        ctypes.windll.user32.UnregisterHotKey(wintypes.HWND(window_id), HOTKEY_ID)


def is_quit_hotkey(event_type, message) -> bool:
    """True si el mensaje nativo de Windows es nuestro atajo."""
    if sys.platform != "win32" or event_type != b"windows_generic_MSG":
        return False
    msg = wintypes.MSG.from_address(int(message))
    return msg.message == WM_HOTKEY and msg.wParam == HOTKEY_ID
