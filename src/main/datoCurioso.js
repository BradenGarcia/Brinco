// datoCurioso.js: pide a Groq un dato curioso breve en español, evitando repetir los ultimos mostrados.
const URL_API = 'https://api.groq.com/openai/v1/chat/completions';

async function datoCurioso(evitar = []) {
  const clave = process.env.GROQ_API_KEY;
  if (!clave) return { ok: false, texto: null };

  const modelo = process.env.GROQ_MODELO || 'llama-3.3-70b-versatile';

  const prompt = evitar.length
    ? `Dame un dato curioso real, breve (maximo 20 palabras), en español. Que sea distinto a estos que ya use: ${evitar.join(' | ')}. Respondé SOLO con el dato, sin comillas ni introduccion.`
    : `Dame un dato curioso real, breve (maximo 20 palabras), en español. Respondé SOLO con el dato, sin comillas ni introduccion.`;

  const cuerpo = {
    model: modelo,
    messages: [{ role: 'user', content: prompt }],
    temperature: 0.9,
    max_tokens: 60
  };

  const controlador = new AbortController();
  const tiempoLimite = setTimeout(() => controlador.abort(), 10000);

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

    if (!respuestaHttp.ok) return { ok: false, texto: null };

    const datos = await respuestaHttp.json();
    const texto = datos.choices[0].message.content.trim().slice(0, 200);

    return texto ? { ok: true, texto } : { ok: false, texto: null };

  } catch (error) {
    console.error('Error al pedir dato curioso:', error.message);
    return { ok: false, texto: null };

  } finally {
    clearTimeout(tiempoLimite);
  }
}

module.exports = { datoCurioso };
