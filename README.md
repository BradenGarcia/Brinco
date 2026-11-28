# Brinco

**Una mascota de escritorio con inteligencia artificial que vive en tu pantalla.**

Brinco es una bolita amarilla que salta por tu escritorio, se sube encima de tus ventanas, conversa contigo y siente cosas según cómo la trates. Es lista de verdad: responde preguntas, abre programas, busca en internet, te dice el clima y te recuerda cosas. Y si la ignoras mucho rato, te lo va a hacer notar.

Inspirada en mascotas de escritorio clásicas como Shimeji, eSheep o VPet, pero con un cerebro de IA.

## Qué hace

**Tiene vida propia**
- Física real: gravedad, rebotes, squash-and-stretch y saltos hacia tu cursor.
- **Se sube encima de la ventana que estás usando**, y si la mueves, se mueve con ella. Si cambias de ventana, se cae.
- Funciona con varios monitores, aunque estén desalineados.
- 15 caras: feliz, eufórica, cariñosa, sorprendida, triste, aburrida, con sueño, enojada, celosa, maligna, mareada, dormida, desesperada, pensando y hablando.

**Siente según lo que pasa, no al azar**
- Tiene un estado interno: **ánimo**, **energía** (se cansa y duerme) y **aburrimiento** (si estás en la PC y no le haces caso).
- Su **afinidad** contigo (0-100) la decide la IA según cómo la tratas: si la insultas le duele, si te disculpas te perdona.
- Cuando la lanzas, la sacudes, la acaricias o vuelves a la PC, la cara reacciona al instante y la IA decide qué siente y qué te dice.

**Conversa con inteligencia**
- Sabe la fecha y la hora, qué programa estás usando, cómo se siente y qué pasó hace poco.
- Recuerda tu nombre, tus gustos y la conversación, aunque cierres la app.
- Responde preguntas, hace cuentas, explica conceptos y te dice el clima real de tu ciudad.
- Pone recordatorios ("recuérdame estudiar en 20 minutos").
- **45 acciones seguras**: abrir programas, sitios y búsquedas de una lista cerrada ([ver lista](docs/acciones-y-comportamientos.md)).

**Te acompaña sin molestar**
- Si te vas de la PC, se va a dormir a su casita. Cuando vuelves, te saluda.
- Te da los buenos días, comenta lo que estás haciendo y de noche te manda a dormir.
- Se esconde sola cuando juegas o ves un video en pantalla completa.
- Ícono en la bandeja del sistema con modo **No molestar**.
- **Consume poca IA**: habla solo cuando pasa algo, con tiempos mínimos y topes diarios. Antes hablaba sola ~50 veces por hora; ahora como máximo 15, y normalmente unas pocas.

## Instalación

Necesitas Windows 10/11, [Python 3.10+](https://www.python.org/downloads/) y una clave gratis de [Groq](https://console.groq.com/keys).

```powershell
git clone https://github.com/BradenGarcia/Brinco.git
cd Brinco
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
copy .env.example .env
```

Abre `.env` con el Bloc de notas y pega tu clave en `GROQ_API_KEY=`.

## Uso

Doble clic en **`iniciar.bat`** (o `.venv\Scripts\python -m brinco`).

| Haces | Brinco |
|---|---|
| Clic | Abre/cierra el chat |
| Doble clic | Salta hacia ti |
| Pasar el mouse suavemente por encima | Le haces caricias |
| Mantenerla apretada | Cosquillas |
| Arrastrar y soltar | La lanzas (si lo haces mucho, se marea y se enoja) |
| Sacudirla de lado a lado | Se marea |
| Clic derecho | Menú → Salir |
| Ícono junto al reloj | Hablar, buscarla, No molestar, uso de IA, Salir |
| `Ctrl+Alt+Q` o escribir `/cerrar` | Cierra Brinco |

## Configuración (`.env`)

| Variable | Para qué | Por defecto |
|---|---|---|
| `GROQ_API_KEY` | Tu clave de Groq | (obligatoria para hablar) |
| `GROQ_MODELO` | Modelo para charlar y reaccionar | `openai/gpt-oss-120b` |
| `GROQ_MODELO_RAPIDO` | Modelo para datos curiosos y resúmenes | `openai/gpt-oss-20b` |
| `BRINCO_VER_TITULOS` | `no` para no enviarle a la IA el título de tus ventanas | `si` |

Los tiempos, la física y los umbrales están en [`brinco/config.py`](brinco/config.py).

## Cómo está hecho

**Python + PySide6 (Qt)** para la ventana y el dibujo, **Groq** para la IA, **Open-Meteo** para el clima.

```
brinco/
├── app.py              # Arranque: ventana, cerebro e ícono de bandeja
├── pet.py              # Cerebro: une física, ánimo, memoria, IA y ventana
├── config.py           # Todos los números ajustables
├── ai/                 # Inteligencia artificial
│   ├── prompts.py      #   Personalidad y contexto que se le da al modelo
│   ├── assistant.py    #   Chat, reacciones a eventos, datos curiosos, resúmenes
│   ├── budget.py       #   Topes diarios de uso de IA
│   └── groq_client.py  #   Conexión con Groq
├── behavior/           # Lógica pura, sin interfaz (con tests)
│   ├── mood.py         #   Ánimo, energía, aburrimiento y caras
│   ├── events.py       #   Qué le puede pasar y reacciones de respaldo
│   ├── autonomy.py     #   Cuándo hace cosas por su cuenta
│   └── physics.py      #   Saltos, monitores y ventanas como plataformas
├── actions/            # Las 45 acciones (una tabla) y cómo se ejecutan
├── memory/storage.py   # Memoria en %APPDATA%\Brinco\memory.json
├── services/weather.py # Clima real
├── system/             # Windows: ventana activa, ausencia, atajo global
└── ui/                 # Ventana, dibujo del personaje, caras y bandeja
```

Para entender cómo piensa, empieza por [`behavior/mood.py`](brinco/behavior/mood.py) y [`pet.py`](brinco/pet.py). Hay más detalle en [`docs/`](docs/).

## Tests

```powershell
.venv\Scripts\pip install -r requirements-dev.txt
.venv\Scripts\python -m pytest
```

52 tests cubren la física (incluidos los bugs de saltos corregidos), el ánimo, la autonomía, el presupuesto de IA, las acciones y la memoria.

## Seguridad y privacidad

- La IA **nunca** ejecuta comandos ni abre direcciones libres: solo elige de una lista cerrada, y todo lo que responde se valida.
- Los programas se abren sin pasar por la consola, y las búsquedas siempre se codifican.
- A Groq se envían tus mensajes, el nombre del programa que usas (y el título de la ventana, si no lo desactivas) y lo que Brinco recuerda de ti. Nada más.
- Tu clave vive en `.env`, que no se sube al repositorio.

## Autor

Creado por **Braden Raid Garcia Cerpa** ([@BradenGarcia](https://github.com/BradenGarcia)).

## Licencia

MIT © Braden Raid Garcia Cerpa
