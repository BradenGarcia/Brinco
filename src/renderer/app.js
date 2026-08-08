// app.js: logica del renderer; muestra el avatar y habla con main.js por IPC.
const avatar = document.getElementById('avatar');
const panel = document.getElementById('panel');
const mensaje = document.getElementById('mensaje');
const entrada = document.getElementById('entrada');
const cara = document.querySelector('.cara');

const TAM = {
  cerrado: { ancho: 95, alto: 95 },
  panel:   { ancho: 300, alto: 230 },
  mensaje: { ancho: 300, alto: 230 }
};

function redimensionar(tam) {
  window.avatarAPI.redimensionar(tam.ancho, tam.alto);
}

const ESTADOS = Object.freeze({
  FELIZ: 'feliz',
  EUFORICO: 'euforico',
  TRISTE: 'triste',
  OBSESIVO: 'obsesivo',
  ENOJADO: 'enojado',
  MALIGNO: 'maligno',
  VOMITANDO: 'vomitando',
  DORMIDO: 'dormido',
  DESESPERADO: 'desesperado',
  PENSANDO: 'pensando',
  HABLANDO: 'hablando'
});

let estadoActual = ESTADOS.FELIZ;
let temporizadorReposo = null;

function cambiarEstado(nuevoEstado) {
  if (estadoActual === nuevoEstado) return;

  if (temporizadorReposo) {
    clearTimeout(temporizadorReposo);
    temporizadorReposo = null;
  }

  avatar.classList.remove('estado-' + estadoActual);
  avatar.classList.add('estado-' + nuevoEstado);
  estadoActual = nuevoEstado;

  // Garantiza al menos un mordisco por episodio maligno: el intervalo de gestos (20s)
  // rara vez cae dentro de la ventana activa de maligno (~7s) por si solo.
  if (nuevoEstado === ESTADOS.MALIGNO && typeof hacerMordisco === 'function') {
    hacerMordisco();
  }
}

function estadoTemporal(nuevoEstado, duracionMs) {
  cambiarEstado(nuevoEstado);
  temporizadorReposo = setTimeout(() => {
    cambiarEstado(estadoBase());
  }, duracionMs);
}

let afinidad = 50;

window.avatarAPI.alCambiarAfinidad((nuevaAfinidad) => {
  afinidad = nuevaAfinidad;
});

function notificarInteraccion(delta) {
  window.avatarAPI.registrarInteraccion(delta);
}

let dormido = false;
let desesperado = false;

window.avatarAPI.alCambiarCasita((enCasita) => {
  dormido = enCasita;
  cambiarEstado(estadoBase());
});

window.avatarAPI.alCambiarDesesperado((valor) => {
  desesperado = valor;
  cambiarEstado(estadoBase());
});

const UMBRALES = Object.freeze({
  EUFORICO: 85,
  FELIZ: 40,
  TRISTE: 18,
  OBSESIVO: 8
});

function estadoSegunHumor() {
  if (afinidad >= UMBRALES.EUFORICO) return ESTADOS.EUFORICO;
  if (afinidad >= UMBRALES.FELIZ)    return ESTADOS.FELIZ;
  if (afinidad >= UMBRALES.TRISTE)   return ESTADOS.TRISTE;
  if (afinidad >= UMBRALES.OBSESIVO) return ESTADOS.OBSESIVO;
  return ESTADOS.ENOJADO;
}

// Estado de "reposo" correcto segun las prioridades actuales: desesperado > dormido > humor.
// Usar esto (en vez de estadoSegunHumor() a secas) en cualquier fallback/reset para que
// desesperado/dormido no queden pisados por una reaccion o mensaje que termina.
function estadoBase() {
  return desesperado ? ESTADOS.DESESPERADO : (dormido ? ESTADOS.DORMIDO : estadoSegunHumor());
}

setInterval(() => {
  const ocupado = [ESTADOS.PENSANDO, ESTADOS.HABLANDO, ESTADOS.MALIGNO]
    .includes(estadoActual);

  if (!ocupado && !temporizadorReposo && !dormido && !desesperado) {
    cambiarEstado(estadoBase());
  }
}, 5000);

let temporizadorMensaje = null;

function mostrarMensaje(texto, estadoInmediato = ESTADOS.HABLANDO) {
  mensaje.textContent = texto;
  mensaje.classList.toggle('siniestro', estadoInmediato === ESTADOS.MALIGNO);
  mensaje.classList.remove('oculto');

  if (!panelAbierto) redimensionar(TAM.mensaje);

  cambiarEstado(estadoInmediato);

  if (temporizadorMensaje) clearTimeout(temporizadorMensaje);

  temporizadorMensaje = setTimeout(() => {
    mensaje.classList.add('oculto');
    if (!panelAbierto) redimensionar(TAM.cerrado);
    cambiarEstado(estadoBase());
  }, 4200);
}

function reaccionar(texto, emocion, forzarInmediato = false) {
  const mostrarYa = forzarInmediato || emocion === ESTADOS.MALIGNO;
  mostrarMensaje(texto, mostrarYa ? emocion : ESTADOS.HABLANDO);
  setTimeout(() => estadoTemporal(emocion, 2800), 4200);
}

window.avatarAPI.alMensajeProactivo((resultado) => {
  if (panelAbierto || esperandoRespuesta) return;
  if (!resultado || !resultado.respuesta) return;

  reaccionar(resultado.respuesta, resultado.emocion);
});

let clicsActivos = false;

function activarClics() {
  if (clicsActivos) return;
  clicsActivos = true;
  window.avatarAPI.permitirClics();
}

function desactivarClics() {
  if (!clicsActivos) return;
  clicsActivos = false;
  window.avatarAPI.ignorarClics();
}

let panelAbierto = false;

function abrirPanel() {
  panelAbierto = true;
  panel.classList.remove('oculto');
  redimensionar(TAM.panel);
  notificarInteraccion(4);
  window.avatarAPI.notificarPanelAbierto();
  entrada.focus();
}

function cerrarPanel() {
  panelAbierto = false;
  panel.classList.add('oculto');
  mensaje.classList.add('oculto');
  redimensionar(TAM.cerrado);
  window.avatarAPI.notificarPanelCerrado();
  cambiarEstado(estadoBase());
}

function alternarPanel() {
  if (panelAbierto) cerrarPanel();
  else abrirPanel();
}

window.addEventListener('contextmenu', (evento) => {
  evento.preventDefault();
  window.avatarAPI.mostrarMenu();
});

let historial = [];
const MAX_HISTORIAL = 8;
let esperandoRespuesta = false;

function recordar(rol, contenido) {
  historial.push({ role: rol, content: contenido });
  if (historial.length > MAX_HISTORIAL) {
    historial = historial.slice(-MAX_HISTORIAL);
  }
}

let ultimoPidioExtenderse = false;

entrada.addEventListener('keydown', async (evento) => {
  if (evento.key !== 'Enter') return;
  if (esperandoRespuesta) return;

  const texto = entrada.value.trim();
  if (!texto) return;

  entrada.value = '';

  if (texto.toLowerCase() === '/cerrar') {
    window.avatarAPI.cerrarApp();
    return;
  }

  esperandoRespuesta = true;

  const permisoParaExtenderse = ultimoPidioExtenderse;
  ultimoPidioExtenderse = false;

  cambiarEstado(ESTADOS.PENSANDO);

  const resultado = await window.avatarAPI.conversar({
    mensaje: texto,
    historial: historial,
    quiereExtenderPermiso: permisoParaExtenderse
  });

  esperandoRespuesta = false;

  if (resultado.ok) {
    recordar('user', texto);
    recordar('assistant', resultado.respuesta);
    ultimoPidioExtenderse = resultado.quiereExtenderse === true;
  }

  reaccionar(resultado.respuesta, resultado.emocion);
});

function animacionCorta(clase, duracionMs) {
  avatar.classList.add(clase);
  setTimeout(() => avatar.classList.remove(clase), duracionMs);
}

window.avatarAPI.alPreparar(() => avatar.classList.add('preparando'));

window.avatarAPI.alSaltar(() => {
  avatar.classList.remove('preparando');
  animacionCorta('saltando', 260);
});

window.avatarAPI.alRebotar(() => animacionCorta('rebotando', 340));

let arrastrando = false;
let desfaseX = 0, desfaseY = 0;
let inicioX = 0, inicioY = 0;
let ultimoX = 0, ultimoY = 0;
let lanzX = 0, lanzY = 0;
let signoAnteriorX = 0;
let inversionesDireccion = 0;
let lanzamientosRecientes = [];
let ultimoClienteX = 0;
let temporizadorClicSimple = null;
let temporizadorCosquillas = null;
let cosquillasDisparadas = false;

const UMBRAL_INVERSIONES_VOMITO = 8;
const UMBRAL_INVERSIONES_ENOJO = 4;
const VENTANA_LANZAMIENTOS_MS = 4000;
const UMBRAL_LANZAMIENTOS_ENOJO = 3;
const DURACION_COSQUILLAS_MS = 600;

const FRASES_COSQUILLAS = [
  '¡Jajaja, pará!',
  '¡Cosquillas no!',
  '¡Jeje, basta!',
  '¡Ahí no!'
];

avatar.addEventListener('mousedown', (evento) => {
  arrastrando = true;
  desfaseX = evento.clientX;
  desfaseY = evento.clientY;
  inicioX = ultimoX = evento.screenX;
  inicioY = ultimoY = evento.screenY;
  signoAnteriorX = 0;
  inversionesDireccion = 0;
  cosquillasDisparadas = false;
  window.avatarAPI.pausarRebote();

  temporizadorCosquillas = setTimeout(() => {
    cosquillasDisparadas = true;
    const frase = FRASES_COSQUILLAS[Math.floor(Math.random() * FRASES_COSQUILLAS.length)];
    notificarInteraccion(6);
    reaccionar(frase, ESTADOS.EUFORICO, true);
  }, DURACION_COSQUILLAS_MS);
});

avatar.addEventListener('dblclick', () => {
  if (temporizadorClicSimple) {
    clearTimeout(temporizadorClicSimple);
    temporizadorClicSimple = null;
  }
  window.avatarAPI.llamar();
});

window.addEventListener('mousemove', (evento) => {
  ultimoClienteX = evento.clientX;

  const elemento = document.elementFromPoint(evento.clientX, evento.clientY);
  const zonaUtil = elemento && elemento.closest('#avatar, #panel, #mensaje');

  if (zonaUtil || arrastrando || panelAbierto) activarClics();
  else desactivarClics();

  if (!arrastrando) {
    const rect = avatar.getBoundingClientRect();
    const centroX = rect.left + rect.width / 2;
    const centroY = rect.top + rect.height / 2;
    const dx = evento.clientX - centroX;
    const dy = evento.clientY - centroY;
    const distancia = Math.sqrt(dx * dx + dy * dy);
    const RADIO_NOTAR = 35;

    if (distancia < RADIO_NOTAR && distancia > 0) {
      cara.style.setProperty('--nx', ((dx / distancia) * 4) + 'px');
      cara.style.setProperty('--ny', ((dy / distancia) * 4) + 'px');
    } else {
      cara.style.removeProperty('--nx');
      cara.style.removeProperty('--ny');
    }
  }

  if (!arrastrando) return;

  lanzX = evento.screenX - ultimoX;
  lanzY = evento.screenY - ultimoY;
  ultimoX = evento.screenX;
  ultimoY = evento.screenY;

  if (temporizadorCosquillas) {
    const movimientoTotal = Math.abs(evento.screenX - inicioX) + Math.abs(evento.screenY - inicioY);
    if (movimientoTotal >= 5) {
      clearTimeout(temporizadorCosquillas);
      temporizadorCosquillas = null;
    }
  }

  const signoActual = Math.sign(lanzX);
  if (signoActual !== 0 && signoAnteriorX !== 0 && signoActual !== signoAnteriorX) {
    inversionesDireccion++;
  }
  if (signoActual !== 0) signoAnteriorX = signoActual;

  window.avatarAPI.moverVentana(
    evento.screenX - desfaseX,
    evento.screenY - desfaseY
  );
});

window.addEventListener('mouseup', (evento) => {
  if (!arrastrando) return;
  arrastrando = false;
  window.avatarAPI.reanudarRebote();

  if (temporizadorCosquillas) {
    clearTimeout(temporizadorCosquillas);
    temporizadorCosquillas = null;
  }

  if (cosquillasDisparadas) {
    cosquillasDisparadas = false;
    return;
  }

  const movimiento =
    Math.abs(evento.screenX - inicioX) + Math.abs(evento.screenY - inicioY);

  if (movimiento < 5) {
    if (temporizadorClicSimple) clearTimeout(temporizadorClicSimple);
    temporizadorClicSimple = setTimeout(() => {
      temporizadorClicSimple = null;
      alternarPanel();
    }, 250);
    return;
  }

  if (panelAbierto) return;

  window.avatarAPI.impulsar(lanzX, lanzY);

  if (inversionesDireccion >= UMBRAL_INVERSIONES_VOMITO) {
    notificarInteraccion(-16);
    reaccionar('¡Buaj! Me hiciste mal…', ESTADOS.VOMITANDO, true);
    return;
  }

  const ahora = Date.now();
  lanzamientosRecientes = lanzamientosRecientes.filter((t) => ahora - t < VENTANA_LANZAMIENTOS_MS);
  lanzamientosRecientes.push(ahora);

  if (inversionesDireccion >= UMBRAL_INVERSIONES_ENOJO || lanzamientosRecientes.length >= UMBRAL_LANZAMIENTOS_ENOJO) {
    lanzamientosRecientes = [];
    notificarInteraccion(-8);
    reaccionar('¡Basta de zarandearme!', ESTADOS.ENOJADO, true);
    return;
  }

  notificarInteraccion(3);
});

const GESTOS = ['gesto-mirar', 'gesto-estirar'];
const PROBABILIDAD_GESTO = 0.15;

function probabilidadMordisco() {
  return estadoActual === ESTADOS.MALIGNO ? 0.6 : 0.05;
}

function hacerMordisco() {
  const rect = avatar.getBoundingClientRect();
  const centroX = rect.left + rect.width / 2;
  const direccion = Math.sign(ultimoClienteX - centroX) || 1;
  avatar.style.setProperty('--mordisco-x', (direccion * 10) + 'px');
  avatar.classList.add('mordiendo');
  setTimeout(() => avatar.classList.remove('mordiendo'), 400);
}

setInterval(() => {
  if (dormido || desesperado || panelAbierto || arrastrando) return;

  if (Math.random() < probabilidadMordisco()) {
    hacerMordisco();
    return;
  }

  const ocupado = [ESTADOS.PENSANDO, ESTADOS.HABLANDO, ESTADOS.VOMITANDO, ESTADOS.ENOJADO].includes(estadoActual);
  if (ocupado || Math.random() >= PROBABILIDAD_GESTO) return;

  const gesto = GESTOS[Math.floor(Math.random() * GESTOS.length)];
  avatar.classList.add(gesto);
  setTimeout(() => avatar.classList.remove(gesto), 600);
}, 20000);
