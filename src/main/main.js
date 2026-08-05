// Carga el .env y mete sus valores en process.env.
// Va PRIMERO de todo: si se cargara despues, las variables
// todavia no existirian cuando otro modulo las necesite.
require('dotenv').config();

const { app, BrowserWindow, ipcMain, screen } = require('electron');
const path = require('path');
const { exec } = require('child_process');

// Nuestro modulo de IA.
const { conversar } = require('./ia');

let ventanaAvatar = null;

const APPS_PERMITIDAS = {
  calculadora: 'start calc',
  notas: 'start notepad',
  navegador: 'start msedge',
  explorador: 'start explorer'
};

// ============================================
// FISICA
// ============================================

const GRAVEDAD = 0.7;
const REBOTE = 0.72;
const FRICCION_AIRE = 0.995;
const FRICCION_PISO = 0.93;
const CUADROS_QUIETO = 70;
const CUADROS_PREPARANDO = 11;

// Techo de velocidad. Sin esto, un lanzamiento muy brusco puede
// mandar la pelota a coordenadas absurdas de las que no vuelve.
const VELOCIDAD_MAX = 60;

let reboteActivo = true;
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

// Number.isFinite descarta NaN, Infinity y -Infinity de una sola vez.
// Es mas seguro que el isFinite() global, que convierte strings.
function numeroValido(n) {
  return typeof n === 'number' && Number.isFinite(n);
}

// Mantiene un valor dentro de un rango. Patron muy comun en fisica.
function limitar(valor, minimo, maximo) {
  return Math.max(minimo, Math.min(maximo, valor));
}

// Rectangulo que abarca todas las pantallas, para poder cruzar de monitor.
// Si por cualquier motivo la lista viene vacia o con datos raros,
// devolvemos null y quien llame decide que hacer. Nunca devolvemos
// Infinity, que era exactamente lo que rompia setPosition.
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

function iniciarRebote() {
  if (intervaloRebote) return;

  intervaloRebote = setInterval(() => {
    if (!ventanaAvatar || ventanaAvatar.isDestroyed() || !reboteActivo) return;

    const limites = limitesGlobales();
    if (!limites) return;  // saltamos este cuadro, no rompemos nada

    const [x, y] = ventanaAvatar.getPosition();
    const [ancho, alto] = ventanaAvatar.getSize();

    if (!numeroValido(x) || !numeroValido(y)) return;

    const { minX, maxX } = limites;
    const { piso, techo } = bordesVerticales(x + ancho / 2, y + alto / 2, alto);

    // Si alguna velocidad se corrompio, la reseteamos en vez de propagar el error.
    if (!numeroValido(velocidadX)) velocidadX = 0;
    if (!numeroValido(velocidadY)) velocidadY = 0;

    const enElPiso = (y >= piso - 1) && Math.abs(velocidadY) < 3;

    if (enElPiso) {
      velocidadY = 0;
      velocidadX *= FRICCION_PISO;

      if (cuadrosPreparando > 0) {
        cuadrosPreparando--;

        if (cuadrosPreparando === 0) {
          const dado = Math.random();

          if (dado < 0.45) {
            velocidadY = -(9 + Math.random() * 4);
            velocidadX = (Math.random() - 0.5) * 7;
          } else if (dado < 0.85) {
            velocidadY = -(16 + Math.random() * 6);
            velocidadX = (Math.random() - 0.5) * 15;
          } else {
            velocidadY = -(25 + Math.random() * 8);
            velocidadX = (Math.random() - 0.5) * 26;
          }

          avisarVentana('fisica:salto');
          cuadrosEnPiso = 0;
        }
      } else {
        cuadrosEnPiso++;
        const espera = CUADROS_QUIETO + Math.random() * 90;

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

    if (nuevoX <= minX) {
      nuevoX = minX;
      velocidadX = -velocidadX * REBOTE;
    }
    if (nuevoX + ancho >= maxX) {
      nuevoX = maxX - ancho;
      velocidadX = -velocidadX * REBOTE;
    }
    if (nuevoY <= techo) {
      nuevoY = techo;
      velocidadY = -velocidadY * REBOTE;
    }
    if (nuevoY >= piso) {
      const impacto = Math.abs(velocidadY);
      nuevoY = piso;
      velocidadY = -velocidadY * REBOTE;
      if (impacto > 5) avisarVentana('fisica:rebote', { impacto });
    }

    // Ultima red de seguridad antes de tocar la ventana.
    if (!numeroValido(nuevoX) || !numeroValido(nuevoY)) {
      velocidadX = 0;
      velocidadY = 0;
      return;
    }

    ventanaAvatar.setPosition(Math.round(nuevoX), Math.round(nuevoY));

  }, 16);
}

// ============================================
// VENTANA
// ============================================

function crearVentana() {
  ventanaAvatar = new BrowserWindow({
    width: 130,
    height: 130,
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
  });

  ventanaAvatar.on('closed', () => {
    ventanaAvatar = null;
  });
}

// ============================================
// IPC
// ============================================

ipcMain.handle('sistema:abrir-app', (evento, nombreApp) => {
  const comando = APPS_PERMITIDAS[nombreApp];

  if (!comando) {
    console.warn('App no permitida:', nombreApp);
    return { ok: false, mensaje: 'Aplicacion no permitida' };
  }

  exec(comando, (error) => {
    if (error) console.error('Error al ejecutar:', error.message);
  });

  return { ok: true, mensaje: 'Abriendo ' + nombreApp };
});

ipcMain.on('ventana:mover', (evento, { x, y }) => {
  if (!ventanaAvatar || !numeroValido(x) || !numeroValido(y)) return;
  ventanaAvatar.setPosition(Math.round(x), Math.round(y));
});

ipcMain.on('ventana:redimensionar', (evento, { ancho, alto }) => {
  if (!ventanaAvatar || !numeroValido(ancho) || !numeroValido(alto)) return;
  const [x, y] = ventanaAvatar.getPosition();
  ventanaAvatar.setBounds({
    x, y,
    width: Math.round(ancho),
    height: Math.round(alto)
  });
});

ipcMain.on('rebote:pausar', () => { reboteActivo = false; });
ipcMain.on('rebote:reanudar', () => { reboteActivo = true; });

ipcMain.on('rebote:impulsar', (evento, { vx, vy }) => {
  velocidadX = numeroValido(vx) ? limitar(vx, -VELOCIDAD_MAX, VELOCIDAD_MAX) : 0;
  velocidadY = numeroValido(vy) ? limitar(vy, -VELOCIDAD_MAX, VELOCIDAD_MAX) : 0;
  cuadrosEnPiso = 0;
  cuadrosPreparando = 0;
});

// Puente entre la ventana y el modelo de IA.
// La clave nunca sale de este proceso: el renderer manda texto
// y recibe texto, sin enterarse jamas de la credencial.
ipcMain.handle('ia:conversar', async (evento, { mensaje, historial, afinidad }) => {

  const resultado = await conversar({ mensaje, historial, afinidad });

  // Si el modelo pidio una accion, la validamos contra la MISMA
  // whitelist de siempre. El modelo puede pedir; solo nosotros ejecutamos.
  if (resultado.accion && resultado.accion !== 'ninguna') {
    const comando = APPS_PERMITIDAS[resultado.accion];

    if (comando) {
      exec(comando, (error) => {
        if (error) console.error('Error al ejecutar:', error.message);
      });
    } else {
      console.warn('El modelo pidio una accion invalida:', resultado.accion);
      resultado.accion = 'ninguna';
    }
  }

  return resultado;
});

ipcMain.on('ventana:clics-si', () => {
  if (ventanaAvatar) ventanaAvatar.setIgnoreMouseEvents(false);
});

ipcMain.on('ventana:clics-no', () => {
  if (ventanaAvatar) ventanaAvatar.setIgnoreMouseEvents(true, { forward: true });
});

ipcMain.on('app:cerrar', () => { app.quit(); });

app.whenReady().then(crearVentana);

app.on('window-all-closed', () => {
  if (process.platform !== 'darwin') app.quit();
});