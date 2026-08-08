// maps.js: busca un lugar en Google Maps, o lo abre si no hay consulta.
module.exports = {
  tipo: 'busqueda',
  urlBase: (consulta) => consulta
    ? `https://www.google.com/maps/search/${encodeURIComponent(consulta)}`
    : 'https://www.google.com/maps'
};
