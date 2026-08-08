// google.js: busca en Google, o abre el sitio si no hay consulta.
module.exports = {
  tipo: 'busqueda',
  urlBase: (consulta) => consulta
    ? `https://www.google.com/search?q=${encodeURIComponent(consulta)}`
    : 'https://www.google.com'
};
