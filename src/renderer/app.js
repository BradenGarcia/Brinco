const avatar = document.getElementById('avatar');
const panel = document.getElementById('panel');
const galeria = document.getElementById('galeria');
const mensaje = document.getElementById('mensaje');
const entrada = document.getElementById('entrada');
const botonCerrar = document.getElementById('btn-cerrar');
const botonGaleria = document.getElementById('btn-galeria');
const botonVolver = document.getElementById('btn-volver');

const TAM = {
  cerrado: { ancho: 130, alto: 130 },
  panel:   { ancho: 300, alto: 400 },
  galeria: { ancho: 320, alto: 400 },
  mensaje: { ancho: 300, alto: 230 }
};

function redimensionar(tam) {
  window.avatarAPI.redimensionar(tam.ancho, tam.alto);
}

// ============================================
// ESTADOS
// ============================================

const ESTADOS = Object.freeze({
  FELIZ: 'feliz',
  EUFORICO: 'euforico',
  TRISTE: 'triste',
  OBSESIVO: 'obsesivo',
  ENOJADO: 'enojado',
  MALIGNO: 'maligno',
  PENSANDO: 'pensando',
  HABLANDO: 'hablando'
});

let estadoActual = ESTADOS.FELIZ;
let temporizadorReposo = null;

// Cuando el visor esta abierto, congelamos los cambios automaticos
// para que puedas mirar tranquilo la emocion que elegiste.
let modoVisor = false;

function cambiarEstado(nuevoEstado) {
  if (estadoActual === nuevoEstado) return;

  if (temporizadorReposo) {
    clearTimeout(temporizadorReposo);
    temporizadorReposo = null;
  }

  // Quitamos solo la clase del estado anterior, no todas.
  // Si usaramos className directo borrariamos tambien las clases
  // de animacion (rebotando, saltando) y se cortaria el squash.
  avatar.classList.remove('estado-' + estadoActual);
  avatar.classList.add('estado-' + nuevoEstado);
  estadoActual = nuevoEstado;
}

function estadoTemporal(nuevoEstado, duracionMs) {
  if (modoVisor) return;
  cambiarEstado(nuevoEstado);
  temporizadorReposo = setTimeout(() => {
    cambiarEstado(estadoSegunHumor());
  }, duracionMs);
}

// ============================================
// MODELO DE HUMOR
// ============================================

// El humor es un NUMERO, no un estado visual. El estado se DERIVA
// de ese numero. Separar el dato de su representacion es la misma
// idea detras de Vue o React: cambias el dato, la vista se acomoda.

let afinidad = 65;
let ultimaInteraccion = Date.now();

const UMBRALES = Object.freeze({
  EUFORICO: 85,
  FELIZ: 40,
  TRISTE: 18
});

function estadoSegunHumor() {
  if (afinidad >= UMBRALES.EUFORICO) return ESTADOS.EUFORICO;
  if (afinidad >= UMBRALES.FELIZ)    return ESTADOS.FELIZ;
  if (afinidad >= UMBRALES.TRISTE)   return ESTADOS.TRISTE;
  return ESTADOS.OBSESIVO;
}

function ajustarAfinidad(delta) {
  afinidad = Math.max(0, Math.min(100, afinidad + delta));
}

function registrarInteraccion(delta) {
  ultimaInteraccion = Date.now();
  ajustarAfinidad(delta);
}

setInterval(() => {
  if (modoVisor) return;

  const segundosInactivo = (Date.now() - ultimaInteraccion) / 1000;
  if (segundosInactivo > 25) ajustarAfinidad(-1.6);

  const ocupado = [ESTADOS.PENSANDO, ESTADOS.HABLANDO, ESTADOS.MALIGNO]
    .includes(estadoActual);

  if (!ocupado && !temporizadorReposo) {
    cambiarEstado(estadoSegunHumor());
  }
}, 5000);

// ============================================
// MENSAJES
// ============================================

let temporizadorMensaje = null;

function mostrarMensaje(texto, siniestro = false) {
  if (modoVisor) return;

  mensaje.textContent = texto;
  mensaje.classList.toggle('siniestro', siniestro);
  mensaje.classList.remove('oculto');

  if (!panelAbierto) redimensionar(TAM.mensaje);

  cambiarEstado(siniestro ? ESTADOS.MALIGNO : ESTADOS.HABLANDO);

  if (temporizadorMensaje) clearTimeout(temporizadorMensaje);

  temporizadorMensaje = setTimeout(() => {
    mensaje.classList.add('oculto');
    if (!panelAbierto) redimensionar(TAM.cerrado);
    cambiarEstado(estadoSegunHumor());
  }, 4200);
}

// ============================================
// INTERPRETACION DE TEXTO
// ============================================

// Por ahora el "cerebro" son listas de palabras clave.
// En el paso B reemplazamos SOLO esta funcion por una llamada
// a un modelo de IA. El resto del programa no se entera, porque
// depende de lo que la funcion DEVUELVE, no de como lo calcula.


setInterval(() => {
  if (modoVisor || panelAbierto) return;

  const ocupado = [ESTADOS.PENSANDO, ESTADOS.HABLANDO].includes(estadoActual);
  if (ocupado) return;

  // Mas probable cuanto peor este el humor. El azar evita que
  // se vuelva predecible, que es lo que da la sensacion inquietante.
  const probabilidad = afinidad < UMBRALES.TRISTE ? 0.35 : 0.12;
  if (Math.random() < probabilidad) {
    mostrarMensaje(elegir(MENSAJES_SINIESTROS), true);
  }
}, 40000);

// ============================================
// CLICS ATRAVESABLES
// ============================================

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

// ============================================
// PANEL Y VISOR
// ============================================

let panelAbierto = false;

function abrirPanel() {
  panelAbierto = true;
  panel.classList.remove('oculto');
  galeria.classList.add('oculto');
  redimensionar(TAM.panel);
  window.avatarAPI.pausarRebote();
  registrarInteraccion(4);
  entrada.focus();
}

function cerrarPanel() {
  panelAbierto = false;
  modoVisor = false;
  panel.classList.add('oculto');
  galeria.classList.add('oculto');
  mensaje.classList.add('oculto');
  redimensionar(TAM.cerrado);
  window.avatarAPI.reanudarRebote();
  cambiarEstado(estadoSegunHumor());
}

function alternarPanel() {
  if (panelAbierto) cerrarPanel();
  else abrirPanel();
}

botonGaleria.addEventListener('click', () => {
  modoVisor = true;
  panel.classList.add('oculto');
  galeria.classList.remove('oculto');
  redimensionar(TAM.galeria);
});

botonVolver.addEventListener('click', () => {
  modoVisor = false;
  galeria.classList.add('oculto');
  panel.classList.remove('oculto');
  redimensionar(TAM.panel);
  cambiarEstado(estadoSegunHumor());
});

// Cada boton del visor fuerza una emocion.
// Reutilizamos cambiarEstado, la misma funcion que usa el resto
// del programa: el visor no es un camino paralelo, es el mismo
// sistema disparado a mano.
document.querySelectorAll('button[data-emocion]').forEach((boton) => {
  boton.addEventListener('click', () => {
    document.querySelectorAll('button[data-emocion]')
      .forEach((b) => b.classList.remove('activo'));

    boton.classList.add('activo');
    cambiarEstado(boton.dataset.emocion);
  });
});
// ============================================
// CONVERSACION CON IA
// ============================================

// Los modelos no tienen memoria entre llamadas: hay que reenviarles
// el historial cada vez. Guardamos solo los ultimos intercambios
// porque cada mensaje cuesta tokens y hay un limite por peticion.
let historial = [];
const MAX_HISTORIAL = 8;  // 4 turnos de ida y vuelta

let esperandoRespuesta = false;

function recordar(rol, contenido) {
  historial.push({ role: rol, content: contenido });

  // slice con indice negativo devuelve los ultimos N elementos.
  if (historial.length > MAX_HISTORIAL) {
    historial = historial.slice(-MAX_HISTORIAL);
  }
}

// El modelo decide COMO se siente; nosotros decidimos cuanto pesa
// eso en la relacion. Esa separacion nos deja controlar el ritmo
// del humor sin depender del criterio del modelo.
const PESO_EMOCION = {
  euforico: 14,
  feliz: 7,
  triste: -6,
  obsesivo: -3,
  enojado: -12,
  maligno: -4
};

entrada.addEventListener('keydown', async (evento) => {
  if (evento.key !== 'Enter') return;

  // Evitamos enviar otro mensaje mientras el anterior sigue en curso.
  // Sin esta bandera, dos respuestas podrian pisarse entre si.
  if (esperandoRespuesta) return;

  const texto = entrada.value.trim();
  if (!texto) return;

  entrada.value = '';
  esperandoRespuesta = true;

  registrarInteraccion(3);
  cambiarEstado(ESTADOS.PENSANDO);

  // 'await' pausa aca hasta que llegue la respuesta, sin congelar
  // la interfaz: el rebote y las animaciones siguen corriendo.
  const resultado = await window.avatarAPI.conversar({
    mensaje: texto,
    historial: historial,
    afinidad: Math.round(afinidad)
  });

  esperandoRespuesta = false;

  if (resultado.ok) {
    recordar('user', texto);
    recordar('assistant', resultado.respuesta);
    ajustarAfinidad(PESO_EMOCION[resultado.emocion] || 0);
  }

  mostrarMensaje(resultado.respuesta, resultado.emocion === 'maligno');

  // Despues de hablar, adopta la emocion que eligio el modelo.
  setTimeout(() => {
    if (!modoVisor) estadoTemporal(resultado.emocion, 2800);
  }, 4200);
});

// ============================================
// ACCIONES
// ============================================

document.querySelectorAll('button[data-app]').forEach((boton) => {
  boton.addEventListener('click', async () => {
    const nombreApp = boton.dataset.app;

    cerrarPanel();
    registrarInteraccion(9);
    cambiarEstado(ESTADOS.PENSANDO);

    const respuesta = await window.avatarAPI.abrirApp(nombreApp);

    if (respuesta.ok) estadoTemporal(ESTADOS.EUFORICO, 1600);
    else estadoTemporal(ESTADOS.ENOJADO, 1600);
  });
});

botonCerrar.addEventListener('click', () => {
  window.avatarAPI.cerrar();
});

// ============================================
// REACCION A LA FISICA
// ============================================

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

// ============================================
// ARRASTRE
// ============================================

let arrastrando = false;
let desfaseX = 0, desfaseY = 0;
let inicioX = 0, inicioY = 0;
let ultimoX = 0, ultimoY = 0;
let lanzX = 0, lanzY = 0;

avatar.addEventListener('mousedown', (evento) => {
  arrastrando = true;
  desfaseX = evento.clientX;
  desfaseY = evento.clientY;
  inicioX = ultimoX = evento.screenX;
  inicioY = ultimoY = evento.screenY;
  window.avatarAPI.pausarRebote();
});

window.addEventListener('mousemove', (evento) => {
  const elemento = document.elementFromPoint(evento.clientX, evento.clientY);
  const zonaUtil = elemento && elemento.closest('#avatar, #panel, #galeria, #mensaje');

  if (zonaUtil || arrastrando || panelAbierto) activarClics();
  else desactivarClics();

  if (!arrastrando) return;

  // La diferencia entre cuadros ES la velocidad del mouse.
  lanzX = evento.screenX - ultimoX;
  lanzY = evento.screenY - ultimoY;
  ultimoX = evento.screenX;
  ultimoY = evento.screenY;

  window.avatarAPI.moverVentana(
    evento.screenX - desfaseX,
    evento.screenY - desfaseY
  );
});

window.addEventListener('mouseup', (evento) => {
  if (!arrastrando) return;
  arrastrando = false;

  const movimiento =
    Math.abs(evento.screenX - inicioX) + Math.abs(evento.screenY - inicioY);

  if (movimiento < 5) {
    alternarPanel();
    return;
  }

  if (!panelAbierto) {
    registrarInteraccion(3);
    window.avatarAPI.impulsar(lanzX, lanzY);
    window.avatarAPI.reanudarRebote();
  }
});