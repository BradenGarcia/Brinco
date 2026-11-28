# Brinco: análisis y planificación

**Fecha:** 27/11/2026 · **Versión actual:** 2.0 (Python + PySide6)

## 1. Qué es

Brinco es una **mascota de escritorio con IA**: una esfera amarilla que vive sobre las demás ventanas, salta con física real, tiene emociones y conversa con vos a través de un modelo de lenguaje (Groq / Llama 3.3 70B). Además de acompañar, es un **asistente**: abre programas, sitios y búsquedas, y te pone recordatorios.

Lo que la diferencia de un chatbot es que tiene **vínculo**: una afinidad de 0 a 100 que sube si le prestás atención y baja si la ignorás o la maltratás. Esa afinidad cambia su cara, su energía al saltar, su forma de hablar y cuánto te busca.

## 2. Cómo funciona

```
 Mouse / teclado                                   Groq (IA)
       │                                               ▲
       ▼                                               │ ai/assistant.py
 ui/window.py ──señales──►  pet.py  ◄──────────────────┘ (en segundo plano)
 (clic, arrastre,          (cerebro)
  cosquillas, chat)          │  │  │
       ▲                     │  │  └─► actions/   abrir / buscar / cerrar (lista cerrada)
       │ mostrar cara,       │  └────► memory/    afinidad, resumen, hechos, recordatorios (JSON)
       │ mensaje, saltos     └───────► behavior/  física, ánimo, autonomía (lógica pura)
 ui/avatar.py
 (dibujo 60 fps)
```

1. **Cada 16 ms** `pet.py` le pide a `behavior/physics.py` la nueva posición (gravedad, rebotes, saltos hacia el cursor o hacia la casita) y mueve la ventana.
2. **Cuando escribís**, `pet.py` pone la cara "pensando" y manda a la IA (en otro hilo) tu mensaje, el historial, la afinidad, la memoria y la app que tenés abierta. La IA responde un JSON con texto, emoción, acciones, búsqueda, recordatorio. `assistant.py` **filtra todo** contra listas cerradas y recién ahí se ejecuta.
3. **Cada 10 s** decide si hace algo por su cuenta: cumplir recordatorios, una frase, un hijito, un dato curioso o hablarte por iniciativa propia.
4. **Cada 5 s** revisa la inactividad: baja la afinidad, la manda a la casita (3 min), se pone triste (10 min) o desesperada (22 min).
5. **Cada 6 charlas** resume la conversación y guarda hechos sobre vos (memoria de largo plazo).

## 3. Qué cambió en la reescritura (v1 Electron → v2 Python)

| Antes (Verity v1) | Ahora (Brinco v2) |
|---|---|
| Electron + JavaScript, ~2.470 líneas en 56 archivos (45 eran de una línea) | Python + Qt, ~2.280 líneas en 28 archivos con nombres claros |
| Lógica repartida entre proceso principal y renderer, unidos por 20 canales IPC | Un solo proceso: la ventana emite señales y `pet.py` decide |
| 45 archivos de acciones + un índice | Una tabla en `catalog.py` |
| Aspecto en 430 líneas de CSS | `faces.py` (tabla de datos) + `avatar.py` (dibujo) |
| Constantes sueltas en varios archivos | Todo en `config.py` |
| Sin tests | 27 tests con pytest (física, IA, acciones, memoria) |
| ~200 MB de Electron en `node_modules` | 3 dependencias: PySide6, requests, python-dotenv |

**Bugs de v1 corregidos de paso:**

- Al aparecer un mensaje la ventana crecía desde la esquina: el personaje "saltaba" de lugar y quedaba flotando 135 px sobre el piso. Ahora crece hacia arriba y el personaje queda quieto.
- Los mensajes largos (hasta 60 palabras) se cortaban: el globo tenía alto fijo. Ahora se ajusta al texto.
- Los programas se abrían con `exec("start ...")` a través de la consola. Ahora `os.startfile`, sin consola.
- La memoria se escribía directo: si la app se cerraba en ese momento, el archivo podía quedar corrupto. Ahora la escritura es atómica.
- Generar el resumen de memoria demoraba la respuesta del chat. Ahora corre aparte.
- La fuerza del lanzamiento dependía de la frecuencia del mouse (un mouse gamer la lanzaba más débil). Ahora se calcula por tiempo.
- Varios recordatorios vencidos al mismo tiempo se pisaban; ahora se muestran juntos.
- Dormida, los ojos desaparecían (el párpado los tapaba enteros); ahora se ven cerrados.
- La documentación hablaba de "abrir una Wikipedia al azar" y "ventana emergente", que ya no existían.
- **La memoria y la afinidad de la v1 se importan solas** la primera vez que abrís Brinco.

## 4. Problemas y riesgos detectados

1. **Consumo de la API (prioridad alta).** Brinco habla por iniciativa propia ~50 veces por hora estando sola, y cada llamada manda un prompt de ~1.000 tokens (incluye la lista de 45 acciones). Son ~50.000 tokens por hora sin que la uses. El plan gratis de Groq tiene límites diarios de pedidos y tokens (revisalos en console.groq.com → Settings → Limits): es probable que se agoten en pocas horas, y desde ahí Brinco responde "Estoy saturado".
2. **Puede molestar.** Habla sola seguido, incluso mientras jugás o presentás algo en pantalla completa. No hay "no molestar".
3. **Difícil de encontrar y configurar.** No aparece en la barra de tareas, la clave se edita a mano en `.env` y no hay forma de ver ni borrar lo que recuerda de vos.
4. **Instalación técnica.** Hoy hay que tener Python y usar la consola. Para que la use otra persona hace falta un `.exe`.
5. **El JSON en el prompt es frágil.** Si el modelo responde mal formado, la respuesta se pierde ("Se me nubló la cabeza").
6. **Privacidad.** Se manda a Groq el nombre de la app que tenés abierta y un resumen de tus charlas. Está bien para uso personal, pero si se distribuye tiene que estar avisado y poder apagarse.

## 5. Plan de mejoras

### Fase 1: base sólida (1-2 semanas)

| # | Mejora | Por qué | Dónde |
|---|---|---|---|
| 1 | **Ahorro de tokens**: prompt corto para el modo autónomo (sin lista de acciones), modelo chico (`llama-3.1-8b-instant`) para datos curiosos y charla espontánea, y tope diario de llamadas | Resuelve el riesgo 1 | `ai/prompts.py`, `config.py` |
| 2 | **Ícono en la bandeja del sistema** (`QSystemTrayIcon`) con: pausar, no molestar, configuración, salir | Hoy no hay forma visible de controlarla | `ui/tray.py` nuevo |
| 3 | **Modo "no molestar" automático** cuando hay una app en pantalla completa (juego, PowerPoint, video) | Riesgo 2 | `system/`, `pet.py` |
| 4 | **Ventana de configuración**: API key, modelo, frecuencia con la que habla, iniciar con Windows | Riesgo 3; nadie más edita `.env` | `ui/settings.py` |
| 5 | **Ver/borrar memoria**: lista de hechos guardados y botón "olvidar todo" | Riesgo 6 | `ui/settings.py` |
| 6 | **Ejecutable para Windows** con PyInstaller + instalador (Inno Setup) | Riesgo 4 | `build.bat` |
| 7 | **CI en GitHub Actions** que corre `pytest` y `ruff` en cada push | Que nada se rompa sin darte cuenta | `.github/workflows/` |

### Fase 2: más útil (2-4 semanas)

| # | Mejora | Detalle |
|---|---|---|
| 8 | **Tool calling nativo** | Usar `tools` de la API (Groq lo soporta) en lugar de pedir JSON en el texto: más confiable y con menos tokens. Resuelve el riesgo 5 |
| 9 | **Voz** | Hablarle manteniendo una tecla (Whisper en Groq) y que responda en voz alta (`edge-tts` o `pyttsx3`) |
| 10 | **Respuestas con datos reales** | Clima, hora en otro país o conversión de monedas respondidos en el globo, sin abrir el navegador |
| 11 | **Modo foco / Pomodoro** | Se duerme mientras trabajás, te avisa el descanso y lo festeja. Encaja con la casita y los recordatorios |
| 12 | **Acciones nuevas** | Carpetas (Descargas, Documentos), volumen, pausar/reanudar música, temporizador |
| 13 | **Historial de chat visible** | Hoy solo se ve el último mensaje; un panel desplegable con la conversación |
| 14 | **"¿Qué hay en mi pantalla?"** con modelo de visión, **pidiendo permiso cada vez** | Ayuda con errores o textos que ves |

### Fase 3: producto (1-2 meses)

| # | Mejora | Detalle |
|---|---|---|
| 15 | **Otros proveedores de IA** | Ollama (local, gratis, privado, sin internet), OpenAI o Claude, elegibles en configuración |
| 16 | **Skins y personalidades** | Colores y caras nuevas son solo datos en `faces.py`; personalidades distintas en `prompts.py` |
| 17 | **Logros y diario de ánimo** | Gráfico de afinidad por día, rachas, "nos conocemos hace 30 días" |
| 18 | **Publicación** | Landing page, política de privacidad (qué se manda a la IA), releases en GitHub con el `.exe` |

### Orden recomendado

Empezar por **1 → 2 → 3 → 6**: son las que más se notan al usarla todos los días y las que permiten mostrársela a otra persona. Después **8** (tool calling), porque simplifica el código de IA antes de sumarle funciones de la fase 2.

## 6. Cómo agregar cosas (guía rápida)

- **Una acción nueva**: una línea en `ACTIONS` dentro de `actions/catalog.py`. La IA la ve automáticamente.
- **Una emoción nueva**: valor nuevo en `PetState` (`behavior/mood.py`) + su `FaceStyle` en `ui/faces.py`. Si la IA tiene que poder elegirla, agregarla a `AI_EMOTIONS` y a `EMOTION_WEIGHT`.
- **Cambiar tiempos o física**: `config.py`.
- **Cambiar la personalidad**: `ai/prompts.py`.
- **Frases fijas**: `behavior/phrases.py`.
