# Verity

Asistente de escritorio con personaje animado 2D, construido con Electron. Vive como un compañero flotante en tu pantalla: reacciona, conversa mediante un modelo de lenguaje y puede ejecutar acciones puntuales en tu sistema (abrir apps, buscar en la web, etc.) bajo un modelo de permisos restringido.

> **Estado del proyecto:** en desarrollo activo.

## Características principales

- **Personaje animado 2D** con físicas propias (squash-and-stretch), estados emocionales y animaciones de boca por emoción.
- **Conversación mediante IA** usando la API de Groq (modelo `llama-3.3-70b-versatile`).
- **Arquitectura de procesos de Electron**: comunicación segura entre proceso principal y renderer vía IPC (`contextBridge`), sin exponer Node.js al renderer.
- **Máquina de estados finitos** para gestionar emociones y comportamiento.
- **Memoria y contexto**: Verity recuerda interacciones pasadas y ajusta su comportamiento con el tiempo (modelo de afinidad persistente).
- **Autonomía**: pensamientos e interacciones espontáneas sin que el usuario tenga que iniciar la conversación.
- **45 acciones del sistema** (apps, enlaces y búsquedas) que Verity puede ejecutar — ver [`docs/acciones-y-comportamientos.md`](docs/acciones-y-comportamientos.md) para el detalle completo y el modelo de seguridad detrás de cada tipo de acción.
- **Soporte multi-monitor** y ventana con passthrough transparente.
- **Arrastre y lanzamiento** del personaje con transferencia de velocidad (física real de "tirar" al personaje).

## Stack técnico

- **Electron** — shell de escritorio multiplataforma
- **JavaScript** (proceso principal + renderer)
- **Groq API** — inferencia de modelo de lenguaje
- **dotenv** — gestión de variables de entorno

## Requisitos previos

- [Node.js](https://nodejs.org/) (LTS recomendado)
- Una API key de [Groq](https://console.groq.com/) (gratuita)

## Instalación

```bash
git clone https://github.com/BradenGarcia/Verity.git
cd Verity
npm install
```

Crea un archivo `.env` en la raíz del proyecto (este archivo no se sube al repositorio, está en `.gitignore`):

```
GROQ_API_KEY=tu_api_key_aqui
GROQ_MODELO=llama-3.3-70b-versatile
```

## Uso

```bash
npm start
```

## Estructura del proyecto

```
Verity/
├── src/
│   ├── main/                 # Proceso principal de Electron (estado, física, ventana)
│   │   ├── acciones/         # Acciones ejecutables del sistema (una responsabilidad por archivo)
│   │   ├── ia.js              # Integración con Groq
│   │   ├── memoria.js         # Persistencia de memoria/afinidad
│   │   ├── contexto.js        # Contexto de conversación
│   │   ├── autonomia.js       # Comportamiento espontáneo
│   │   └── main.js            # Punto de entrada del proceso principal
│   └── renderer/              # Interfaz del personaje (HTML/CSS/JS)
├── docs/                      # Documentación técnica del proyecto
└── .env                       # Variables de entorno (no versionado)
```

## Seguridad

- El modelo de IA **nunca** puede ejecutar comandos arbitrarios del sistema ni construir URLs libres. Cada acción disponible está definida como una constante estática en su propio archivo — el modelo solo puede *elegir* entre una lista cerrada de acciones predefinidas, nunca inyectar texto que se ejecute directamente.
- La API key de Groq se gestiona vía variables de entorno (`.env`, excluido del control de versiones) y nunca se hardcodea en el código fuente.

## Licencia

MIT
