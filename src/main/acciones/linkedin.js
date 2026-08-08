// linkedin.js: busca en LinkedIn, o abre el sitio si no hay consulta.
module.exports = {
  tipo: 'busqueda',
  urlBase: (consulta) => consulta
    ? `https://www.linkedin.com/search/results/all/?keywords=${encodeURIComponent(consulta)}`
    : 'https://www.linkedin.com'
};
