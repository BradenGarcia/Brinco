# Brinco — acciones y comportamientos

Todo lo que Brinco puede hacer: las acciones que ejecuta en la computadora y los comportamientos de mascota. También quedan registradas las ideas que se pidieron y **no** se implementaron, y por qué.

## Cómo están organizadas las acciones

Todas las acciones están en una sola tabla: [`brinco/actions/catalog.py`](../brinco/actions/catalog.py). Agregar una acción es agregar una línea. [`runner.py`](../brinco/actions/runner.py) las ejecuta, y [`ai/assistant.py`](../brinco/ai/assistant.py) descarta cualquier nombre que la IA mande y no esté en la tabla.

Tres tipos:

- **`programa`**: abre un ejecutable del sistema con `os.startfile` (ShellExecute). **No pasa por la consola**, así que no hay inyección posible; ejecutable y argumentos son constantes del catálogo.
- **`enlace`**: abre una URL o protocolo fijo (`ms-settings:`, `https://...`).
- **`busqueda`**: plantilla de URL fija + texto del usuario codificado con `urllib.parse.quote`. La IA solo elige el `sitio` de una lista cerrada; nunca manda URLs.

**45 acciones**: 12 programas, 17 enlaces, 16 búsquedas.

### Programas (`programa`)

| Acción | Qué hace | ¿Se puede cerrar? |
|---|---|---|
| `calculadora` | Calculadora | Sí |
| `notas` | Bloc de notas | Sí |
| `explorador` | Explorador de archivos | **No** (es el escritorio de Windows) |
| `navegador` | Microsoft Edge | Sí |
| `paint` | Paint | Sí |
| `wordpad` | WordPad | Sí |
| `panelControl` | Panel de control | Sí |
| `administradorTareas` | Administrador de tareas | Sí |
| `papelera` | Papelera de reciclaje | **No** (usa explorer.exe) |
| `bloquearPantalla` | Bloquea la sesión (se vuelve con tu clave) | **No** (usa rundll32.exe) |
| `reproductorMultimedia` | Reproductor multimedia | Sí |
| `terminal` | Consola vacía; Brinco no escribe comandos ahí | Sí |

### Enlaces fijos (`enlace`)

`configuracion` (Configuración de Windows), `capturadora` (recorte), `camara` (Cámara, **siempre visible**), `correo` (Gmail), `correoOutlook`, `calendario` (Google Calendar), `whatsapp` (WhatsApp Web: **vos** elegís el chat y mandás), `drive`, `documentos` (Doc nuevo), `hojaCalculo` (Sheet nueva), `presentacion` (Slides nueva), `oneDrive`, `reloj`, `fotos`, `instagram`, `facebook`, `discord`.

### Búsquedas (`busqueda`)

`youtube`, `google`, `wikipedia` (español), `maps`, `github`, `traductor`, `clima`, `noticias`, `spotify`, `amazon`, `netflix`, `twitch`, `twitter`, `reddit`, `linkedin`, `imdb`. Sin texto, abren la página principal.

Ejemplo: "abrí el navegador y buscá recetas de tarta" → la IA responde `busqueda: {sitio: "google", consulta: "recetas de tarta"}` → se abre `https://www.google.com/search?q=recetas%20de%20tarta`.

**Regla anti-sustitución:** si pedís algo que no está en la lista, el prompt obliga a la IA a decir que no puede, en vez de elegir algo parecido (se agregó porque al pedir WhatsApp se abría Gmail).

### Cerrar aplicaciones

La IA puede pedir cerrar programas de la lista `CLOSABLE` con `taskkill /IM <exe> /F`.

**Riesgo aceptado:** cierra **todas** las ventanas de ese programa, no solo la que abrió Brinco. Se aceptó porque solo aplica a utilidades simples.

**Doble protección:** `explorer.exe` y `rundll32.exe` están marcados `closable=False`: no aparecen en la lista que ve la IA, y `runner.close()` los rechaza igual.

## Comandos

- **`/cerrar`** en el chat, **`Ctrl+Alt+Q`** (atajo global) o **clic derecho → Salir de Brinco**.

## Comportamientos de mascota

Los tiempos y probabilidades están en [`config.py`](../brinco/config.py) y [`behavior/autonomy.py`](../brinco/behavior/autonomy.py).

- **Sigue al cursor**: la probabilidad de saltar hacia el mouse varía sola entre 0,4 y 0,9 cada 20 s.
- **Energía según el humor**: con afinidad alta salta más alto y seguido; triste o enojada, más lento.
- **Habla sola**: cada 10 s hay 14 % de chance (28 % si la afinidad es baja, el doble si está desesperada).
- **Sorpresas** (cada 10 s): 8 % frase suelta, 4 % aparece un **hijito** (mini esfera que rebota 25 s), 8 % **dato curioso** (de la IA, o de una lista fija si no hay conexión). Las frases no se repiten hasta agotar la lista.
- **Recordatorios**: se cumplen aunque reinicies la app.
- **Vida en reposo**: respira, parpadea, mira el cursor cuando está cerca, y cada tanto mira de costado o se estira.
- **Casita**: a los 3 min sin interacción se va con saltitos a la esquina inferior derecha y se duerme.
- **Triste**: a los 10 min te dice una vez que te extraña.
- **Desesperado**: a los 22 min cambia de cara, tiembla y te lo dice. Tiene prioridad sobre la casita y el humor; se va apenas interactuás.
- **Mordisco cosmético**: una animación hacia el cursor. **No intercepta ni simula clics ni teclas.**
- **Modo maligno** (cuando la IA elige esa emoción, dura 7 s): cara siniestra, globo rojo, persigue el cursor, 2,5× más sorpresas y un mordisco garantizado.
- **Chat abierto**: deja de moverse para que puedas escribir tranquilo.

## Reacciones al mouse

| Gesto | Reacción | Afinidad |
|---|---|---|
| Abrir el chat | — | +4 |
| Mantener apretado 0,6 s sin mover | Cosquillas (eufórica) | +6 |
| Lanzarla | Vuela con la velocidad del mouse | +3 |
| 3 lanzamientos en 4 s, o 4+ cambios de dirección | Se enoja | −8 |
| 8+ cambios de dirección (sacudida) | Vomita | −16 |
| Doble clic | Salta fuerte hacia el cursor | — |
| Cada 5 s sin interacción (pasados 25 s) | — | −1,6 |

## Lo que se pidió y NO se implementó (y por qué)

| Idea | Por qué no |
|---|---|
| Usar la cámara a escondidas para sacarte una foto y amenazarte si no le hablás | Es el patrón de un spyware real. Vigilancia encubierta + coerción no es una "mascota molesta", es software dañino, más todavía si otras personas lo usan. |
| Que "saque un arma" y te persiga | Refuerza el mismo patrón de amenaza. Se reemplazó por seguir el cursor, energía según el humor y el modo maligno con mordisco cosmético. |
| "Control total" de la computadora | Se hizo como una lista cerrada de 45 acciones. Un modelo de lenguaje con acceso libre a la consola es una superficie de ataque real (inyección de comandos, prompt injection). |
| Mandar mensajes automáticamente (ej. escribir en WhatsApp) | Un mensaje mal armado, o texto malicioso que Brinco lea en algún lado, podría enviarse a una persona real sin tu confirmación. `whatsapp` solo **abre** WhatsApp Web. |

Una versión **consentida** de esas ideas (una foto graciosa que Brinco pida antes cada vez, o mensajes con confirmación uno por uno) se puede charlar aparte, pero nunca encubierta ni automática.
