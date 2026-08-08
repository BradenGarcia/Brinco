// spotify.js: busca en Spotify Web, o lo abre si no hay consulta.
module.exports = {
  tipo: 'busqueda',
  urlBase: (consulta) => consulta
    ? `https://open.spotify.com/search/${encodeURIComponent(consulta)}`
    : 'https://open.spotify.com'
};
