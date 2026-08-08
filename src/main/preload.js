// preload.js: unico puente entre el renderer y el proceso principal.
const { contextBridge, ipcRenderer } = require('electron');

contextBridge.exposeInMainWorld('avatarAPI', {
  moverVentana: (x, y) => ipcRenderer.send('ventana:mover', { x, y }),
  redimensionar: (ancho, alto) => ipcRenderer.send('ventana:redimensionar', { ancho, alto }),

  pausarRebote: () => ipcRenderer.send('rebote:pausar'),
  reanudarRebote: () => ipcRenderer.send('rebote:reanudar'),
  impulsar: (vx, vy) => ipcRenderer.send('rebote:impulsar', { vx, vy }),
  llamar: () => ipcRenderer.send('avatar:llamar'),

  permitirClics: () => ipcRenderer.send('ventana:clics-si'),
  ignorarClics: () => ipcRenderer.send('ventana:clics-no'),

  conversar: (datos) => ipcRenderer.invoke('ia:conversar', datos),
  registrarInteraccion: (delta) => ipcRenderer.send('interaccion:registrar', { delta }),
  notificarPanelAbierto: () => ipcRenderer.send('panel:abierto'),
  notificarPanelCerrado: () => ipcRenderer.send('panel:cerrado'),
  mostrarMenu: () => ipcRenderer.send('menu:mostrar'),
  cerrarApp: () => ipcRenderer.send('app:cerrar'),

  alRebotar: (callback) =>
    ipcRenderer.on('fisica:rebote', (evento, datos) => callback(datos)),

  alPreparar: (callback) =>
    ipcRenderer.on('fisica:preparando', () => callback()),

  alSaltar: (callback) =>
    ipcRenderer.on('fisica:salto', () => callback()),

  alCambiarAfinidad: (callback) =>
    ipcRenderer.on('estado:afinidad', (evento, afinidad) => callback(afinidad)),

  alCambiarCasita: (callback) =>
    ipcRenderer.on('estado:casita', (evento, enCasita) => callback(enCasita)),

  alCambiarDesesperado: (callback) =>
    ipcRenderer.on('estado:desesperado', (evento, desesperado) => callback(desesperado)),

  alMensajeProactivo: (callback) =>
    ipcRenderer.on('ia:mensaje-proactivo', (evento, resultado) => callback(resultado))
});
