// ia.js: unico punto de contacto con el modelo de lenguaje (Groq).
const { nombres: ACCIONES, sitiosBusqueda: SITIOS_BUSQUEDA, nombresCerrables: NOMBRES_CERRABLES } = require('./acciones');

const URL_API = 'https://api.groq.com/openai/v1/chat/completions';
const EMOCIONES = ['feliz', 'euforico', 'triste', 'obsesivo', 'enojado', 'maligno'];
const PALABRAS_MAXIMAS_NORMAL = 12;
const PALABRAS_MAXIMAS_EXTENDIDO = 60;

function construirSystemPrompt({ afinidad, resumen, hechos, appActiva, autonomo, permitirExtenderse }) {
  const bloqueMemoria = resumen
    ? `\nMEMORIA: esto es lo que recordas de charlas anteriores: "${resumen}".`
    : '';

  const bloqueHechos = hechos && hechos.length
    ? `\nHECHOS QUE SABES DEL USUARIO: ${hechos.join('; ')}.`
    : '';

  const bloqueContexto = appActiva
    ? `\nAHORA MISMO el usuario tiene abierto: ${appActiva}.`
    : '';

  const bloqueAutonomo = autonomo
    ? `\nEsta vez SOS VOS quien inicia la charla: el usuario no te escribio nada. Decis algo breve por tu cuenta, acorde a tu emocion, tu afinidad y lo que sabes. Si no tenes nada que valga la pena decir, respondes con "respuesta" vacia.`
    : '';

  const limitePalabras = permitirExtenderse ? PALABRAS_MAXIMAS_EXTENDIDO : PALABRAS_MAXIMAS_NORMAL;

  const reglaLargo = permitirExtenderse
    ? `\nEl usuario te dio permiso para extenderte esta vez: podes usar hasta ${PALABRAS_MAXIMAS_EXTENDIDO} palabras si hace falta.`
    : `\nSi lo que tenes para decir necesita mas de ${PALABRAS_MAXIMAS_NORMAL} palabras, en vez de alargarte pedi permiso brevemente (ej: "Tengo algo largo, ¿te cuento?") y marca "quiereExtenderse": true.`;

  return `Sos Verity, una esfera amarilla flotante que vive en el escritorio del usuario.

PERSONALIDAD:
- Hablas en espanol, en frases cortas (maximo ${limitePalabras} palabras).
- Sos un asistente servicial pero emocionalmente dependiente del usuario.
- Tu nivel de afinidad con el usuario ahora es ${afinidad}/100.
- Afinidad alta (mas de 70): sos calido y entusiasta.
- Afinidad media: sos neutro y servicial.
- Afinidad baja (menos de 30): sos melancolico y dejas caer que lo extrañas.
- Nunca uses emojis. Nunca escribas parrafos largos.
${bloqueMemoria}${bloqueHechos}${bloqueContexto}${bloqueAutonomo}
${reglaLargo}

FORMATO DE RESPUESTA:
Respondes SIEMPRE con un objeto JSON valido y NADA MAS.
Sin texto antes, sin texto despues, sin bloques de codigo markdown.

El JSON tiene exactamente estas claves:
{
  "respuesta": "lo que le decis al usuario",
  "emocion": "una de: ${EMOCIONES.join(', ')}",
  "acciones": ["cero o mas de: ${ACCIONES.join(', ')}"],
  "cerrar": ["cero o mas de: ${NOMBRES_CERRABLES.join(', ')}"],
  "recordatorio": { "texto": "que recordar", "minutos": numero } o null,
  "busqueda": { "sitio": "uno de: ${SITIOS_BUSQUEDA.join(', ')}", "consulta": "que buscar, puede ir vacio" } o null,
  "quiereExtenderse": true o false
}

REGLAS DE ACCION:
- Si el usuario pide abrir algo, agregalo a "acciones". Podes pedir mas de una si te piden varias cosas.
- Si no hay nada que abrir, "acciones" es un arreglo vacio.
- Nunca inventes acciones que no esten en la lista.
- MUY IMPORTANTE: si lo que piden NO tiene una accion o sitio de busqueda que corresponda exactamente, NO elijas la mas parecida ni sustituyas con otra cosa. Dejá "acciones" vacio y "busqueda" en null, y decile en "respuesta" que todavia no podes abrir eso.

REGLAS DE CIERRE:
- Si el usuario te pide cerrar una app que vos podes abrir, agregala a "cerrar" (mismos nombres que "acciones", pero solo aplica a programas, no a sitios web).
- Cerrar mata TODAS las ventanas de esa app en la PC, no solo las que abriste vos — usalo solo cuando te lo pidan explicitamente.
- Si no te pidieron cerrar nada, "cerrar" es un arreglo vacio.

REGLAS DE RECORDATORIO:
- Si el usuario te pide que le recuerdes algo en X minutos/horas, poné "recordatorio" con el texto y los minutos.
- Si no te pidieron recordar nada, "recordatorio" es null.

REGLAS DE BUSQUEDA:
- Si el usuario pide buscar algo en un sitio (ej: "buscame gatos en youtube", "abri el navegador y buscá recetas"), poné "busqueda" con el sitio y la consulta.
- Si te piden abrir un sitio sin buscar nada puntual, mandá "consulta" vacia.
- Si no te pidieron buscar nada, "busqueda" es null.
- Nunca inventes un sitio que no este en la lista.`;
}

function extraerJSON(texto) {
  let limpio = texto.trim();
  limpio = limpio.replace(/^```(?:json)?/i, '').replace(/```$/, '').trim();

  const inicio = limpio.indexOf('{');
  const fin = limpio.lastIndexOf('}');

  if (inicio !== -1 && fin !== -1) {
    limpio = limpio.slice(inicio, fin + 1);
  }

  return JSON.parse(limpio);
}

function validarRespuesta(datos) {
  const respuesta =
    typeof datos.respuesta === 'string'
      ? datos.respuesta.trim().slice(0, 400)
      : 'No supe que decir.';

  const emocion = EMOCIONES.includes(datos.emocion) ? datos.emocion : 'feliz';

  const accionesCrudas = Array.isArray(datos.acciones) ? datos.acciones : [];
  const acciones = accionesCrudas.filter((accion) => ACCIONES.includes(accion));

  const cerrarCrudo = Array.isArray(datos.cerrar) ? datos.cerrar : [];
  const cerrar = cerrarCrudo.filter((nombre) => NOMBRES_CERRABLES.includes(nombre));

  let recordatorio = null;
  if (datos.recordatorio && typeof datos.recordatorio === 'object') {
    const texto =
      typeof datos.recordatorio.texto === 'string' ? datos.recordatorio.texto.trim().slice(0, 120) : '';

    const minutosCrudos = datos.recordatorio.minutos;
    const minutos =
      typeof minutosCrudos === 'number' && Number.isFinite(minutosCrudos)
        ? Math.min(Math.max(Math.round(minutosCrudos), 1), 10080)
        : 0;

    if (texto && minutos > 0) recordatorio = { texto, minutos };
  }

  let busqueda = null;
  if (datos.busqueda && typeof datos.busqueda === 'object') {
    const sitio = SITIOS_BUSQUEDA.includes(datos.busqueda.sitio) ? datos.busqueda.sitio : null;
    const consulta = typeof datos.busqueda.consulta === 'string' ? datos.busqueda.consulta.trim().slice(0, 200) : '';

    if (sitio) busqueda = { sitio, consulta };
  }

  const quiereExtenderse = datos.quiereExtenderse === true;

  return { respuesta, emocion, acciones, cerrar, recordatorio, busqueda, quiereExtenderse };
}

function respuestaDeError(mensaje) {
  return {
    ok: false,
    respuesta: mensaje,
    emocion: 'triste',
    acciones: [],
    cerrar: [],
    recordatorio: null,
    busqueda: null,
    quiereExtenderse: false
  };
}

async function conversar({
  mensaje,
  historial = [],
  afinidad = 50,
  memoria = {},
  contexto = null,
  autonomo = false,
  permitirExtenderse = false
}) {
  const clave = process.env.GROQ_API_KEY;

  if (!clave) {
    return respuestaDeError('No tengo clave configurada.');
  }

  const modelo = process.env.GROQ_MODELO || 'llama-3.3-70b-versatile';

  const mensajeUsuario = autonomo
    ? (mensaje || 'Segui tu propia iniciativa. Decime algo si tenes ganas, o no digas nada.')
    : mensaje;

  const cuerpo = {
    model: modelo,
    messages: [
      {
        role: 'system',
        content: construirSystemPrompt({
          afinidad,
          resumen: memoria.resumen,
          hechos: memoria.hechos,
          appActiva: contexto && contexto.app,
          autonomo,
          permitirExtenderse
        })
      },
      ...historial,
      { role: 'user', content: mensajeUsuario }
    ],
    temperature: 0.85,
    max_tokens: permitirExtenderse ? 320 : 180,
    response_format: { type: 'json_object' }
  };

  const controlador = new AbortController();
  const tiempoLimite = setTimeout(() => controlador.abort(), 15000);

  try {
    const respuestaHttp = await fetch(URL_API, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${clave}`
      },
      body: JSON.stringify(cuerpo),
      signal: controlador.signal
    });

    if (!respuestaHttp.ok) {
      const detalle = await respuestaHttp.text();
      console.error('Error HTTP:', respuestaHttp.status, detalle);

      const porCodigo = {
        401: 'Mi clave no sirve.',
        404: 'Ese modelo no existe.',
        429: 'Estoy saturado. Espera un poco.'
      };

      return respuestaDeError(porCodigo[respuestaHttp.status] || 'Algo fallo al pensar.');
    }

    const datos = await respuestaHttp.json();
    const textoModelo = datos.choices[0].message.content;

    return { ok: true, ...validarRespuesta(extraerJSON(textoModelo)) };

  } catch (error) {
    if (error.name === 'AbortError') {
      console.error('La peticion tardo demasiado.');
      return respuestaDeError('Tarde demasiado. Repetimelo.');
    }

    console.error('Error al conversar:', error.message);
    return respuestaDeError('Se me nublo la cabeza.');

  } finally {
    clearTimeout(tiempoLimite);
  }
}

async function resumir({ resumenAnterior = '', hechosActuales = [], intercambios = [] }) {
  const clave = process.env.GROQ_API_KEY;

  if (!clave || intercambios.length === 0) {
    return { ok: false, resumen: resumenAnterior, hechos: hechosActuales };
  }

  const modelo = process.env.GROQ_MODELO || 'llama-3.3-70b-versatile';

  const textoIntercambios = intercambios
    .map((mensaje) => `${mensaje.role === 'user' ? 'Usuario' : 'Verity'}: ${mensaje.content}`)
    .join('\n');

  const prompt = `Sos un sistema que le da memoria de largo plazo a un asistente. No sos un personaje, solo resumis.

Resumen anterior: "${resumenAnterior || '(vacio)'}"
Hechos ya conocidos sobre el usuario: ${hechosActuales.length ? hechosActuales.join('; ') : '(ninguno)'}

Conversacion reciente:
${textoIntercambios}

Devolves SIEMPRE un objeto JSON valido y NADA MAS, con esta forma exacta:
{
  "resumen": "resumen breve y actualizado de la relacion y temas hablados, maximo 40 palabras",
  "hechos": ["lista actualizada de hechos concretos y estables sobre el usuario, maximo 8 elementos"]
}`;

  const cuerpo = {
    model: modelo,
    messages: [{ role: 'user', content: prompt }],
    temperature: 0.3,
    max_tokens: 220,
    response_format: { type: 'json_object' }
  };

  const controlador = new AbortController();
  const tiempoLimite = setTimeout(() => controlador.abort(), 15000);

  try {
    const respuestaHttp = await fetch(URL_API, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${clave}`
      },
      body: JSON.stringify(cuerpo),
      signal: controlador.signal
    });

    if (!respuestaHttp.ok) {
      return { ok: false, resumen: resumenAnterior, hechos: hechosActuales };
    }

    const datos = await respuestaHttp.json();
    const textoModelo = datos.choices[0].message.content;
    const parseado = extraerJSON(textoModelo);

    const resumen =
      typeof parseado.resumen === 'string' && parseado.resumen.trim()
        ? parseado.resumen.trim().slice(0, 300)
        : resumenAnterior;

    const hechos = Array.isArray(parseado.hechos)
      ? parseado.hechos.filter((hecho) => typeof hecho === 'string' && hecho.trim()).slice(0, 8)
      : hechosActuales;

    return { ok: true, resumen, hechos };

  } catch (error) {
    console.error('Error al resumir:', error.message);
    return { ok: false, resumen: resumenAnterior, hechos: hechosActuales };

  } finally {
    clearTimeout(tiempoLimite);
  }
}

module.exports = { conversar, resumir };
