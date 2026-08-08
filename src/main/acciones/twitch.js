// twitch.js: busca en Twitch, o abre el sitio si no hay consulta.
module.exports = {
  tipo: 'busqueda',
  urlBase: (consulta) => consulta
    ? `https://www.twitch.tv/search?term=${encodeURIComponent(consulta)}`
    : 'https://www.twitch.tv'
};
