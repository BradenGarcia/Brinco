"""Catálogo cerrado de las 45 acciones que Brinco puede ejecutar.

Es una tabla de datos: para agregar una acción nueva basta con sumar una
línea acá. La IA solo puede *elegir* nombres de esta lista; nunca manda
comandos ni URLs propias.

Tipos:
    PROGRAM -> abre un ejecutable del sistema (se puede cerrar).
    LINK    -> abre una URL o protocolo fijo.
    SEARCH  -> abre un sitio con una búsqueda opcional ({q} = texto buscado).
"""
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Optional


class ActionType(str, Enum):
    PROGRAM = "programa"
    LINK = "enlace"
    SEARCH = "busqueda"


@dataclass(frozen=True)
class Action:
    name: str
    type: ActionType
    target: str                     # ejecutable, URL fija o plantilla de búsqueda
    description: str
    args: List[str] = field(default_factory=list)
    home_url: Optional[str] = None  # solo búsquedas: URL si no hay texto
    closable: bool = True           # solo programas


def program(name, exe, description, args=None, closable=True):
    return Action(name, ActionType.PROGRAM, exe, description, args or [], closable=closable)


def link(name, url, description):
    return Action(name, ActionType.LINK, url, description)


def search(name, template, home_url, description):
    return Action(name, ActionType.SEARCH, template, description, home_url=home_url)


ACTIONS: List[Action] = [
    # --- Programas (12) ---
    program("calculadora", "calc.exe", "Calculadora"),
    program("notas", "notepad.exe", "Bloc de notas"),
    # explorer.exe y rundll32.exe son procesos del sistema: nunca se cierran.
    program("explorador", "explorer.exe", "Explorador de archivos", closable=False),
    program("navegador", "msedge.exe", "Navegador"),
    program("paint", "mspaint.exe", "Paint"),
    program("wordpad", "write.exe", "WordPad"),
    program("panelControl", "control.exe", "Panel de control"),
    program("administradorTareas", "taskmgr.exe", "Administrador de tareas"),
    program("papelera", "explorer.exe", "Papelera de reciclaje", ["shell:RecycleBinFolder"], closable=False),
    program("bloquearPantalla", "rundll32.exe", "Bloquear la sesión",
            ["user32.dll,LockWorkStation"], closable=False),
    program("reproductorMultimedia", "wmplayer.exe", "Reproductor multimedia"),
    program("terminal", "cmd.exe", "Consola vacía (Brinco no escribe comandos)"),

    # --- Enlaces fijos (17) ---
    link("configuracion", "ms-settings:", "Configuración de Windows"),
    link("capturadora", "ms-screenclip:", "Herramienta de recorte"),
    link("camara", "microsoft.windows.camera:", "Cámara (siempre visible)"),
    link("correo", "https://mail.google.com", "Gmail"),
    link("correoOutlook", "https://outlook.com", "Outlook"),
    link("calendario", "https://calendar.google.com", "Google Calendar"),
    link("whatsapp", "https://web.whatsapp.com", "WhatsApp Web (vos mandás el mensaje)"),
    link("drive", "https://drive.google.com", "Google Drive"),
    link("documentos", "https://docs.new", "Nuevo Google Doc"),
    link("hojaCalculo", "https://sheets.new", "Nueva Google Sheet"),
    link("presentacion", "https://slides.new", "Nueva Google Slides"),
    link("oneDrive", "https://onedrive.live.com", "OneDrive"),
    link("reloj", "ms-clock:", "Reloj y alarmas"),
    link("fotos", "ms-photos:", "Fotos de Windows"),
    link("instagram", "https://www.instagram.com", "Instagram"),
    link("facebook", "https://www.facebook.com", "Facebook"),
    link("discord", "https://discord.com/app", "Discord Web"),

    # --- Búsquedas (16) ---
    search("youtube", "https://www.youtube.com/results?search_query={q}", "https://www.youtube.com", "YouTube"),
    search("google", "https://www.google.com/search?q={q}", "https://www.google.com", "Google"),
    search("wikipedia", "https://es.wikipedia.org/wiki/Special:Search?search={q}", "https://es.wikipedia.org", "Wikipedia"),
    search("maps", "https://www.google.com/maps/search/{q}", "https://www.google.com/maps", "Google Maps"),
    search("github", "https://github.com/search?q={q}", "https://github.com", "GitHub"),
    search("traductor", "https://translate.google.com/?text={q}", "https://translate.google.com", "Google Traductor"),
    search("clima", "https://www.google.com/search?q=clima%20{q}", None, "Clima"),
    search("noticias", "https://news.google.com/search?q={q}", "https://news.google.com", "Google Noticias"),
    search("spotify", "https://open.spotify.com/search/{q}", "https://open.spotify.com", "Spotify"),
    search("amazon", "https://www.amazon.com/s?k={q}", "https://www.amazon.com", "Amazon"),
    search("netflix", "https://www.netflix.com/search?q={q}", "https://www.netflix.com", "Netflix"),
    search("twitch", "https://www.twitch.tv/search?term={q}", "https://www.twitch.tv", "Twitch"),
    search("twitter", "https://twitter.com/search?q={q}", "https://twitter.com", "X / Twitter"),
    search("reddit", "https://www.reddit.com/search/?q={q}", "https://www.reddit.com", "Reddit"),
    search("linkedin", "https://www.linkedin.com/search/results/all/?keywords={q}", "https://www.linkedin.com", "LinkedIn"),
    search("imdb", "https://www.imdb.com/find/?q={q}", "https://www.imdb.com", "IMDb"),
]

BY_NAME: Dict[str, Action] = {a.name: a for a in ACTIONS}

# Listas que se le pasan a la IA.
OPENABLE = [a.name for a in ACTIONS if a.type != ActionType.SEARCH]
SEARCH_SITES = [a.name for a in ACTIONS if a.type == ActionType.SEARCH]
CLOSABLE = [a.name for a in ACTIONS if a.type == ActionType.PROGRAM and a.closable]
