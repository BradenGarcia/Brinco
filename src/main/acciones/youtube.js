// youtube.js: busca en YouTube, o abre el sitio si no hay consulta.
module.exports = {
  tipo: 'busqueda',
  urlBase: (consulta) => consulta
    ? `https://www.youtube.com/results?search_query=${encodeURIComponent(consulta)}`
    : 'https://www.youtube.com'
};
