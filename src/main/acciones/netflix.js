// netflix.js: busca en Netflix, o abre el sitio si no hay consulta.
module.exports = {
  tipo: 'busqueda',
  urlBase: (consulta) => consulta
    ? `https://www.netflix.com/search?q=${encodeURIComponent(consulta)}`
    : 'https://www.netflix.com'
};
