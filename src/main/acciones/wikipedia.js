// wikipedia.js: busca en Wikipedia en espanol, o abre el sitio si no hay consulta.
module.exports = {
  tipo: 'busqueda',
  urlBase: (consulta) => consulta
    ? `https://es.wikipedia.org/wiki/Special:Search?search=${encodeURIComponent(consulta)}`
    : 'https://es.wikipedia.org'
};
