const { docDerivado } = require('../prep.js');
module.exports = { id: '04-adjuntar-y-editar', titulo: 'Adjuntar archivos y editar un documento', usuario: 'u401', prep: async b => { await docDerivado(b, 'u401', 'Carta', 'Elena Vargas', 'Invitación al desfile de aniversario', { derivar: false }); }, pasos: [
 { di: 'En este video aprenderá a buscar los documentos que usted creó, a adjuntarles archivos y a corregirlos antes de enviarlos.', titulo: true },
 { di: 'Entre al menú Documentos y pulse Documentos creados.', haz: async v => { await v.clic('nav.main a', 'Documentos'); await v.clic('aside a', 'Documentos creados'); } },
 { di: 'Aquí están todos sus documentos. Cada uno lleva la etiqueta de su tipo, con el color que ya conocemos.', haz: async v => { await v.mostrar('table.t, .lista, main'); } },
 { di: 'Para abrir uno, pulse sobre su número oficial.', haz: async v => { await v.clic('main table a, main a[href*="documento"]'); } },
 { di: 'Mientras el documento no se haya enviado, puede corregir cualquier dato y pulsar Guardar.', haz: async v => { await v.mostrar('button.btn.primary'); } },
 { di: 'Si necesita adjuntar un archivo, como un PDF, una foto o un documento de Word, pulse la pestaña Adjuntos.', haz: async v => { await v.clic('.tabs a', 'Adjuntos'); } },
 { di: 'Pulse el botón para elegir el archivo en su computadora.', haz: async v => { await v.mover('input[type=file]'); await v.mostrar('input[type=file]'); await v.p.setInputFiles('input[type=file]', __dirname + '/../../manuales/Presupuesto_2027.pdf'); } },
 { di: 'Y pulse Subir.', haz: async v => { await v.clic('button', 'Subir'); } },
 { di: 'El archivo quedó guardado junto al documento. Puede descargarlo cuando quiera. Gracias por acompañarnos.', haz: async v => { await v.mostrar('table.t'); } }] };
