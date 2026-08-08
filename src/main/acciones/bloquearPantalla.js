// bloquearPantalla.js: bloquea la sesion de Windows (reversible con la clave del usuario).
module.exports = { tipo: 'programa', ejecutable: 'rundll32.exe', args: ['user32.dll,LockWorkStation'] };
