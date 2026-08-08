// memoria.js: lee y escribe el estado persistente de Verity en disco.
const fs = require('fs');
const path = require('path');
const crypto = require('crypto');
const { app } = require('electron');
const { resumir } = require('./ia');

function rutaArchivo() {
  return path.join(app.getPath('userData'), 'memoria.json');
}

function normalizar(datos) {
  const crudo = datos && typeof datos === 'object' ? datos : {};

  return {
    resumen: typeof crudo.resumen === 'string' ? crudo.resumen : '',
    afinidad:
      typeof crudo.afinidad === 'number' && Number.isFinite(crudo.afinidad)
        ? crudo.afinidad
        : 50,
    hechos: Array.isArray(crudo.hechos) ? crudo.hechos.filter((h) => typeof h === 'string') : [],
    recordatorios: Array.isArray(crudo.recordatorios)
      ? crudo.recordatorios.filter(
          (r) =>
            r &&
            typeof r.id === 'string' &&
            typeof r.texto === 'string' &&
            typeof r.dispararEnMs === 'number'
        )
      : []
  };
}

function cargar() {
  try {
    const contenido = fs.readFileSync(rutaArchivo(), 'utf-8');
    return normalizar(JSON.parse(contenido));
  } catch (error) {
    return normalizar(null);
  }
}

function guardar(datos) {
  try {
    fs.writeFileSync(rutaArchivo(), JSON.stringify(normalizar(datos), null, 2), 'utf-8');
  } catch (error) {
    console.error('No se pudo guardar la memoria:', error.message);
  }
}

function agregarRecordatorio(datos, texto, minutos) {
  datos.recordatorios.push({
    id: crypto.randomUUID(),
    texto,
    dispararEnMs: Date.now() + minutos * 60000,
    creadoEnMs: Date.now()
  });

  return datos;
}

function quitarRecordatorio(datos, id) {
  datos.recordatorios = datos.recordatorios.filter((recordatorio) => recordatorio.id !== id);
  return datos;
}

function recordatoriosVencidos(datos, ahoraMs = Date.now()) {
  return datos.recordatorios.filter((recordatorio) => recordatorio.dispararEnMs <= ahoraMs);
}

async function actualizarResumen(datos, intercambiosRecientes) {
  const resultado = await resumir({
    resumenAnterior: datos.resumen,
    hechosActuales: datos.hechos,
    intercambios: intercambiosRecientes
  });

  if (resultado.ok) {
    datos.resumen = resultado.resumen;
    datos.hechos = resultado.hechos;
  }

  return datos;
}

module.exports = {
  cargar,
  guardar,
  agregarRecordatorio,
  quitarRecordatorio,
  recordatoriosVencidos,
  actualizarResumen
};
