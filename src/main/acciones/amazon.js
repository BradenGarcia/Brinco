// amazon.js: busca un producto en Amazon, o abre el sitio si no hay consulta.
module.exports = {
  tipo: 'busqueda',
  urlBase: (consulta) => consulta
    ? `https://www.amazon.com/s?k=${encodeURIComponent(consulta)}`
    : 'https://www.amazon.com'
};
