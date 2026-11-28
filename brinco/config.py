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
GROQ_MODEL = os.getenv("GROQ_MODELO") or os.getenv("GROQ_MODEL") or "llama-3.3-70b-versatile"
GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"
AI_TIMEOUT_S = 15
MAX_WORDS_NORMAL = 12
MAX_WORDS_EXTENDED = 60
CHAT_HISTORY_SIZE = 8          # mensajes que se mandan como contexto al modelo
EXCHANGES_PER_SUMMARY = 6      # cada cuántas charlas se actualiza la memoria larga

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
HOME_AFTER_MS = 3 * 60_000         # sin interacción -> se va a la casita
SAD_AFTER_MS = 10 * 60_000         # -> mensaje triste (una vez)
DESPERATE_AFTER_MS = 22 * 60_000   # -> estado desesperado
EVIL_DURATION_MS = 7_000
MESSAGE_DURATION_MS = 4_200
EMOTION_DURATION_MS = 2_800
CLICK_DEBOUNCE_MS = 250
TICKLE_HOLD_MS = 600

AUTONOMY_INTERVAL_MS = 10_000
INACTIVITY_CHECK_MS = 5_000
FOLLOW_DRIFT_MS = 20_000
GESTURE_INTERVAL_MS = 20_000
CHILD_LIFETIME_MS = 25_000

# --- Afinidad ----------------------------------------------------------------
AFFINITY_DEFAULT = 50
AFFINITY_DECAY = -1.6              # por chequeo, si pasaron más de 25 s sin interacción
AFFINITY_DECAY_AFTER_S = 25

# --- Reacciones al arrastre --------------------------------------------------
REVERSALS_TO_VOMIT = 8
REVERSALS_TO_ANGER = 4
THROWS_TO_ANGER = 3
THROW_WINDOW_MS = 4_000
