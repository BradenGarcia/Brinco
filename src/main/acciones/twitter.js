// twitter.js: busca en X/Twitter, o abre el sitio si no hay consulta.
module.exports = {
  tipo: 'busqueda',
  urlBase: (consulta) => consulta
    ? `https://twitter.com/search?q=${encodeURIComponent(consulta)}`
    : 'https://twitter.com'
};
