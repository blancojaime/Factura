const { docDerivado } = require('../prep.js');
module.exports = { id: '06-entrada-y-recepcion', titulo: 'Entrada: recibir la correspondencia', usuario: 'u402', prep: async b => { await docDerivado(b, 'u401', 'Informe', 'Beto Flores', 'Informe de avance de obras', { urgente: true, prov: 'Urgente, para hoy' }); await docDerivado(b, 'u401', 'Carta', 'Beto Flores', 'Respuesta a la comunidad Tacopaya'); }, pasos: [
 { di: 'En este video aprenderá a recibir la correspondencia que le envían. Ahora trabajamos como Beto Flores, secretario administrativo financiero.', titulo: true },
 { di: 'Entre al menú Bandeja. La primera opción es Entrada.', haz: async v => { await v.clic('nav.main a', 'Bandeja'); await v.clic('aside a', 'Entrada'); } },
 { di: 'Aquí llega todo lo que le envían. Cada tarjeta muestra quién lo envió, el asunto y el proveído.', haz: async v => { await v.mostrar('article.item'); } },
 { di: 'Fíjese en la etiqueta roja Urgente: indica que ese trámite debe atenderse primero.', haz: async v => { await v.mostrar('.tag.urg'); } },
 { di: 'Un trámite en la Entrada todavía no es suyo. Para aceptarlo, pulse Recepcionar.', haz: async v => { await v.clic('article.item button', 'Recepcionar'); } },
 { di: 'El sistema anota la fecha y la hora de recepción, y el trámite pasa a su bandeja de Pendientes.', haz: async v => { await v.mostrar('.flash.ok'); } },
 { di: 'Si le llegaron muchos, no necesita recibirlos uno por uno: marque la casilla Seleccionar todo.', haz: async v => { await v.ir('bandeja/entrada'); await v.mover('input[data-todos]'); await v.p.check('input[data-todos]'); await v.mostrar('input[data-todos]'); } },
 { di: 'Y pulse Recepcionar seleccionadas.', haz: async v => { await v.clic('button', 'Recepcionar seleccionadas'); } },
 { di: 'Listo. En el siguiente video veremos cómo atender lo que está pendiente. Gracias por acompañarnos.', titulo: true }] };
