// reddit.js: busca en Reddit, o abre el sitio si no hay consulta.
module.exports = {
  tipo: 'busqueda',
  urlBase: (consulta) => consulta
    ? `https://www.reddit.com/search/?q=${encodeURIComponent(consulta)}`
    : 'https://www.reddit.com'
};
