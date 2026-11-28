"""Ejecuta las acciones del catálogo: abrir, buscar y cerrar.

Nunca se usa la consola (shell): los ejecutables y argumentos salen del
catálogo, y el texto de búsqueda siempre se codifica para URL.
"""
import logging
import os
import subprocess
import sys
import webbrowser
from urllib.parse import quote

from brinco.actions.catalog import BY_NAME, ActionType

log = logging.getLogger(__name__)


def _open_target(target: str, args=None):
    """Abre un programa, URL o protocolo con el mecanismo nativo del sistema."""
    if sys.platform == "win32":
        # ShellExecute: encuentra apps como msedge.exe y entiende "ms-settings:".
        os.startfile(target, arguments=" ".join(args or []))
    elif target.startswith(("http://", "https://")):
        webbrowser.open(target)
    else:
        log.warning("Acción solo disponible en Windows: %s", target)


def build_search_url(name: str, query: str = "") -> str:
    action = BY_NAME[name]
    query = (query or "").strip()
    if not query and action.home_url:
        return action.home_url
    return action.target.replace("{q}", quote(query, safe=""))


def run(name: str, query: str = "") -> bool:
    """Ejecuta una acción por nombre. Devuelve False si no existe o falla."""
    action = BY_NAME.get(name)
    if action is None:
        return False
    try:
        if action.type == ActionType.SEARCH:
            _open_target(build_search_url(name, query))
        else:
            _open_target(action.target, action.args)
        return True
    except OSError as error:
        log.error("No se pudo ejecutar %s: %s", name, error)
        return False


def close(name: str) -> bool:
    """Cierra TODAS las ventanas del programa (taskkill /IM). Solo programas cerrables."""
    action = BY_NAME.get(name)
    if action is None or action.type != ActionType.PROGRAM or not action.closable:
        return False
    if sys.platform != "win32":
        return False
    subprocess.Popen(["taskkill", "/IM", action.target, "/F"],
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                     creationflags=subprocess.CREATE_NO_WINDOW)
    return True
