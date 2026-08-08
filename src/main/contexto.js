// contexto.js: averigua que aplicacion tiene el usuario en primer plano.
const activeWin = require('active-win');

async function obtenerVentanaActiva() {
  try {
    const ventana = await activeWin();
    if (!ventana || !ventana.owner || !ventana.owner.name) return null;
    return { app: ventana.owner.name, titulo: ventana.title || '' };
  } catch (error) {
    console.error('No se pudo leer la ventana activa:', error.message);
    return null;
  }
}

module.exports = { obtenerVentanaActiva };
