const { contextBridge, ipcRenderer } = require('electron');

contextBridge.exposeInMainWorld('avatarAPI', {

  abrirApp: (nombreApp) => ipcRenderer.invoke('sistema:abrir-app', nombreApp),

  moverVentana: (x, y) => ipcRenderer.send('ventana:mover', { x, y }),
  redimensionar: (ancho, alto) => ipcRenderer.send('ventana:redimensionar', { ancho, alto }),

  pausarRebote: () => ipcRenderer.send('rebote:pausar'),
  reanudarRebote: () => ipcRenderer.send('rebote:reanudar'),
  impulsar: (vx, vy) => ipcRenderer.send('rebote:impulsar', { vx, vy }),

  permitirClics: () => ipcRenderer.send('ventana:clics-si'),
  ignorarClics: () => ipcRenderer.send('ventana:clics-no'),

  // Envia un mensaje al modelo y espera su respuesta.
  conversar: (datos) => ipcRenderer.invoke('ia:conversar', datos),

  // --- Suscripciones a eventos que llegan DESDE el proceso principal ---
  // Fijate que nunca pasamos el objeto 'evento' al callback: ese objeto
  // trae referencias internas de Electron y filtrarlo romperia el
  // aislamiento. Solo dejamos pasar los datos limpios.
  alRebotar: (callback) =>
    ipcRenderer.on('fisica:rebote', (evento, datos) => callback(datos)),

  alPreparar: (callback) =>
    ipcRenderer.on('fisica:preparando', () => callback()),

  alSaltar: (callback) =>
    ipcRenderer.on('fisica:salto', () => callback()),

  cerrar: () => ipcRenderer.send('app:cerrar')

});