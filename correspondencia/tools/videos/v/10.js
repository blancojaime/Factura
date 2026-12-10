const d = JSON.parse(require('fs').readFileSync(__dirname + '/../../manuales/datos.json'));
module.exports = { id: '10-hoja-de-ruta', titulo: 'La hoja de ruta', subtitulo: 'QR, código de control, hoja en blanco y anexas', usuario: 'u401', pasos: [
 { di: 'En este video aprenderá a imprimir la hoja de ruta de un trámite.', titulo: true },
 { di: 'Entre al menú Hojas de Ruta.', haz: async v => { await v.clic('nav.main a', 'Hojas de Ruta'); } },
 { di: 'Aquí está la lista de sus hojas de ruta. Abra la que quiere imprimir.', haz: async v => { await v.mostrar('table.t'); } },
 { di: 'Se muestra la hoja de ruta en tamaño carta vertical, lista para imprimir.', haz: async v => { await v.ir('hoja/imprimir&id=' + d.hoja1); } },
 { di: 'Arriba a la izquierda está el escudo de la entidad, y al centro un código QR que contiene los datos del trámite.', haz: async v => { await v.mostrar('.hr-qr, [data-qr]'); } },
 { di: 'A la derecha está el NUR, y justo debajo el código de control. Este código, junto con el NUR, permite al ciudadano consultar su trámite.', haz: async v => { await v.mostrar('.hr-titulo'); } },
 { di: 'Más abajo, cada recuadro es una derivación: a quién se envió, la fecha, la acción marcada y el proveído.', haz: async v => { await v.mostrar('.hr-box, .hr-der, .hoja-carta'); } },
 { di: 'Arriba puede elegir el contenido: con las derivaciones registradas, o en blanco.', haz: async v => { await v.p.evaluate(() => scrollTo(0, 0)); await v.mostrar('select'); } },
 { di: 'Y puede pedir hojas anexas, que llevan el NUR arriba, para seguir anotando derivaciones a mano.', haz: async v => { await v.mostrar('input[type=number]'); } },
 { di: 'Cuando esté lista, pulse Imprimir. Elija tamaño carta, y desactive encabezados y pies de página. Gracias por acompañarnos.', haz: async v => { await v.mostrar('button.btn.primary'); } }] };
