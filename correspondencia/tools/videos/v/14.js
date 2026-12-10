const { registrarExterno } = require('../prep.js');
module.exports = { id: '14-cargo-y-etiquetas', titulo: 'El cargo de recepción y las etiquetas', usuario: 'u435', prep: async b => { await registrarExterno(b, 'María Choque Flores', 'Pedido de certificación de residencia'); }, pasos: [
 { di: 'En este video aprenderá a imprimir el cargo de recepción y las etiquetas del trámite.', titulo: true },
 { di: 'Entre a Ventanilla. Cada registro tiene tres botones a la derecha.', haz: async v => { await v.clic('nav.main a', 'Ventanilla'); await v.mostrar('td.acciones'); } },
 { di: 'Pulse Cargo más etiquetas.', haz: async v => { await v.p.evaluate(() => document.querySelectorAll('a[target=_blank]').forEach(a => a.removeAttribute('target'))); await v.clic('a.btn', 'Cargo'); } },
 { di: 'Esta es una sola página, tamaño carta. Arriba está el cargo de recepción, que se entrega al vecino como comprobante.', haz: async v => { await v.mostrar('.rc-cargo, .rc-hoja, main'); } },
 { di: 'Lleva el escudo de la entidad, el NUR, los datos del remitente, y el código de control, que le servirá para consultar su trámite.', haz: async v => { await v.mostrar('.rc-codigo, .rc-nur'); } },
 { di: 'A la derecha hay un código QR. Si lo escanea con el celular, aparecen los datos de la recepción.', haz: async v => { await v.mostrar('[data-qr]'); } },
 { di: 'Abajo están dos etiquetas con el NUR y un QR. Se pegan en la carta original para identificarla.', haz: async v => { await v.p.evaluate(() => scrollTo(0, document.body.scrollHeight)); await v.mostrar('.rc-etiqueta, .rc-et'); } },
 { di: 'Para imprimir, pulse el botón de arriba, elija tamaño carta, y listo. Si solo necesita más etiquetas, use el botón Etiquetas de la lista. Gracias por acompañarnos.', haz: async v => { await v.p.evaluate(() => scrollTo(0, 0)); await v.mostrar('button[data-print], button.btn.primary'); } }] };
