# Verity — acciones y comportamientos

**Fecha:** 2026-08-04

Este documento lista todo lo que Verity puede hacer hoy: las acciones que puede ejecutar en la computadora (el equivalente a "endpoints") y los comportamientos autónomos/intrusivos que tiene como mascota digital. También deja registradas las ideas que se pidieron y **no** se implementaron, y por qué.

## Cómo están organizadas las acciones

Cada acción vive en su propio archivo bajo [`src/main/acciones/`](../src/main/acciones), siguiendo DDD: un archivo, una responsabilidad, sin lógica de IA ni de Electron mezclada adentro. `src/main/acciones/index.js` es el único registro central; `ia.js` y `main.js` lo consumen como fuente de verdad — nadie más define qué acciones existen.

Hay tres tipos de acción:

- **`programa`** — lanza un ejecutable del sistema con `execFile` (sin shell, sin riesgo de inyección).
- **`enlace`** — abre una URL o protocolo fijo con `shell.openExternal` (sin shell).
- **`busqueda`** — arma una URL de búsqueda a partir de un sitio fijo + un texto que manda el usuario, siempre con `encodeURIComponent`, y la abre con `shell.openExternal`. El modelo nunca puede mandar una URL arbitraria: solo elige un `sitio` de una lista cerrada.

En total hay **45 acciones** (12 apps, 17 enlaces, 16 búsquedas).

## Acciones — aplicaciones (`tipo: programa`)

| Acción | Qué hace |
|---|---|
| `calculadora` | Abre la calculadora |
| `notas` | Abre el Bloc de notas |
| `explorador` | Abre el explorador de archivos |
| `navegador` | Abre el navegador (sin buscar nada) |
| `paint` | Abre Paint |
| `wordpad` | Abre WordPad |
| `panelControl` | Abre el panel de control clásico |
| `administradorTareas` | Abre el administrador de tareas |
| `papelera` | Abre la papelera de reciclaje |
| `bloquearPantalla` | Bloquea la sesión de Windows (reversible con tu clave) |
| `reproductorMultimedia` | Abre el reproductor multimedia del sistema |
| `terminal` | Abre una consola vacía — Verity no ejecuta comandos por su cuenta ahí adentro |

## Acciones — enlaces fijos (`tipo: enlace`)

| Acción | Qué hace |
|---|---|
| `configuracion` | Abre la Configuración de Windows |
| `capturadora` | Abre la herramienta de recorte (captura de pantalla) |
| `camara` | Abre la app de Cámara de Windows — **de forma visible, como cualquier otra app**, nunca en segundo plano |
| `correo` | Abre Gmail |
| `correoOutlook` | Abre Outlook |
| `calendario` | Abre Google Calendar |
| `whatsapp` | Abre WhatsApp Web — vos elegís el chat y mandás el mensaje, Verity no lo hace por vos |
| `drive` | Abre Google Drive |
| `documentos` | Crea un Google Doc nuevo |
| `hojaCalculo` | Crea una Google Sheet nueva |
| `presentacion` | Crea una Google Slides nueva |
| `oneDrive` | Abre OneDrive |
| `reloj` | Abre el Reloj/Alarmas de Windows |
| `fotos` | Abre la app de Fotos de Windows |
| `instagram` | Abre Instagram |
| `facebook` | Abre Facebook |
| `discord` | Abre Discord Web |

## Acciones — búsquedas (`tipo: busqueda`)

Todas aceptan una `consulta` opcional; si viene vacía, abren la página principal del sitio.

| Acción | Sitio |
|---|---|
| `youtube` | YouTube |
| `google` | Google |
| `wikipedia` | Wikipedia en español |
| `maps` | Google Maps |
| `github` | GitHub |
| `traductor` | Google Traductor |
| `clima` | Clima (vía búsqueda de Google) |
| `noticias` | Google Noticias |
| `spotify` | Spotify Web |
| `amazon` | Amazon |
| `netflix` | Netflix |
| `twitch` | Twitch |
| `twitter` | X / Twitter |
| `reddit` | Reddit |
| `linkedin` | LinkedIn |
| `imdb` | IMDb |

Ejemplo de uso real: "abrí el navegador y buscá recetas de tarta" → el modelo devuelve `busqueda: { sitio: "google", consulta: "recetas de tarta" }`, y Verity abre `https://www.google.com/search?q=recetas%20de%20tarta`.

**Regla anti-sustitución:** si pedís algo que no tiene acción ni sitio correspondiente, el prompt le exige a Verity dejar `acciones`/`busqueda` vacíos y decírtelo — nunca puede "inventar" una acción parecida (esto se agregó después de que pidiendo WhatsApp abriera Gmail por error).

## Comandos de chat

- **`/cerrar`** — cierra la aplicación. Es la única forma de salir además del menú contextual (clic derecho → "Salir de Verity").

## Comportamientos autónomos y de mascota

- **Te sigue el cursor** — el 70% de sus saltos apuntan hacia donde está el mouse en vez de ser al azar.
- **Habla sola, seguido** — cada 10 segundos evalúa si dice algo por iniciativa propia (14-28% de probabilidad según su afinidad).
- **Recordatorios** — si le pedís que te recuerde algo, lo cumple solo, incluso si reiniciaste la app mientras tanto.
- **Te trae algo** — de vez en cuando (≈6% por chequeo) te abre una página aleatoria de Wikipedia, como si te trajera algo interesante.
- **Ventana emergente sorpresa** — de vez en cuando (≈6% por chequeo) aparece una ventanita chica en un punto al azar de la pantalla con un mensaje corto, y se cierra sola a los pocos segundos.
- **"Hijito"** — de vez en cuando (≈4% por chequeo) aparece una mini-esfera al lado de la principal, rebota unos segundos y desaparece. Es puramente decorativo, no tiene chat propio.
- **Nunca se detiene** — abrir el panel de chat no pausa la física; sigue rebotando mientras le escribís. Solo se pausa durante el arrastre activo (necesario para que puedas moverla con el mouse).
- **"Casita"** — si pasan 3 minutos sin que interactúes, deja de vagar al azar y se va con saltitos suaves hacia una esquina fija de la pantalla, como si volviera a su casa. En cuanto volvés a interactuar (escribirle, arrastrarla, abrir el panel), sale de la casita y retoma el comportamiento normal.
- **La energía depende del humor** — la altura y frecuencia de sus saltos ahora escalan con la afinidad: eufórica salta más alto y seguido, triste/enojada se mueve más lento y espera más entre saltos. El estado emocional ya no es solo cosmético, también se nota en cómo se mueve.

## Emociones dirigidas por eventos reales (no solo al azar)

- **Agitarla mucho → se enoja de verdad.** Si tirás/lanzás la esfera 3 o más veces en 4 segundos, o si durante un arrastre cambiás de dirección 4+ veces, fuerza el estado "enojado" con un golpe de afinidad y un mensaje explícito — no depende de que el modelo lo decida.
- **Sacudirla fuerte → vomita.** Si durante un arrastre hay 8+ cambios de dirección (una sacudida real, no solo un lanzamiento), dispara un estado nuevo "vomitando" (animación + mensaje), con una penalización de afinidad más grande.
- **Ignorarla mucho tiempo → te lo dice garantizado.** A los 10 minutos sin interactuar, manda un mensaje triste una sola vez (no depende del azar como el resto de la autonomía).
- **Maligno "de la nada"** — se mantiene intencionalmente impredecible: es la única reacción que sigue siendo puramente probabilística, porque así se pidió explícitamente ("que de la nada se ponga malévolo").

## Lo que se pidió y NO se implementó (y por qué)

| Idea pedida | Por qué no |
|---|---|
| Usar la cámara a escondidas para sacarte una foto y amenazarte si no le hablás | Es exactamente el patrón de un stalkerware/spyware real (comparable a casos históricos como Bonzi Buddy). Vigilancia encubierta + coerción psicológica no es "mascota molesta", es software dañino — más aún si en el futuro se distribuye para que otras personas lo usen. |
| Que "saque un arma" y te persiga | Combinado con lo anterior, refuerza el mismo patrón de amenaza. Se reemplazó por el seguimiento de cursor más agresivo (70%) y la energía ligada al humor como formas seguras de sentir que "te persigue" o te reclama atención. |
| "Control total" de la computadora / acceso a todo | Se implementó como una whitelist explícita de 45 acciones, no como ejecución arbitraria de comandos. Un modelo de lenguaje con acceso a `exec` sin restricciones es una superficie de ataque real (inyección de comandos, prompt injection); la whitelist evita eso mientras sigue cubriendo un rango amplio y útil de acciones. |
| Controlar otras ventanas y mandar mensajes automáticamente (ej. simular escritura en WhatsApp para enviar un mensaje) | Eso es automatización de UI de terceros sin que revises cada envío — un mensaje mal armado, o texto malicioso que Verity lea en algún lado (prompt injection), podría terminar enviándose a una persona real sin tu confirmación. En cambio se agregó `whatsapp` como acción que solo **abre** WhatsApp Web: vos elegís el chat y apretás enviar. |

Si en algún momento querés retomar una versión **consentida** de la idea de la cámara (por ejemplo, una "foto graciosa" que Verity pida explícitamente antes de sacar, cada vez) o un envío de mensajes con confirmación explícita por cada uno, son conversaciones aparte — no algo que deba pasar de forma encubierta o automática.
