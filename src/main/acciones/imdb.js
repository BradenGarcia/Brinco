// imdb.js: busca una pelicula o serie en IMDb, o abre el sitio si no hay consulta.
module.exports = {
  tipo: 'busqueda',
  urlBase: (consulta) => consulta
    ? `https://www.imdb.com/find/?q=${encodeURIComponent(consulta)}`
    : 'https://www.imdb.com'
};
