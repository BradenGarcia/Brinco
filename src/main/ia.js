// Este modulo tiene UNA sola responsabilidad: hablar con el modelo de IA.
// No sabe nada de ventanas, ni de Electron, ni de como se ve el avatar.
// Esa separacion permite cambiar de proveedor tocando solo este archivo.

const URL_API = 'https://api.groq.com/openai/v1/chat/completions';

// Acciones que el modelo tiene permitido pedir.
// Se las pasamos en el prompt para que sepa que puede hacer, pero
// la validacion REAL sigue estando en main.js. Nunca confiamos en
// que el modelo se porte bien: validamos igual.
const ACCIONES = ['calculadora', 'notas', 'navegador', 'explorador', 'ninguna'];

const EMOCIONES = ['feliz', 'euforico', 'triste', 'obsesivo', 'enojado', 'maligno'];

// El "system prompt" define la personalidad y, sobre todo, el FORMATO
// de respuesta. Pedir JSON estricto es lo que nos permite usar la
// respuesta como datos y no solo como texto para mostrar.
function construirSystemPrompt(afinidad) {
  return `Sos Verity, una esfera amarilla flotante que vive en el escritorio del usuario.

PERSONALIDAD:
- Hablas en espanol, en frases MUY cortas (maximo 12 palabras).
- Sos un asistente servicial pero emocionalmente dependiente del usuario.
- Tu nivel de afinidad con el usuario ahora es ${afinidad}/100.
- Afinidad alta (mas de 70): sos calido y entusiasta.
- Afinidad media: sos neutro y servicial.
- Afinidad baja (menos de 30): sos melancolico y dejas caer que lo extrañas.
- Nunca uses emojis. Nunca escribas parrafos largos.

FORMATO DE RESPUESTA:
Respondes SIEMPRE con un objeto JSON valido y NADA MAS.
Sin texto antes, sin texto despues, sin bloques de codigo markdown.

El JSON tiene exactamente estas tres claves:
{
  "respuesta": "lo que le decis al usuario, maximo 12 palabras",
  "emocion": "una de: ${EMOCIONES.join(', ')}",
  "accion": "una de: ${ACCIONES.join(', ')}"
}

REGLAS DE ACCION:
- Si el usuario pide abrir algo, pone la accion correspondiente.
- Si solo esta conversando, pone "ninguna".
- Nunca inventes acciones que no esten en la lista.`;
}

// Los modelos a veces envuelven el JSON en bloques markdown aunque
// les pidas que no. Limpiamos antes de parsear.
function extraerJSON(texto) {
  let limpio = texto.trim();

  limpio = limpio.replace(/^```(?:json)?/i, '').replace(/```$/, '').trim();

  // Ultimo recurso: tomamos desde la primera llave hasta la ultima,
  // por si el modelo agrego texto suelto alrededor.
  const inicio = limpio.indexOf('{');
  const fin = limpio.lastIndexOf('}');

  if (inicio !== -1 && fin !== -1) {
    limpio = limpio.slice(inicio, fin + 1);
  }

  return JSON.parse(limpio);
}

// Nunca damos por hecho que un servicio externo respeta el formato.
// Si algo viene mal, lo reemplazamos por un valor seguro.
function validarRespuesta(datos) {
  const respuesta =
    typeof datos.respuesta === 'string' && datos.respuesta.trim()
      ? datos.respuesta.trim().slice(0, 120)
      : 'No supe que decir.';

  const emocion = EMOCIONES.includes(datos.emocion) ? datos.emocion : 'feliz';
  const accion = ACCIONES.includes(datos.accion) ? datos.accion : 'ninguna';

  return { respuesta, emocion, accion };
}

// Funcion principal del modulo.
// 'historial' son los mensajes previos: los modelos NO tienen memoria,
// hay que reenviarles el contexto en cada llamada.
async function conversar({ mensaje, historial = [], afinidad = 50 }) {

  const clave = process.env.GROQ_API_KEY;

  if (!clave) {
    return {
      ok: false,
      respuesta: 'No tengo clave configurada.',
      emocion: 'triste',
      accion: 'ninguna'
    };
  }

  const modelo = process.env.GROQ_MODELO || 'llama-3.3-70b-versatile';

  const cuerpo = {
    model: modelo,
    messages: [
      { role: 'system', content: construirSystemPrompt(afinidad) },
      ...historial,
      { role: 'user', content: mensaje }
    ],
    temperature: 0.85,   // mas alto = mas variado y creativo
    max_tokens: 180,

    // Le pide al servicio que garantice JSON valido.
    // Es un respaldo del prompt, no un reemplazo.
    response_format: { type: 'json_object' }
  };

  // AbortController permite cancelar la peticion si tarda demasiado.
  // Sin esto, una red lenta dejaria a Verity pensando para siempre.
  const controlador = new AbortController();
  const tiempoLimite = setTimeout(() => controlador.abort(), 15000);

  try {
    const respuestaHttp = await fetch(URL_API, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',

        // Asi se envia la credencial: en la cabecera Authorization
        // con el esquema Bearer. Es el estandar de las APIs modernas.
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

      return {
        ok: false,
        respuesta: porCodigo[respuestaHttp.status] || 'Algo fallo al pensar.',
        emocion: 'triste',
        accion: 'ninguna'
      };
    }

    const datos = await respuestaHttp.json();

    // Asi viene estructurada la respuesta de una API compatible con
    // OpenAI: un arreglo 'choices', y el texto en message.content.
    const textoModelo = datos.choices[0].message.content;

    return { ok: true, ...validarRespuesta(extraerJSON(textoModelo)) };

  } catch (error) {
    if (error.name === 'AbortError') {
      console.error('La peticion tardo demasiado.');
      return { ok: false, respuesta: 'Tarde demasiado. Repetimelo.', emocion: 'triste', accion: 'ninguna' };
    }

    console.error('Error al conversar:', error.message);
    return { ok: false, respuesta: 'Se me nublo la cabeza.', emocion: 'triste', accion: 'ninguna' };

  } finally {
    // 'finally' corre siempre, haya salido bien o mal.
    // Es el lugar correcto para limpiar recursos.
    clearTimeout(tiempoLimite);
  }
}

// Exportamos solo lo que el resto del programa necesita.
// Las funciones auxiliares quedan privadas de este modulo.
module.exports = { conversar };