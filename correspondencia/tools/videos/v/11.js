module.exports = { id: '11-buscar-y-seguimiento', titulo: 'Buscar y seguir un trámite', usuario: 'u401', pasos: [
 { di: 'En este video aprenderá a encontrar un trámite y a saber dónde está en este momento.', titulo: true },
 { di: 'Para buscar, use el cuadro de arriba. Puede escribir el NUR, el CITE o una palabra de la referencia.', haz: async v => { await v.ir('dashboard/index'); await v.mostrar('.search'); } },
 { di: 'Escribamos la palabra presupuesto, y pulsemos Buscar.', haz: async v => { await v.escribir('.search input[name=q]', 'presupuesto'); await v.clic('.search button'); } },
 { di: 'Aparecen todos los documentos y trámites que coinciden. Los filtros de arriba ayudan a precisar la búsqueda.', haz: async v => { await v.mostrar('table.t'); } },
 { di: 'Ahora, para saber dónde está un trámite, entre al menú Seguimiento.', haz: async v => { await v.clic('nav.main a', 'Seguimiento'); } },
 { di: 'Abra el trámite que le interesa.', haz: async v => { await v.clic('main table a'); } },
 { di: 'Arriba están los datos del trámite, incluido el código de control.', haz: async v => { await v.mostrar('.card'); } },
 { di: 'El paso resaltado es donde se encuentra ahora el trámite, y en qué persona está.', haz: async v => { await v.mostrar('.paso.actual'); } },
 { di: 'Y más abajo ve todo el historial: quién lo envió, quién lo recibió y cuántos días estuvo en cada lugar. Gracias por acompañarnos.', haz: async v => { await v.mostrar('.paso'); } }] };
