// traductor.js: manda un texto a Google Traductor.
module.exports = {
  tipo: 'busqueda',
  urlBase: (consulta) => consulta
    ? `https://translate.google.com/?text=${encodeURIComponent(consulta)}`
    : 'https://translate.google.com'
};
