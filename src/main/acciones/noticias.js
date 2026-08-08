// noticias.js: busca noticias en Google Noticias, o abre el sitio si no hay consulta.
module.exports = {
  tipo: 'busqueda',
  urlBase: (consulta) => consulta
    ? `https://news.google.com/search?q=${encodeURIComponent(consulta)}`
    : 'https://news.google.com'
};
