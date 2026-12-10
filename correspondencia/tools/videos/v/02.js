const fs = require('fs'); const tmp = fs.readFileSync('/tmp/claves.csv', 'utf8').split('\n').find(l => l.includes(';u443;')).split(';')[3].replace(/"/g, '').trim();
module.exports = { id: '02-ingreso-y-clave', titulo: 'Ingresar al sistema y cambiar mi clave', subtitulo: 'Su primer ingreso', usuario: null, pasos: [
 { di: 'En este video aprenderá a ingresar al sistema por primera vez y a elegir su propia contraseña.', titulo: true },
 { di: 'Abra el navegador y escriba la dirección del sistema. Verá esta pantalla de ingreso.', haz: async v => { await v.ir('auth/login'); } },
 { di: 'Escriba su usuario. El administrador le entregó uno en un sobre cerrado.', haz: async v => { await v.escribir('[name=login]', 'u443'); } },
 { di: 'Luego escriba la contraseña temporal que viene en el mismo sobre.', haz: async v => { await v.escribir('[name=password]', tmp); } },
 { di: 'Y pulse el botón azul Ingresar.', haz: async v => { await v.clic('button.btn.primary'); } },
 { di: 'Por seguridad, el sistema le pide cambiar la clave temporal por una suya. Nadie más debe conocerla.', haz: async v => { await v.mostrar('.flash.warn'); } },
 { di: 'Primero escriba la clave actual, es decir, la temporal.', haz: async v => { await v.escribir('[name=actual]', tmp); } },
 { di: 'Después escriba su clave nueva. Debe tener al menos ocho caracteres, con letras y números.', haz: async v => { await v.escribir('[name=nueva]', 'MiClave2026seg'); } },
 { di: 'Y repítala para estar seguros de que no hubo error.', haz: async v => { await v.escribir('[name=repite]', 'MiClave2026seg'); } },
 { di: 'Pulse el botón para guardar.', haz: async v => { await v.clic('button.btn.primary'); } },
 { di: 'Ya está dentro. Mire arriba a la derecha: allí aparece su nombre y su cargo. Siempre revíselo para saber con qué persona está trabajando.', haz: async v => { await v.mostrar('.who .quien'); } },
 { di: 'Para salir del sistema, pulse Salir. Hágalo siempre que deje la computadora. Gracias por acompañarnos.', haz: async v => { await v.mostrar('.who form, .who a[href*="logout"], .who button'); } }] };
