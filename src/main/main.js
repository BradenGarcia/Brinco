// main.js: proceso principal de Electron; dueño del estado, la fisica y la ventana.
require('dotenv').config();

const { app, BrowserWindow, ipcMain, screen, Menu, globalShortcut } = require('electron');
const path = require('path');
const { conversar } = require('./ia');
const memoriaModulo = require('./memoria');
const contextoModulo = require('./contexto');
const autonomiaModulo = require('./autonomia');
const acciones = require('./acciones');

process.on('uncaughtException', (error) => {
  console.error('Excepcion no capturada:', error.message);
});

if (!app.requestSingleInstanceLock()) {
  app.quit();
  return;
}

app.on('second-instance', () => {
  if (ventanaAvatar && !ventanaAvatar.isDestroyed()) {
    ventanaAvatar.focus();
  }
});

let ventanaAvatar = null;
let estadoMemoria = null;
let procesandoConversacion = false;
let ultimaInteraccionMs = Date.now();
let contadorParaResumen = 0;
const INTERCAMBIOS_PARA_RESUMEN = 6;

const PESO_EMOCION = {
  euforico: 14,
  feliz: 7,
  triste: -6,
  obsesivo: -3,
  enojado: -12,
  maligno: -4
};

const GRAVEDAD = 0.7;
const REBOTE = 0.72;
const FRICCION_AIRE = 0.995;
const FRICCION_PISO = 0.93;
const CUADROS_QUIETO = 70;
const CUADROS_PREPARANDO = 11;
const VELOCIDAD_MAX = 60;
const UMBRAL_TRISTE_MS = 10 * 60 * 1000;
const UMBRAL_DESESPERADO_MS = 22 * 60 * 1000;

let probabilidadSeguimiento = 0.7;

setInterval(() => {
  probabilidadSeguimiento = limitar(probabilidadSeguimiento + (Math.random() - 0.5) * 0.3, 0.4, 0.9);
}, 20000);
const CASITA_INSET = 90;
const UMBRAL_CASITA_MS = 3 * 60 * 1000;

let enCasita = false;
let desesperado = false;

const FRASES_SORPRESA = [
  '¡Bu! ¿Te asuste?',
  'Te estaba mirando.',
  'No te vayas.',
  '¿Te olvidaste de mi?',
  'Sigo aca.'
];

const DATOS_CURIOSOS = [
  'Te traje algo: los pulpos tienen tres corazones.',
  'Te traje algo: la miel nunca se echa a perder.',
  'Te traje algo: un dia en Venus dura mas que un año en Venus.',
  'Te traje algo: los flamencos nacen grises, no rosas.',
  'Te traje algo: las nutrias duermen tomadas de la mano.',
  'Te traje algo: hay mas arboles en la Tierra que estrellas en la Via Lactea.',
  'Te traje algo: los caracoles pueden dormir hasta tres años.',
  'Te traje algo: el sonido no viaja en el espacio.',
  'Te traje algo: las jirafas duermen menos de dos horas por dia.',
  'Te traje algo: un grupo de flamencos se llama "flamboyance".'
];

let reboteActivo = true;
let panelAbiertoRemoto = false;
let intervaloRebote = null;
let velocidadX = 3;
let velocidadY = 0;
let cuadrosEnPiso = 0;
let cuadrosPreparando = 0;

function avisarVentana(canal, datos) {
  if (ventanaAvatar && !ventanaAvatar.isDestroyed()) {
    ventanaAvatar.webContents.send(canal, datos);
  }
}

function numeroValido(n) {
  return typeof n === 'number' && Number.isFinite(n);
}

const COORDENADA_MAXIMA = 100000;

function coordenadaSegura(n) {
  return numeroValido(n) && Math.abs(n) <= COORDENADA_MAXIMA;
}

function moverVentanaSeguro(x, y) {
  if (!ventanaAvatar || ventanaAvatar.isDestroyed()) return;
  if (!coordenadaSegura(x) || !coordenadaSegura(y)) return;

  try {
    ventanaAvatar.setPosition(Math.round(x), Math.round(y));
  } catch (error) {
    console.error('No se pudo mover la ventana:', error.message);
  }
}

function limitar(valor, minimo, maximo) {
  return Math.max(minimo, Math.min(maximo, valor));
}

function limitesGlobales() {
  const pantallas = screen.getAllDisplays();
  if (!pantallas || pantallas.length === 0) return null;

  let minX = Infinity;
  let maxX = -Infinity;

  for (const pantalla of pantallas) {
    const area = pantalla.workArea;
    if (!area || !numeroValido(area.x) || !numeroValido(area.width)) continue;
    minX = Math.min(minX, area.x);
    maxX = Math.max(maxX, area.x + area.width);
  }

  if (!numeroValido(minX) || !numeroValido(maxX)) return null;
  return { minX, maxX };
}

function bordesVerticales(centroX, centroY, altoVentana) {
  const punto = {
    x: numeroValido(centroX) ? Math.round(centroX) : 0,
    y: numeroValido(centroY) ? Math.round(centroY) : 0
  };

  const pantalla = screen.getDisplayNearestPoint(punto);
  const area = pantalla.workArea;

  return {
    techo: area.y,
    piso: area.y + area.height - altoVentana
  };
}

function direccionHaciaCursor(x, ancho) {
  const cursor = screen.getCursorScreenPoint();
  const signo = Math.sign(cursor.x - (x + ancho / 2));
  return signo === 0 ? 1 : signo;
}

function posicionCasita() {
  const area = screen.getPrimaryDisplay().workArea;
  return { x: area.x + area.width - CASITA_INSET, y: area.y + area.height - CASITA_INSET };
}

function direccionHaciaCasita(x, ancho) {
  const casita = posicionCasita();
  const signo = Math.sign(casita.x - (x + ancho / 2));
  return signo === 0 ? 1 : signo;
}

function energiaSegunAfinidad() {
  if (!estadoMemoria) return 1;
  const a = estadoMemoria.afinidad;
  if (a >= 85) return 1.5;
  if (a >= 40) return 1;
  if (a >= 18) return 0.8;
  if (a >= 8) return 0.65;
  return 0.5;
}

function iniciarRebote() {
  if (intervaloRebote) return;

  intervaloRebote = setInterval(() => {
    if (!ventanaAvatar || ventanaAvatar.isDestroyed() || !reboteActivo || panelAbiertoRemoto) return;

    const limites = limitesGlobales();
    if (!limites) return;

    const [x, y] = ventanaAvatar.getPosition();
    const [ancho, alto] = ventanaAvatar.getSize();

    if (!numeroValido(x) || !numeroValido(y)) return;

    const { minX, maxX } = limites;
    const { piso, techo } = bordesVerticales(x + ancho / 2, y + alto / 2, alto);

    if (!numeroValido(velocidadX)) velocidadX = 0;
    if (!numeroValido(velocidadY)) velocidadY = 0;

    const enElPiso = (y >= piso - 1) && Math.abs(velocidadY) < 3;

    if (enElPiso) {
      velocidadY = 0;
      velocidadX *= FRICCION_PISO;

      if (cuadrosPreparando > 0) {
        cuadrosPreparando--;

        if (cuadrosPreparando === 0) {
          const energia = energiaSegunAfinidad();
          const dado = enCasita ? 0 : Math.random();
          const direccion = enCasita
            ? direccionHaciaCasita(x, ancho)
            : enModoMaligno || Math.random() < probabilidadSeguimiento
              ? direccionHaciaCursor(x, ancho)
              : (Math.random() < 0.5 ? -1 : 1);

          if (dado < 0.45) {
            velocidadY = -(9 + Math.random() * 4) * energia;
            velocidadX = direccion * Math.random() * 3.5 * energia;
          } else if (dado < 0.85) {
            velocidadY = -(16 + Math.random() * 6) * energia;
            velocidadX = direccion * Math.random() * 7.5 * energia;
          } else {
            velocidadY = -(25 + Math.random() * 8) * energia;
            velocidadX = direccion * Math.random() * 13 * energia;
          }

          avisarVentana('fisica:salto');
          cuadrosEnPiso = 0;
        }
      } else {
        cuadrosEnPiso++;
        const espera = enCasita ? 6 : (CUADROS_QUIETO + Math.random() * 90) / energiaSegunAfinidad();

        if (cuadrosEnPiso > espera) {
          cuadrosPreparando = CUADROS_PREPARANDO;
          avisarVentana('fisica:preparando');
        }
      }

    } else {
      cuadrosEnPiso = 0;
      velocidadY += GRAVEDAD;
      velocidadX *= FRICCION_AIRE;
    }

    velocidadX = limitar(velocidadX, -VELOCIDAD_MAX, VELOCIDAD_MAX);
    velocidadY = limitar(velocidadY, -VELOCIDAD_MAX, VELOCIDAD_MAX);

    let nuevoX = x + velocidadX;
    let nuevoY = y + velocidadY;

    const { piso: pisoFinal, techo: techoFinal } = bordesVerticales(nuevoX + ancho / 2, nuevoY + alto / 2, alto);

    if (nuevoX <= minX) {
      nuevoX = minX;
      velocidadX = -velocidadX * REBOTE;
    }
    if (nuevoX + ancho >= maxX) {
      nuevoX = maxX - ancho;
      velocidadX = -velocidadX * REBOTE;
    }
    if (nuevoY <= techoFinal) {
      nuevoY = techoFinal;
      velocidadY = -velocidadY * REBOTE;
    }
    if (nuevoY >= pisoFinal) {
      const impacto = Math.abs(velocidadY);
      nuevoY = pisoFinal;
      velocidadY = -velocidadY * REBOTE;
      if (impacto > 5) avisarVentana('fisica:rebote', { impacto });
    }

    if (!coordenadaSegura(nuevoX) || !coordenadaSegura(nuevoY)) {
      velocidadX = 0;
      velocidadY = 0;
      return;
    }

    moverVentanaSeguro(nuevoX, nuevoY);

  }, 16);
}

function mostrarMenuContextual() {
  const menu = Menu.buildFromTemplate([
    { label: 'Salir de Verity', click: () => app.quit() }
  ]);
  menu.popup({ window: ventanaAvatar });
}

function crearVentana() {
  ventanaAvatar = new BrowserWindow({
    width: 95,
    height: 95,
    transparent: true,
    frame: false,
    alwaysOnTop: true,
    skipTaskbar: true,
    resizable: false,
    hasShadow: false,

    webPreferences: {
      preload: path.join(__dirname, 'preload.js'),
      contextIsolation: true,
      nodeIntegration: false
    }
  });

  ventanaAvatar.loadFile(path.join(__dirname, '../renderer/index.html'));

  ventanaAvatar.webContents.on('did-finish-load', () => {
    ventanaAvatar.setIgnoreMouseEvents(true, { forward: true });
    iniciarRebote();
    iniciarAutonomia();
    avisarVentana('estado:afinidad', Math.round(estadoMemoria.afinidad));
  });

  ventanaAvatar.on('closed', () => {
    ventanaAvatar = null;
  });
}

ipcMain.on('ventana:mover', (evento, { x, y }) => {
  moverVentanaSeguro(x, y);
});

const TAMANO_MAXIMO = 5000;

function tamanoSeguro(n) {
  return numeroValido(n) && n > 0 && n <= TAMANO_MAXIMO;
}

ipcMain.on('ventana:redimensionar', (evento, { ancho, alto }) => {
  if (!ventanaAvatar || ventanaAvatar.isDestroyed()) return;
  if (!tamanoSeguro(ancho) || !tamanoSeguro(alto)) return;

  const [x, y] = ventanaAvatar.getPosition();
  if (!coordenadaSegura(x) || !coordenadaSegura(y)) return;

  const area = screen.getDisplayNearestPoint({ x, y }).workArea;
  const anchoNuevo = Math.round(ancho);
  const altoNuevo = Math.round(alto);

  const xNuevo = limitar(x, area.x, Math.max(area.x, area.x + area.width - anchoNuevo));
  const yNuevo = limitar(y, area.y, Math.max(area.y, area.y + area.height - altoNuevo));

  try {
    ventanaAvatar.setBounds({
      x: xNuevo,
      y: yNuevo,
      width: anchoNuevo,
      height: altoNuevo
    });
  } catch (error) {
    console.error('No se pudo redimensionar la ventana:', error.message);
  }
});

ipcMain.on('rebote:pausar', () => { reboteActivo = false; });
ipcMain.on('rebote:reanudar', () => { reboteActivo = true; });

ipcMain.on('panel:abierto', () => { panelAbiertoRemoto = true; });
ipcMain.on('panel:cerrado', () => { panelAbiertoRemoto = false; });

ipcMain.on('rebote:impulsar', (evento, { vx, vy }) => {
  velocidadX = numeroValido(vx) ? limitar(vx, -VELOCIDAD_MAX, VELOCIDAD_MAX) : 0;
  velocidadY = numeroValido(vy) ? limitar(vy, -VELOCIDAD_MAX, VELOCIDAD_MAX) : 0;
  cuadrosEnPiso = 0;
  cuadrosPreparando = 0;
});

ipcMain.on('avatar:llamar', () => {
  if (!ventanaAvatar || ventanaAvatar.isDestroyed()) return;

  const [x] = ventanaAvatar.getPosition();
  const [ancho] = ventanaAvatar.getSize();
  const direccion = direccionHaciaCursor(x, ancho);
  const energia = energiaSegunAfinidad();

  velocidadY = -(20 + Math.random() * 6) * energia;
  velocidadX = direccion * (8 + Math.random() * 6) * energia;
  cuadrosEnPiso = 0;
  cuadrosPreparando = 0;
  avisarVentana('fisica:salto');
  marcarInteraccion();
});

function ejecutarAcciones(lista) {
  if (!Array.isArray(lista)) return;
  for (const nombre of lista) acciones.ejecutar(nombre);
}

function ejecutarBusqueda(busqueda) {
  if (!busqueda) return;
  acciones.ejecutar(busqueda.sitio, busqueda.consulta);
}

function ejecutarCierres(lista) {
  if (!Array.isArray(lista)) return;
  for (const nombre of lista) acciones.cerrar(nombre);
}

function mostrarVentanaEmergente(texto) {
  if (!ventanaAvatar || ventanaAvatar.isDestroyed()) return;

  const [xAvatar, yAvatar] = ventanaAvatar.getPosition();
  const [anchoAvatar] = ventanaAvatar.getSize();
  const area = screen.getDisplayNearestPoint({ x: xAvatar, y: yAvatar }).workArea;

  const offsetX = (Math.random() - 0.5) * 80;
  const x = limitar(xAvatar + anchoAvatar / 2 - 130 + offsetX, area.x, area.x + area.width - 260);
  const y = limitar(yAvatar - 120, area.y, area.y + area.height - 110);

  const emergente = new BrowserWindow({
    width: 260,
    height: 110,
    x: Math.round(x),
    y: Math.round(y),
    frame: false,
    transparent: true,
    alwaysOnTop: true,
    skipTaskbar: true,
    resizable: false,
    hasShadow: false,
    focusable: false,
    webPreferences: { contextIsolation: true, nodeIntegration: false }
  });

  const html = `<!doctype html><html><body style="margin:0;font-family:'Courier New',monospace;background:rgba(16,15,8,0.95);color:#f5c400;border:1px solid rgba(245,196,0,0.55);border-radius:6px;display:flex;align-items:center;justify-content:center;height:100vh;text-align:center;font-size:12px;line-height:1.4;padding:0 12px;box-sizing:border-box;">${texto}</body></html>`;
  emergente.loadURL('data:text/html,' + encodeURIComponent(html));

  setTimeout(() => {
    if (!emergente.isDestroyed()) emergente.close();
  }, 5000);
}

function crearHijito() {
  if (!ventanaAvatar || ventanaAvatar.isDestroyed()) return;

  const [xPadre, yPadre] = ventanaAvatar.getPosition();
  const offset = (Math.random() - 0.5) * 160;

  const hijito = new BrowserWindow({
    width: 50,
    height: 50,
    x: Math.round(xPadre + offset),
    y: Math.round(yPadre + 20),
    transparent: true,
    frame: false,
    alwaysOnTop: true,
    skipTaskbar: true,
    resizable: false,
    hasShadow: false,
    focusable: false,
    webPreferences: { contextIsolation: true, nodeIntegration: false }
  });

  const html = '<!doctype html><html><body style="margin:0;overflow:hidden;background:transparent;">' +
    '<div style="width:50px;height:50px;border-radius:50%;background:radial-gradient(circle at 33% 28%,#ffe95c 0%,#f5c400 55%,#b98d00 100%);animation:hijitoSalta 0.6s ease-in-out infinite alternate;"></div>' +
    '<style>@keyframes hijitoSalta{from{transform:translateY(0)}to{transform:translateY(-14px)}}</style></body></html>';
  hijito.loadURL('data:text/html,' + encodeURIComponent(html));

  setTimeout(() => {
    if (!hijito.isDestroyed()) hijito.close();
  }, 25000);
}

function intentarSorpresa() {
  const multiplicador = enModoMaligno ? 2.5 : 1;
  const dado = Math.random();

  if (dado < 0.06 * multiplicador) {
    mostrarVentanaEmergente(FRASES_SORPRESA[Math.floor(Math.random() * FRASES_SORPRESA.length)]);
  } else if (dado < 0.1 * multiplicador) {
    crearHijito();
  } else if (dado < 0.16 * multiplicador) {
    mostrarVentanaEmergente(DATOS_CURIOSOS[Math.floor(Math.random() * DATOS_CURIOSOS.length)]);
  }
}

let avisoTristeEnviado = false;
let avisoDesesperadoEnviado = false;

function setCasita(valor) {
  if (enCasita === valor) return;
  enCasita = valor;
  avisarVentana('estado:casita', valor);
}

function setDesesperado(valor) {
  if (desesperado === valor) return;
  desesperado = valor;
  avisarVentana('estado:desesperado', valor);
}

let enModoMaligno = false;
let temporizadorMaligno = null;

function activarMalignoTemporal() {
  setCasita(false);
  enModoMaligno = true;
  if (temporizadorMaligno) clearTimeout(temporizadorMaligno);
  temporizadorMaligno = setTimeout(() => { enModoMaligno = false; }, 7000);
}

function marcarInteraccion() {
  ultimaInteraccionMs = Date.now();
  avisoTristeEnviado = false;
  avisoDesesperadoEnviado = false;
  setCasita(false);
  setDesesperado(false);
}

function ajustarAfinidad(delta) {
  if (!estadoMemoria) return;
  estadoMemoria.afinidad = limitar(estadoMemoria.afinidad + delta, 0, 100);
  memoriaModulo.guardar(estadoMemoria);
  avisarVentana('estado:afinidad', Math.round(estadoMemoria.afinidad));
}

ipcMain.handle('ia:conversar', async (evento, { mensaje, historial, quiereExtenderPermiso }) => {
  procesandoConversacion = true;
  marcarInteraccion();

  try {
    const contexto = await contextoModulo.obtenerVentanaActiva();

    const resultado = await conversar({
      mensaje,
      historial,
      afinidad: Math.round(estadoMemoria.afinidad),
      memoria: { resumen: estadoMemoria.resumen, hechos: estadoMemoria.hechos },
      contexto,
      permitirExtenderse: !!quiereExtenderPermiso
    });

    ejecutarAcciones(resultado.acciones);
    ejecutarBusqueda(resultado.busqueda);
    ejecutarCierres(resultado.cerrar);

    if (resultado.recordatorio) {
      memoriaModulo.agregarRecordatorio(
        estadoMemoria,
        resultado.recordatorio.texto,
        resultado.recordatorio.minutos
      );
    }

    if (resultado.ok) {
      if (resultado.emocion === 'maligno') activarMalignoTemporal();
      ajustarAfinidad(3 + (PESO_EMOCION[resultado.emocion] || 0));

      contadorParaResumen++;
      if (contadorParaResumen >= INTERCAMBIOS_PARA_RESUMEN) {
        contadorParaResumen = 0;

        const intercambios = [
          ...(historial || []),
          { role: 'user', content: mensaje },
          { role: 'assistant', content: resultado.respuesta }
        ];

        await memoriaModulo.actualizarResumen(estadoMemoria, intercambios);
      }
    }

    memoriaModulo.guardar(estadoMemoria);
    return resultado;

  } finally {
    procesandoConversacion = false;
  }
});

function iniciarAutonomia() {
  autonomiaModulo.iniciar({
    revisarRecordatorios: () => {
      const vencidos = memoriaModulo.recordatoriosVencidos(estadoMemoria);

      for (const recordatorio of vencidos) {
        memoriaModulo.quitarRecordatorio(estadoMemoria, recordatorio.id);
      }

      if (vencidos.length > 0) memoriaModulo.guardar(estadoMemoria);
      return vencidos;
    },

    obtenerAfinidad: () => estadoMemoria.afinidad,
    estaDesesperado: () => desesperado,

    hablarPorIniciativa: async () => {
      procesandoConversacion = true;

      try {
        const contexto = await contextoModulo.obtenerVentanaActiva();

        const resultado = await conversar({
          mensaje: '',
          historial: [],
          afinidad: Math.round(estadoMemoria.afinidad),
          memoria: { resumen: estadoMemoria.resumen, hechos: estadoMemoria.hechos },
          contexto,
          autonomo: true
        });

        if (resultado.ok) {
          if (resultado.emocion === 'maligno') activarMalignoTemporal();
          ejecutarAcciones(resultado.acciones);
          ejecutarBusqueda(resultado.busqueda);
          ejecutarCierres(resultado.cerrar);
          ajustarAfinidad(PESO_EMOCION[resultado.emocion] || 0);
        }

        return resultado;

      } finally {
        procesandoConversacion = false;
      }
    },

    intentarSorpresa,
    emitirMensaje: (resultado) => avisarVentana('ia:mensaje-proactivo', resultado),
    puedeHablar: () => !procesandoConversacion
  });
}

setInterval(() => {
  const inactivoMs = Date.now() - ultimaInteraccionMs;
  const segundosInactivo = inactivoMs / 1000;

  if (segundosInactivo > 25) ajustarAfinidad(-1.6);

  if (inactivoMs > UMBRAL_DESESPERADO_MS) {
    setCasita(false);
    setDesesperado(true);
  } else if (inactivoMs > UMBRAL_CASITA_MS) {
    setCasita(true);
  }

  if (inactivoMs > UMBRAL_TRISTE_MS && !avisoTristeEnviado && !procesandoConversacion) {
    avisoTristeEnviado = true;
    avisarVentana('ia:mensaje-proactivo', {
      ok: true,
      respuesta: 'Hace rato que no me hablas. Te extraño.',
      emocion: 'triste',
      acciones: [],
      recordatorio: null,
      busqueda: null,
      quiereExtenderse: false
    });
  }

  if (inactivoMs > UMBRAL_DESESPERADO_MS && !avisoDesesperadoEnviado && !procesandoConversacion) {
    avisoDesesperadoEnviado = true;
    avisarVentana('ia:mensaje-proactivo', {
      ok: true,
      respuesta: '¡¿Dónde estás?! Hace mucho que no me hablas.',
      emocion: 'triste',
      acciones: [],
      recordatorio: null,
      busqueda: null,
      quiereExtenderse: false
    });
  }
}, 5000);

ipcMain.on('interaccion:registrar', (evento, { delta }) => {
  if (!numeroValido(delta)) return;
  marcarInteraccion();
  ajustarAfinidad(delta);
});

ipcMain.on('ventana:clics-si', () => {
  if (ventanaAvatar) ventanaAvatar.setIgnoreMouseEvents(false);
});

ipcMain.on('ventana:clics-no', () => {
  if (ventanaAvatar) ventanaAvatar.setIgnoreMouseEvents(true, { forward: true });
});

ipcMain.on('menu:mostrar', () => {
  mostrarMenuContextual();
});

ipcMain.on('app:cerrar', () => { app.quit(); });

app.whenReady().then(() => {
  estadoMemoria = memoriaModulo.cargar();
  crearVentana();
  globalShortcut.register('Control+Alt+Q', () => app.quit());
});

app.on('will-quit', () => {
  globalShortcut.unregisterAll();
});

app.on('window-all-closed', () => {
  if (process.platform !== 'darwin') app.quit();
});
