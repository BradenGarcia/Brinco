// index.js: registro central de acciones; agrupa programas, enlaces y busquedas.
const { exec } = require('child_process');
const { shell } = require('electron');

const registro = {
  calculadora: require('./calculadora'),
  notas: require('./notas'),
  explorador: require('./explorador'),
  navegador: require('./navegador'),
  paint: require('./paint'),
  wordpad: require('./wordpad'),
  panelControl: require('./panelControl'),
  administradorTareas: require('./administradorTareas'),
  papelera: require('./papelera'),
  bloquearPantalla: require('./bloquearPantalla'),
  reproductorMultimedia: require('./reproductorMultimedia'),
  configuracion: require('./configuracion'),
  capturadora: require('./capturadora'),
  camara: require('./camara'),
  correo: require('./correo'),
  calendario: require('./calendario'),
  youtube: require('./youtube'),
  google: require('./google'),
  wikipedia: require('./wikipedia'),
  maps: require('./maps'),
  github: require('./github'),
  traductor: require('./traductor'),
  clima: require('./clima'),
  noticias: require('./noticias'),
  spotify: require('./spotify'),
  whatsapp: require('./whatsapp'),
  terminal: require('./terminal'),
  reloj: require('./reloj'),
  fotos: require('./fotos'),
  correoOutlook: require('./correoOutlook'),
  drive: require('./drive'),
  documentos: require('./documentos'),
  hojaCalculo: require('./hojaCalculo'),
  presentacion: require('./presentacion'),
  oneDrive: require('./oneDrive'),
  instagram: require('./instagram'),
  facebook: require('./facebook'),
  discord: require('./discord'),
  amazon: require('./amazon'),
  netflix: require('./netflix'),
  twitch: require('./twitch'),
  twitter: require('./twitter'),
  reddit: require('./reddit'),
  linkedin: require('./linkedin'),
  imdb: require('./imdb')
};

// Ejecutables cuyo proceso es compartido con el sistema o con otras apps: nunca son
// cerrables via taskkill porque matarlos se lleva por delante mucho mas que "la app".
const EJECUTABLES_NO_CERRABLES = ['explorer.exe', 'rundll32.exe'];

const nombres = Object.keys(registro).filter((nombre) => registro[nombre].tipo !== 'busqueda');
const sitiosBusqueda = Object.keys(registro).filter((nombre) => registro[nombre].tipo === 'busqueda');
const nombresCerrables = Object.keys(registro).filter(
  (nombre) => registro[nombre].tipo === 'programa' && !EJECUTABLES_NO_CERRABLES.includes(registro[nombre].ejecutable)
);

function ejecutar(nombre, consulta) {
  const accion = registro[nombre];
  if (!accion) return false;

  if (accion.tipo === 'programa') {
    const comando = ['start', accion.ejecutable, ...(accion.args || [])].join(' ');
    exec(comando, (error) => {
      if (error) console.error(error.message);
    });
  } else if (accion.tipo === 'enlace') {
    shell.openExternal(accion.url);
  } else if (accion.tipo === 'busqueda') {
    shell.openExternal(accion.urlBase(consulta || ''));
  } else {
    return false;
  }

  return true;
}

function cerrar(nombre) {
  const accion = registro[nombre];
  if (!accion || accion.tipo !== 'programa') return false;
  if (EJECUTABLES_NO_CERRABLES.includes(accion.ejecutable)) return false;

  exec(`taskkill /IM ${accion.ejecutable} /F`, (error) => {
    if (error) console.error(error.message);
  });

  return true;
}

module.exports = { nombres, sitiosBusqueda, nombresCerrables, ejecutar, cerrar };
