"""Configuración central de Brinco.

Todos los números "mágicos" (tiempos, física, umbrales) viven acá, así se
pueden ajustar sin tener que buscar por todo el código.
"""
import os
from pathlib import Path

from dotenv import load_dotenv

APP_NAME = "Brinco"

# Carga el archivo .env de la raíz del proyecto (si existe).
PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")

# --- Inteligencia artificial (Groq) -----------------------------------------
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
# Modelo "inteligente" para el chat y modelo rápido/barato para reacciones y extras.
# Cada modelo tiene su propio cupo diario en Groq, así se reparte el consumo.
GROQ_MODEL = os.getenv("GROQ_MODELO") or os.getenv("GROQ_MODEL") or "openai/gpt-oss-120b"
GROQ_FAST_MODEL = os.getenv("GROQ_MODELO_RAPIDO") or "openai/gpt-oss-20b"   # datos curiosos y resúmenes
GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"
AI_TIMEOUT_S = 15
MAX_WORDS_NORMAL = 35          # largo normal de una respuesta
MAX_WORDS_EXTENDED = 100       # si le das permiso para extenderse
CHAT_HISTORY_SIZE = 12         # mensajes que recuerda de la charla actual (se guardan en disco)
EXCHANGES_PER_SUMMARY = 8      # cada cuántas charlas se actualiza la memoria larga
MAX_FACTS = 20                 # datos sobre ti que puede recordar
SHARE_WINDOW_TITLES = os.getenv("BRINCO_VER_TITULOS", "si").lower() not in ("no", "0", "false")

# --- Archivos ----------------------------------------------------------------
DATA_DIR = Path(os.getenv("APPDATA", Path.home())) / APP_NAME
MEMORY_FILE = DATA_DIR / "memory.json"
# Memoria de la versión anterior (Electron), se importa una sola vez si existe.
LEGACY_MEMORY_FILE = Path(os.getenv("APPDATA", Path.home())) / "desktop-avatar" / "memoria.json"

# --- Ventana -----------------------------------------------------------------
WINDOW_CLOSED = (95, 95)       # ancho, alto con el chat cerrado
WINDOW_OPEN = (300, 230)       # ancho, alto con chat o mensaje visible
AVATAR_SIZE = 55               # diámetro de la esfera en píxeles
TICK_MS = 16                   # ~60 cuadros por segundo

# --- Física ------------------------------------------------------------------
GRAVITY = 0.7
BOUNCE = 0.72
AIR_FRICTION = 0.995
FLOOR_FRICTION = 0.93
MAX_SPEED = 60
IDLE_FRAMES = 70               # cuadros mínimos quieto antes de saltar
CROUCH_FRAMES = 11             # cuadros "agachado" antes del salto
HOME_INSET = 90                # distancia de la "casita" a la esquina
FOLLOW_MIN, FOLLOW_MAX = 0.4, 0.9  # probabilidad de saltar hacia el cursor

# --- Tiempos de comportamiento (milisegundos) --------------------------------
DESPERATE_AFTER_MIN = 45           # minutos usando la PC sin hacerle NADA de caso
EVIL_DURATION_MS = 7_000
EMOTION_DURATION_MS = 3_000        # cuánto dura una emoción de reacción
CLICK_DEBOUNCE_MS = 250
TICKLE_HOLD_MS = 600
EVENT_GROUP_MS = 900               # junta eventos seguidos en una sola consulta a la IA

AUTONOMY_INTERVAL_MS = 5_000
DESKTOP_POLL_MS = 150              # cada cuánto mira la ventana activa (plataformas)
FOLLOW_DRIFT_MS = 20_000
GESTURE_INTERVAL_MS = 12_000
CHILD_LIFETIME_MS = 25_000


def message_duration_ms(text: str) -> int:
    """Tiempo para leer un mensaje: ~0,3 s por palabra, entre 3,5 y 14 s."""
    return int(min(14_000, max(3_500, 1_500 + 300 * len(text.split()))))


# --- Afinidad ----------------------------------------------------------------
AFFINITY_DEFAULT = 50
AFFINITY_DECAY_PER_HOUR = 2        # solo mientras estás en la PC y la ignorás
MAX_AI_AFFINITY_CHANGE = 5         # lo máximo que la IA puede mover la afinidad por mensaje

# --- Reacciones al arrastre --------------------------------------------------
REVERSALS_TO_VOMIT = 8
THROWS_TO_ANGER = 3
THROW_WINDOW_MS = 10_000
PET_DISTANCE = 600                 # píxeles de "caricia" con el mouse para que cuente
