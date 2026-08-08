// clima.js: busca el clima de un lugar en Google.
module.exports = {
  tipo: 'busqueda',
  urlBase: (consulta) => `https://www.google.com/search?q=${encodeURIComponent('clima ' + (consulta || ''))}`
};
