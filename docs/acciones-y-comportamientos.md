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
| `bloquearPantalla` | Bloquea la sesión (se vuelve a entrar con tu clave) | **No** (usa rundll32.exe) |
| `reproductorMultimedia` | Reproductor multimedia | Sí |
| `terminal` | Consola vacía; Brinco no escribe comandos ahí | Sí |

### Enlaces fijos (`enlace`)

`configuracion` (Configuración de Windows), `capturadora` (recorte), `camara` (Cámara, **siempre visible**), `correo` (Gmail), `correoOutlook`, `calendario` (Google Calendar), `whatsapp` (WhatsApp Web: **tú** eliges el chat y envías), `drive`, `documentos` (Doc nuevo), `hojaCalculo` (Sheet nueva), `presentacion` (Slides nueva), `oneDrive`, `reloj`, `fotos`, `instagram`, `facebook`, `discord`.

### Búsquedas (`busqueda`)

`youtube`, `google`, `wikipedia` (español), `maps`, `github`, `traductor`, `clima`, `noticias`, `spotify`, `amazon`, `netflix`, `twitch`, `twitter`, `reddit`, `linkedin`, `imdb`. Sin texto, abren la página principal.

Ejemplo: "abre el navegador y busca recetas de tarta" → la IA responde `busqueda: {sitio: "google", consulta: "recetas de tarta"}` → se abre `https://www.google.com/search?q=recetas%20de%20tarta`.

**Regla anti-sustitución:** si pides algo que no está en la lista, el prompt obliga a la IA a decir que no puede, en vez de elegir algo parecido (se agregó porque al pedir WhatsApp se abría Gmail).

### Cerrar aplicaciones

La IA puede pedir cerrar programas de la lista `CLOSABLE` con `taskkill /IM <exe> /F`.

**Riesgo aceptado:** cierra **todas** las ventanas de ese programa, no solo la que abrió Brinco. Se aceptó porque solo aplica a utilidades simples.

**Doble protección:** `explorer.exe` y `rundll32.exe` están marcados `closable=False`: no aparecen en la lista que ve la IA, y `runner.close()` los rechaza igual.

## Comandos

- **`/cerrar`** en el chat, **`Ctrl+Alt+Q`** (atajo global) o **clic derecho → Salir de Brinco**.

## Comportamientos de mascota

Los tiempos están en [`config.py`](../brinco/config.py) y [`behavior/autonomy.py`](../brinco/behavior/autonomy.py).

### Cómo decide qué sentir

1. **Estado interno** ([`behavior/mood.py`](../brinco/behavior/mood.py)): ánimo (−1 a 1), energía (0 a 1) y aburrimiento (0 a 1). Cambia con el tiempo y con lo que pasa. La cara de reposo sale de ese estado con reglas fijas: **nunca cambia de humor al azar**.
2. **Afinidad** (0-100, se guarda en disco): cuánto te quiere. Cambia despacio. Al chatear, la IA decide cuánto sube o baja (−5 a +5) según cómo la trataste, no según su emoción: si le cuentas algo triste se pone triste, pero no te quiere menos.
3. **Eventos** ([`behavior/events.py`](../brinco/behavior/events.py)): cuando pasa algo, la cara reacciona al instante con una regla fija y la IA decide la emoción final, la frase y cuánto cambian su ánimo y su cariño. Si la IA no está disponible, se usa la regla fija completa.

### Por su cuenta (sin que le hables)

| Situación | Qué hace | ¿Usa IA? |
|---|---|---|
| No tocas teclado ni mouse por 5 min | Se va a su casita (esquina inferior derecha) y se duerme | No |
| Vuelves después de 10+ min | Se despierta y te saluda | Sí |
| Primer uso del día (6 a 23 h) | Te da los buenos días | Sí |
| Estás en la PC entre las 0 y las 5 h | Te manda a dormir (una vez por noche) | Sí |
| Usas una app nueva por 45+ s | A veces comenta lo que haces (máx. 1 cada 15 min) | Sí |
| Estás en la PC sin hacerle caso ~20 min | Se aburre, se acerca a tu cursor y te pide atención (máx. 1 cada 15 min) | Sí |
| Cada 30 min | Te cuenta un dato curioso (se piden de a 8 en una sola llamada) | 1 de cada 8 |
| Ignorada 45 min mientras usas la PC | Se desespera | No |
| Muy contenta | Aparece un **hijito** que rebota 25 s | No |
| Energía muy baja | Se va a dormir una siesta | No |
| Juego o video en pantalla completa | Se esconde hasta que salgas | No |
| Recordatorio vencido | Te avisa (aunque hayas reiniciado la app) | No |

Entre dos cosas dichas por iniciativa propia pasan **al menos 4 minutos**. Con **No molestar** (ícono de la bandeja) no habla sola, pero sigue reaccionando si la tocas o le escribes.

### Siempre

- **Sigue al cursor**: la probabilidad de saltar hacia el mouse varía sola entre 0,4 y 0,9 cada 20 s.
- **Se sube a las ventanas**: se para sobre el borde superior de la ventana que estás usando (no en ventanas maximizadas). Si la mueves, la lleva encima; si cambias de ventana o se sale por el borde, se cae.
- **Energía según el humor**: con afinidad alta salta más alto y más seguido; cansada o resentida, más lento.
- **Vida en reposo**: respira, parpadea, mira el cursor cuando está cerca, y cada tanto mira de costado o se estira.
- **Mordisco cosmético**: una animación hacia el cursor. **No intercepta ni simula clics ni teclas.**
- **Modo maligno** (solo si la IA lo elige, dura 7 s): cara siniestra, globo rojo, persigue el cursor y muerde.
- **Chat abierto**: no salta; si estaba en el aire, cae y se queda quieta para que escribas tranquilo. La respuesta queda visible mientras el chat esté abierto.

### Presupuesto de IA

| Tipo | Modelo | Tope diario |
|---|---|---|
| Chat | `openai/gpt-oss-120b` | 600 |
| Reacciones a eventos | `openai/gpt-oss-120b` | 150 (máx. 30 por hora) |
| Datos curiosos y resúmenes de memoria | `openai/gpt-oss-20b` | 40 |

Si Groq responde "límite alcanzado", el chat espera solo hasta 20 s y reintenta; el resto se pausa 10 minutos. El consumo del día aparece en el menú del ícono de la bandeja.

## Reacciones al mouse

| Gesto | Cara inmediata | Después |
|---|---|---|
| Pasar el mouse suavemente por encima | Cariñosa | La IA decide (normalmente le encanta) |
| Mantener apretado 0,6 s sin mover | Eufórica (cosquillas) | La IA decide |
| Lanzarla | Eufórica si te quiere, sorprendida si no | La IA decide |
| 3 lanzamientos en 10 s | Enojada | La IA decide (mareada, harta) |
| Sacudirla (8+ cambios de dirección) | Mareada/vomitando | La IA decide qué dice |
| Doble clic | Salta hacia el cursor | La IA decide |

Si el mismo gesto se repite antes de 6 s, solo cambia la cara (no se gasta IA).

## Lo que se pidió y NO se implementó (y por qué)

| Idea | Por qué no |
|---|---|
| Usar la cámara a escondidas para sacarte una foto y amenazarte si no le hablas | Es el patrón de un spyware real. Vigilancia encubierta + coerción no es una "mascota molesta", es software dañino, más todavía si otras personas lo usan. |
| Que "saque un arma" y te persiga | Refuerza el mismo patrón de amenaza. Se reemplazó por seguir el cursor, energía según el humor y el modo maligno con mordisco cosmético. |
| "Control total" de la computadora | Se hizo como una lista cerrada de 45 acciones. Un modelo de lenguaje con acceso libre a la consola es una superficie de ataque real (inyección de comandos, prompt injection). |
| Mandar mensajes automáticamente (ej. escribir en WhatsApp) | Un mensaje mal armado, o texto malicioso que Brinco lea en algún lado, podría enviarse a una persona real sin tu confirmación. `whatsapp` solo **abre** WhatsApp Web. |

Una versión **consentida** de esas ideas (una foto graciosa que Brinco pida antes cada vez, o mensajes con confirmación uno por uno) se puede charlar aparte, pero nunca encubierta ni automática.
