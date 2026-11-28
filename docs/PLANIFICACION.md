# Brinco: análisis y planificación

**Autor:** Braden Raid Garcia Cerpa · **Actualizado:** 27/11/2026 · **Versión:** 2.1

## 1. Qué es

Brinco es una **mascota de escritorio con IA**: una bolita amarilla que vive sobre las demás ventanas, salta con física real, se sube encima de la ventana que estás usando, tiene emociones y conversa contigo a través de un modelo de lenguaje (Groq). Además de acompañar, es una **asistente**: responde preguntas, abre programas, sitios y búsquedas, te dice el clima y te pone recordatorios.

Lo que la diferencia de un chatbot es el **vínculo**: tiene un estado interno (ánimo, energía, aburrimiento) y una afinidad contigo que cambian según lo que pasa y cómo la tratas.

## 2. Cómo funciona

```
 Mouse / teclado / Windows                              Groq (IA)
          │                                                 ▲
          ▼                                                 │ ai/assistant.py
 ui/window.py ──señales──►  pet.py (cerebro) ───────────────┘ (en segundo plano)
 (clic, caricias,            │   │   │   │
  lanzar, chat)              │   │   │   └─► actions/    abrir / buscar / cerrar (lista cerrada)
          ▲                  │   │   └─────► memory/     afinidad, ánimo, charla, datos tuyos (JSON)
          │ cara, mensaje,   │   └─────────► behavior/   ánimo, eventos, autonomía, física (lógica pura)
          │ saltos           └─────────────► system/     ventana activa, ausencia, pantalla completa
 ui/avatar.py (dibujo 60 fps)
```

1. **Cada 16 ms** la física calcula la nueva posición: gravedad, rebotes, paredes entre monitores y la ventana activa como plataforma.
2. **Cuando pasa algo** (la lanzas, la acaricias, vuelves a la PC...), la cara cambia al instante con una regla fija y la IA decide la emoción real, la frase y cuánto cambia su cariño.
3. **Cuando le escribes**, la IA recibe tu mensaje, la charla reciente, la fecha y la hora, lo que estás haciendo, cómo se siente y lo que sabe de ti. Responde un JSON que se valida antes de ejecutar nada.
4. **Cada 5 s** se actualiza su estado interno y la autonomía decide si corresponde hacer algo (dormir, saludar, comentar), siempre con tiempos mínimos y topes de consumo.

## 3. Historial de versiones

### v2.1: más inteligente, emociones coherentes y menos consumo

| Problema | Solución |
|---|---|
| Respuestas cortísimas (máx. 12 palabras) y sin contexto | Personalidad definida, ejemplos, hasta 35 palabras (100 con permiso), fecha/hora, app activa, eventos recientes y memoria en cada mensaje |
| Olvidaba la charla al reiniciar | Historial de 12 mensajes y datos tuyos guardados en disco al instante |
| El modelo Llama 3.3 ya no existía y Qwen fallaba el formato el 70 % de las veces | `gpt-oss-120b` (10/10 en las pruebas) + uso del texto si el modelo no arma el JSON |
| Emociones al azar y afinidad que caía a 0 en ~3 minutos sin tocarla | Estado interno (ánimo, energía, aburrimiento) con reglas fijas; la IA decide la afinidad según el trato |
| Reacciones fijas ("lanzar = +3 siempre") | Cara inmediata + reacción pensada por la IA según el contexto |
| Hablaba sola al azar ~50 veces por hora | Habla solo cuando pasa algo, con 4 min mínimos entre mensajes y topes diarios (máx. 15/h, normalmente pocas) |
| Se ponía triste aunque estuvieras trabajando o fuera de la PC | Distingue "te fuiste" (duerme) de "estás pero no le haces caso" (se aburre) |
| **Bug:** se teletransportaba 400 px al cruzar entre monitores desalineados | Colisiones reales contra el área de cada pantalla |
| **Bug:** rebotaba para siempre sin quedarse quieta | Contacto exacto con el piso y freno de rebotes chicos |
| **Bug:** saltaba sin parar alrededor de la casita | Se queda quieta al llegar |
| **Bug:** se trababa por perder movimientos de menos de 1 píxel | Posición con decimales |
| **Bug:** quedaba congelada en el aire con el chat abierto | Cae y se queda quieta |
| Los mensajes desaparecían a los 4 s aunque fueran largos | Duración según el largo; con el chat abierto quedan visibles |

**Nuevo:** se sube a las ventanas (estilo Shimeji), caricias con el mouse, 4 caras nuevas, clima real, se esconde en pantalla completa, duerme cuando te vas, ícono en la bandeja con "No molestar" y consumo de IA, 52 tests.

### v2.0: reescritura

De Electron/JavaScript a Python + PySide6, con carpetas ordenadas, configuración centralizada y tests. Se renombró de "Verity" (nombre ya existente) a Brinco.

## 4. Riesgos que quedan

1. **Límites de Groq gratis**: ~1.000 pedidos por día y 8.000 tokens por minuto por modelo. Con los topes actuales sobra para un día normal, pero chatear muy rápido puede dar esperas de algunos segundos.
2. **Privacidad**: a Groq se envían tus mensajes, el programa que usas y el título de la ventana (se puede apagar con `BRINCO_VER_TITULOS=no`). Si se distribuye, hay que avisarlo en una política de privacidad.
3. **Instalación técnica**: todavía hace falta Python. Para que la use otra persona, falta un `.exe`.
4. **Solo Windows** para las funciones del escritorio (ventanas, ausencia, acciones).

## 5. Próximos pasos

| Prioridad | Mejora | Detalle |
|---|---|---|
| 1 | **Ejecutable `.exe` + instalador** | PyInstaller + Inno Setup. Que se pueda instalar sin Python |
| 2 | **Ventana de configuración** | Clave de Groq, ciudad, frecuencia, iniciar con Windows, ver y borrar lo que recuerda de ti |
| 3 | **Voz** | Hablarle manteniendo una tecla (Whisper en Groq, ya disponible en tu cuenta) y que responda en voz alta |
| 4 | **Modo foco / Pomodoro** | Se duerme mientras trabajas, te avisa el descanso y lo festeja |
| 5 | **Caminar por los bordes** | Trepar por los costados de las ventanas como los Shimeji |
| 6 | **Historial visible** | Panel desplegable con la conversación completa |
| 7 | **Más acciones** | Carpetas (Descargas, Documentos), volumen, pausar música, temporizador |
| 8 | **Skins** | Colores y caras nuevas (son datos en `ui/faces.py`) |
| 9 | **IA local opcional** | Ollama: gratis, sin internet y privado |
| 10 | **CI en GitHub** | Correr los tests en cada push |

## 6. Cómo agregar cosas

- **Una acción**: una línea en `ACTIONS` (`actions/catalog.py`). La IA la ve sola.
- **Una emoción**: valor en `PetState` (`behavior/mood.py`), su `FaceStyle` en `ui/faces.py` y, si la IA puede elegirla, agregarla a `AI_EMOTIONS` y `EMOTION_VALENCE`.
- **Un evento** (algo a lo que reacciona): valor en `Event` y su reacción de respaldo en `behavior/events.py`; dispararlo desde `pet.py` con `on_event(...)`.
- **Tiempos, física, topes**: `config.py`, `behavior/autonomy.py`, `ai/budget.py`.
- **Personalidad**: `PERSONA` en `ai/prompts.py`.
