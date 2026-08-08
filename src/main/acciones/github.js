// github.js: busca en GitHub, o abre el sitio si no hay consulta.
module.exports = {
  tipo: 'busqueda',
  urlBase: (consulta) => consulta
    ? `https://github.com/search?q=${encodeURIComponent(consulta)}`
    : 'https://github.com'
};
