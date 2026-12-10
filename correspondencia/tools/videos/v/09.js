const { docDerivado, recepcionarTodo } = require('../prep.js');
module.exports = { id: '09-archivar-y-agrupar', titulo: 'Archivar y agrupar', subtitulo: 'Mantener ordenada su bandeja', usuario: 'u402', prep: async b => { for (const r of ['Informe de ejecución trimestre 4', 'Solicitud de equipos de oficina', 'Solicitud de útiles de escritorio']) await docDerivado(b, 'u401', 'Nota Interna', 'Beto Flores', r); await recepcionarTodo(b, 'u402'); }, pasos: [
 { di: 'En este video aprenderá a agrupar trámites parecidos y a archivar los que ya terminó.', titulo: true },
 { di: 'Vamos a Pendientes.', haz: async v => { await v.clic('nav.main a', 'Bandeja'); await v.clic('aside a', 'Pendientes'); } },
 { di: 'Agrupar sirve cuando dos trámites tratan del mismo tema. Marque las casillas de dos trámites parecidos.', haz: async v => { await v.p.locator('article.item', { hasText: 'equipos' }).locator('input[type=checkbox]').first().check(); await v.p.locator('article.item', { hasText: 'útiles' }).locator('input[type=checkbox]').first().check(); await v.mostrar('article.item', 'equipos'); } },
 { di: 'Y pulse el botón Agrupar.', haz: async v => { await v.clic('button', 'Agrupar'); } },
 { di: 'Elija cuál será la hoja principal. Las demás quedarán unidas a ella.', haz: async v => { await v.mostrar('label.radio'); await v.p.check('label.radio input >> nth=0'); } },
 { di: 'Pulse el botón para confirmar.', haz: async v => { await v.clic('button.btn.primary'); } },
 { di: 'El sistema muestra la carátula de la agrupación. Desde ahí puede imprimirla.', haz: async v => { await v.mostrar('.caratula, main'); } },
 { di: 'Ahora vamos a archivar. Regrese a Pendientes y marque el trámite que ya terminó.', haz: async v => { await v.ir('bandeja/pendientes'); await v.p.locator('article.item', { hasText: 'trimestre 4' }).locator('input[type=checkbox]').first().check(); await v.mostrar('article.item', 'trimestre 4'); } },
 { di: 'Pulse Archivar.', haz: async v => { await v.clic('button', 'Archivar'); } },
 { di: 'Escriba el nombre de una carpeta nueva, por ejemplo, Correspondencia dos mil veintiséis, y una observación.', haz: async v => { await v.escribir('[name=nueva_carpeta]', 'Correspondencia 2026'); await v.escribir('[name=observacion]', 'Atendida y concluida.'); } },
 { di: 'Pulse Guardar. El trámite sale de Pendientes y queda guardado en su carpeta.', haz: async v => { await v.clic('button.btn.primary'); } },
 { di: 'Si se arrepiente, entre a Archivados, abra la carpeta y pulse Desarchivar. Gracias por acompañarnos.', haz: async v => { await v.mostrar('.carpeta'); } }] };
