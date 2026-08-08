// autonomia.js: decide CUANDO Verity habla sin que el usuario le escriba.
const INTERVALO_MS = 10000;

let intervaloId = null;

function probabilidadDeHablar(afinidad) {
  return afinidad < 30 ? 0.28 : 0.14;
}

async function tick({ revisarRecordatorios, obtenerAfinidad, hablarPorIniciativa, intentarSorpresa, emitirMensaje, puedeHablar }) {
  if (!puedeHablar()) return;

  const vencidos = revisarRecordatorios();

  if (vencidos.length > 0) {
    for (const recordatorio of vencidos) {
      emitirMensaje({
        ok: true,
        respuesta: recordatorio.texto,
        emocion: 'feliz',
        acciones: [],
        recordatorio: null,
        busqueda: null,
        quiereExtenderse: false
      });
    }
    return;
  }

  if (intentarSorpresa) intentarSorpresa();

  if (Math.random() >= probabilidadDeHablar(obtenerAfinidad())) return;

  const resultado = await hablarPorIniciativa();

  if (resultado && resultado.ok && resultado.respuesta) {
    emitirMensaje(resultado);
  }
}

function iniciar(dependencias) {
  if (intervaloId) return;
  tick(dependencias);
  intervaloId = setInterval(() => tick(dependencias), INTERVALO_MS);
}

function detener() {
  if (intervaloId) {
    clearInterval(intervaloId);
    intervaloId = null;
  }
}

module.exports = { iniciar, detener };
