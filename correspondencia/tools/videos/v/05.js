const { docDerivado } = require('../prep.js'); let d;
module.exports = { id: '05-derivar', titulo: 'Derivar: enviar un documento', subtitulo: 'Oficial, copia y urgente', usuario: 'u401', prep: async b => { d = await docDerivado(b, 'u401', 'Memorándum', 'Beto Flores', 'Convocatoria a reunión de coordinación', { derivar: false }); }, pasos: [
 { di: 'En este video aprenderá a enviar un documento a otra persona. A eso se le llama derivar.', titulo: true },
 { di: 'Primero abrimos Hojas de Ruta. Cada documento tiene su hoja de ruta, y desde ella se deriva.', haz: async v => { await v.clic('nav.main a', 'Hojas de Ruta'); } },
 { di: 'Busque su trámite y pulse el botón Derivar.', haz: async v => { await v.clic('a.btn', 'Derivar'); } },
 { di: 'En Destinatario elija a quién se lo envía.', haz: async v => { await v.elegir('select[name=destino]', 'Beto Flores'); } },
 { di: 'En el proveído escriba, con pocas palabras, qué debe hacer esa persona.', haz: async v => { await v.escribir('[name=proveido]', 'Para su atención y asistencia a la reunión'); } },
 { di: 'Si el trámite es muy importante, marque la casilla Urgente. El destinatario lo verá con una etiqueta roja.', haz: async v => { await v.mover('[name=urgente]'); await v.p.check('[name=urgente]'); await v.mostrar('[name=urgente]'); } },
 { di: 'Pulse Enviar como oficial para la persona que debe atenderlo.', haz: async v => { await v.clic('button[value=oficial]'); } },
 { di: 'También puede enviar copias a quienes solo necesitan enterarse. Elija otra persona, y pulse Enviar como copia.', haz: async v => { await v.elegir('select[name=destino]', 'Elena Vargas'); await v.escribir('[name=proveido]', 'Para su conocimiento'); await v.clic('button[value=copia]'); } },
 { di: 'En la tabla de abajo ve todas las derivaciones hechas: una oficial y una copia.', haz: async v => { await v.mostrar('table.t'); } },
 { di: 'Para revisar lo que envió, entre a Bandeja y pulse Enviados.', haz: async v => { await v.clic('nav.main a', 'Bandeja'); await v.clic('aside a', 'Enviados'); } },
 { di: 'Si se equivocó, y la otra persona todavía no lo recibió, puede pulsar Cancelar derivación. Gracias por acompañarnos.', haz: async v => { await v.mostrar('button', 'Cancelar'); } }] };
