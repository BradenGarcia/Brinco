# Brinco

Mascota de escritorio con inteligencia artificial. Brinco es una esfera amarilla que **brinca** por tu pantalla: tiene emociones, conversa con vos mediante un modelo de lenguaje, recuerda lo que le contás y puede abrir apps o hacer búsquedas cuando se lo pedís.

> **Versión 2.0**: reescrita en **Python + Qt (PySide6)**. La versión 1 (Electron/JavaScript, bajo el nombre "Verity") quedó en el historial de Git.

## Qué hace

- **Personaje animado** con física real (gravedad, rebotes, squash-and-stretch), 11 caras distintas y gestos (respira, parpadea, te mira, mordisquea).
- **Conversa** usando Groq (modelo `qwen/qwen3.8-27b`, se cambia en `.env`), con personalidad que cambia según cuánto la quieras (afinidad 0–100, persistente).
- **Memoria de largo plazo**: cada 6 charlas resume lo que hablaron y guarda datos sobre vos.
- **Recordatorios**: "recordame tomar agua en 20 minutos" (sobreviven a reinicios).
- **45 acciones seguras**: abrir programas, sitios y búsquedas de una lista cerrada (ver [docs/acciones-y-comportamientos.md](docs/acciones-y-comportamientos.md)).
- **Vida propia**: habla sola, trae datos curiosos, aparece un "hijito", se va a su casita si la ignorás, se desespera si la abandonás.
- **Reacciona al mouse**: clic abre el chat, doble clic la llama, mantenerla apretada le da cosquillas, lanzarla la hace volar, sacudirla la hace vomitar.
- **Multi-monitor**, ventana transparente que no molesta, una sola instancia a la vez.

## Requisitos

- Windows 10/11 (las acciones del sistema son de Windows; el resto funciona en cualquier SO)
- [Python 3.10+](https://www.python.org/downloads/)
- Una API key gratuita de [Groq](https://console.groq.com/)

## Instalación

```powershell
git clone https://github.com/BradenGarcia/Brinco.git
cd Brinco
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
copy .env.example .env      # y pegá tu GROQ_API_KEY adentro
```

## Uso

```powershell
.venv\Scripts\python -m brinco
```

O doble clic en `iniciar.bat` (sin consola; el log queda en `%APPDATA%\Brinco\brinco.log`).

| Gesto | Qué pasa |
|---|---|
| Clic | Abre/cierra el chat |
| Doble clic | Salta hacia el cursor |
| Mantener apretado | Cosquillas |
| Arrastrar y soltar | La lanzás |
| Clic derecho | Menú → Salir |
| `Ctrl+Alt+Q` o escribir `/cerrar` | Cierra Brinco |

## Tests

```powershell
.venv\Scripts\pip install -r requirements-dev.txt
.venv\Scripts\python -m pytest
```

## Estructura

```
Brinco/
├── brinco/
│   ├── app.py              # Punto de entrada: crea la app Qt, la ventana y el cerebro
│   ├── pet.py              # Cerebro: une física, ánimo, memoria, IA y ventana
│   ├── config.py           # TODOS los números ajustables (tiempos, física, umbrales)
│   ├── background.py       # Corre llamadas lentas sin congelar la ventana
│   ├── ai/                 # Inteligencia artificial
│   │   ├── groq_client.py  #   HTTP con Groq
│   │   ├── prompts.py      #   Textos que se le mandan al modelo
│   │   └── assistant.py    #   converse(), summarize(), fun_fact() + validación
│   ├── actions/            # Acciones del sistema
│   │   ├── catalog.py      #   Tabla con las 45 acciones (agregar una = una línea)
│   │   └── runner.py       #   Abrir / buscar / cerrar
│   ├── behavior/           # Lógica pura, sin interfaz (testeable)
│   │   ├── mood.py         #   Estados, emociones y afinidad
│   │   ├── physics.py      #   Saltos y rebotes
│   │   ├── autonomy.py     #   Cuándo hace cosas por su cuenta
│   │   └── phrases.py      #   Frases fijas
│   ├── memory/storage.py   # Memoria persistente (JSON)
│   ├── system/             # Windows: app activa y atajo global
│   └── ui/                 # Interfaz Qt
│       ├── window.py       #   Ventana, chat y gestos del mouse
│       ├── avatar.py       #   Dibujo y animación del personaje
│       ├── faces.py        #   Cómo se ve cada emoción (datos)
│       └── child.py        #   El "hijito"
├── tests/                  # Tests con pytest
├── docs/                   # Documentación y planificación
├── requirements.txt
└── .env.example
```

## Seguridad

- La IA **nunca** ejecuta comandos ni abre URLs libres: solo elige nombres de una lista cerrada ([`catalog.py`](brinco/actions/catalog.py)). Todo lo que responde se valida antes de usarse.
- Los programas se abren sin pasar por la consola (sin riesgo de inyección) y las búsquedas siempre se codifican.
- La API key vive en `.env`, que no se sube al repositorio.

## Licencia

MIT
