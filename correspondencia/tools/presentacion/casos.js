// Ejecuta los dos casos de la presentación contra la demo (nombres reales del Excel) y captura cada pantalla.
// Uso: ../manuales/reset.sh && php seed_laja.php && node pdfs.js && node casos.js
const C = require('../manuales/cap.js'); const { execSync } = require('child_process'); const { ses, go, shot, optLabel, fs, B } = C; const A = __dirname + '/archivos/';
const sql = q => execSync(`mariadb -uroot --default-character-set=utf8mb4 correspondencia -N -e "${q}"`).toString().trim();
const hojaDe = nur => sql(`SELECT id FROM hojas_ruta WHERE nur='${nur}'`);
const sel = async (p, s, t) => p.selectOption(s, { label: await optLabel(p, s, t) });
async function recepcionar(p, nur) { await go(p, 'bandeja/entrada'); await p.locator('article.item', { hasText: nur }).locator('button', { hasText: 'Recepcionar' }).first().click(); await p.waitForLoadState('domcontentloaded'); }
async function derivarA(p, hoja, dest, { tipo = 'oficial', prov, urgente = false, archivo, foto, marks = [], alto = 1000, accion } = {}) {
  await go(p, 'hoja/derivar&id=' + hoja); await sel(p, 'select[name=destino]', dest); if (accion) await p.selectOption('select[name=accion]', { label: accion }); await p.fill('[name=proveido]', prov); if (urgente) await p.check('[name=urgente]'); if (archivo) await p.setInputFiles('input[name="archivos[]"]', A + archivo);
  if (foto) await shot(p, foto, { alto, marks }); await p.click(`button[value=${tipo}]`); await p.waitForLoadState('domcontentloaded'); }
async function responder(p, nur, tipo, dest, ref, texto, foto) {
  await go(p, 'bandeja/pendientes'); await p.locator('article.item', { hasText: nur }).locator('a.btn', { hasText: 'Generar respuesta' }).first().click(); await p.waitForLoadState('domcontentloaded'); await p.click(`a.tipo-card:has-text("${tipo}")`);
  await sel(p, 'select[name=_dest]', dest); await p.fill('[name=referencia]', ref); await p.fill('#contenido', texto);
  if (foto) await shot(p, foto, { alto: 1100, marks: [['.tipo-banner', 1], ['[name=nur]', 2], ['select[name=_dest]', 3], ['[name=referencia]', 4]] });
  await p.click('button.btn.primary'); await p.waitForLoadState('domcontentloaded'); const t = await p.textContent('main > p'); return hojaDe(t.match(/GAME\/\d+-\d+/)[0]); }
(async () => { await C.launch();
  const alc = await ses(B, 'u401'), smaf = await ses(B, 'u402'), plan = await ses(B, 'u411'), jur = await ses(B, 'u408'), obras = await ses(B, 'u404');
  // ================= CASO A =================
  await go(alc, 'dashboard/index'); await shot(alc, 'pa-00-inicio-alcalde', { alto: 700, marks: [['.who', 1]] });
  await go(alc, 'documento/index'); await shot(alc, 'pa-01-tipos', { alto: 880, marks: [['a.tipo-card', 1, 'Instructivo']] });
  await alc.click('a.tipo-card:has-text("Instructivo")'); await sel(alc, 'select[name=_dest]', 'Campero Vino'); await alc.fill('[name=referencia]', 'Sala comunal de Collo Collo: disponibilidad financiera y viabilidad');
  await alc.fill('#contenido', 'Se instruye informar la disponibilidad financiera para construir la sala comunal de Collo Collo (inversión estimada Bs 153.000) y preparar la certificación presupuestaria.');
  await shot(alc, 'pa-02-crear', { alto: 1150, marks: [['.tipo-banner', 1], ['select[name=_dest]', 2], ['[name=referencia]', 3], ['#contenido', 4]] });
  await alc.click('button.btn.primary'); await alc.waitForLoadState('domcontentloaded'); const nurA = (await alc.textContent('main > p')).match(/GAME\/\d+-\d+/)[0]; const hA = hojaDe(nurA); await shot(alc, 'pa-03-creado', { alto: 700, marks: [['main > p', 1], ['main > p a', 2, 'Derivar']] });
  await derivarA(alc, hA, 'Campero Vino', { prov: 'Informe de disponibilidad financiera con urgencia. Adjunto la planilla de costos.', urgente: true, archivo: 'Planilla_Costos_Sala_Comunal.pdf', accion: 'Elaborar informe', foto: 'pa-04-derivar', marks: [['select[name=destino]', 1], ['select[name=accion]', 2], ['input[name="archivos[]"]', 3], ['[name=proveido]', 4], ['[name=urgente]', 5], ['button[value=oficial]', 6]], alto: 1000 });
  await derivarA(alc, hA, 'Apaza Cocarico', { tipo: 'copia', prov: 'Para su conocimiento (obra a su cargo).' }); await shot(alc, 'pa-05-derivado', { alto: 1150, marks: [['.flash.ok', 1], ['table.t', 2]] });
  await go(smaf, 'bandeja/entrada'); await shot(smaf, 'pa-06-entrada-smaf', { alto: 760, marks: [['article.item .tag.urg', 1], ['a.adj', 2], ['article.item button', 3, 'Recepcionar']] });
  await recepcionar(smaf, nurA); await go(smaf, 'bandeja/pendientes');
  await derivarA(smaf, hA, 'Valencia Mamani', { prov: 'Emitir certificación presupuestaria para la sala comunal (Bs 153.000).', accion: 'Elaborar informe', foto: 'pa-07-smaf-deriva', marks: [['select[name=destino]', 1], ['[name=proveido]', 2], ['button[value=oficial]', 3]], alto: 900 });
  await recepcionar(plan, nurA); await go(plan, 'bandeja/pendientes'); await shot(plan, 'pa-08-pendientes-plan', { alto: 640, marks: [['article.item a.btn', 1, 'Generar respuesta'], ['.sem', 2]] });
  await responder(plan, nurA, 'Certificación', 'Campero Vino', 'Certificación presupuestaria N° 0458/2026', 'Se certifica la disponibilidad presupuestaria de Bs 153.000 en la partida 25100 para la sala comunal de Collo Collo.', 'pa-09-certificacion');
  await derivarA(plan, hA, 'Campero Vino', { prov: 'Adjunto la certificación presupuestaria solicitada.', archivo: 'Certificacion_Presupuestaria_0458.pdf', accion: 'Para su conocimiento', foto: 'pa-10-plan-devuelve', marks: [['input[name="archivos[]"]', 1], ['button[value=oficial]', 2]], alto: 900 });
  await recepcionar(smaf, nurA); await responder(smaf, nurA, 'Informe', 'Yujra Coronado', 'Informe de disponibilidad financiera — sala comunal', 'Existe disponibilidad financiera. Se adjunta la certificación presupuestaria 0458/2026. Se recomienda continuar el trámite.', 'pa-11-informe-smaf');
  await derivarA(smaf, hA, 'Yujra Coronado', { prov: 'Informe de disponibilidad financiera concluido, con certificación adjunta.', archivo: 'Certificacion_Presupuestaria_0458.pdf', accion: 'Para su consideración' });
  await go(alc, 'bandeja/entrada'); await shot(alc, 'pa-12-entrada-alcalde', { alto: 760, marks: [['a.adj', 1], ['article.item button', 2, 'Recepcionar']] }); await recepcionar(alc, nurA);
  await derivarA(alc, hA, 'Albarracin Troche', { prov: 'Revisar el borrador de convenio y emitir informe legal.', archivo: 'Borrador_Convenio_Sala_Comunal.pdf', accion: 'Elaborar informe', foto: 'pa-13-alcalde-juridico', marks: [['select[name=destino]', 1], ['input[name="archivos[]"]', 2]], alto: 950 });
  await derivarA(alc, hA, 'Apaza Cocarico', { tipo: 'copia', prov: 'Para su conocimiento: se revisa el convenio.' });
  await recepcionar(jur, nurA); await responder(jur, nurA, 'Informe Legal', 'Yujra Coronado', 'Informe legal — convenio sala comunal Collo Collo', 'Revisado el borrador de convenio, no existe observación legal. Se recomienda suscribirlo.', 'pa-14-informe-legal');
  await derivarA(jur, hA, 'Yujra Coronado', { prov: 'Informe legal favorable.', accion: 'Para su consideración' });
  await recepcionar(alc, nurA); await go(alc, 'bandeja/pendientes'); await alc.locator('article.item', { hasText: nurA }).locator('input[type=checkbox]').first().check(); await alc.click('button:has-text("Archivar")'); await alc.waitForLoadState('domcontentloaded'); await alc.fill('[name=nueva_carpeta]', 'Proyectos 2026'); await alc.fill('[name=observacion]', 'Trámite concluido: financiamiento y revisión legal favorables.');
  await shot(alc, 'pa-15-archivar', { alto: 760, marks: [['[name=nueva_carpeta]', 1], ['[name=observacion]', 2]] }); await alc.click('button.btn.primary'); await alc.waitForLoadState('domcontentloaded');
  await go(alc, 'seguimiento/ver&id=' + hA); await shot(alc, 'pa-16-seguimiento', { alto: 1500, marks: [['.card', 1], ['.paso', 2]] });
  await go(alc, 'hoja/imprimir&id=' + hA); await alc.waitForTimeout(700); await shot(alc, 'pa-17-hoja-ruta', { alto: 1200, marks: [['.hr-titulo em', 1]] });
  fs.writeFileSync(__dirname + '/casoA.json', JSON.stringify({ nurA, hA }));
  // ================= CASO B =================
  const ven = await ses(B, 'u435');
  await go(ven, 'ventanilla/nueva'); await ven.fill('[name=remitente]', 'Marcelo Quispe Choque'); await ven.fill('[name=institucion]', 'Ferretería Altiplano S.R.L.'); await ven.fill('[name=celular]', '71234567'); await ven.fill('[name=documento]', 'Nota CE-0381/2026'); await ven.fill('[name=fojas]', '3'); await ven.fill('[name=anexos]', 'Factura N° 1234'); await ven.fill('[name=referencia]', 'Solicitud de pago de la factura N° 1234 — materiales de construcción (Bs 18.450,00)');
  await sel(ven, 'select[name=destino]', 'Campero Vino'); await ven.fill('[name=proveido]', 'Para trámite de pago a proveedor'); await ven.setInputFiles('input[name="archivos[]"]', [A + 'Nota_Solicitud_de_Pago.pdf', A + 'Factura_1234.pdf']);
  await shot(ven, 'pb-01-ventanilla', { alto: 1500, marks: [['.vent-sec.s1', 1], ['.vent-sec.s2', 2], ['.vent-sec.s3', 3], ['button.btn.primary', 4]] });
  await ven.click('button.btn.primary'); await ven.waitForLoadState('domcontentloaded'); const idB = sql("SELECT id FROM hojas_ruta WHERE ext_remitente='Marcelo Quispe Choque' ORDER BY id DESC LIMIT 1"); const nurB = sql(`SELECT nur FROM hojas_ruta WHERE id=${idB}`), codB = sql(`SELECT codigo_consulta FROM hojas_ruta WHERE id=${idB}`);
  await shot(ven, 'pb-02-registrado', { alto: 620, marks: [['.flash.ok', 1]] });
  await go(ven, 'ventanilla/cargo&id=' + idB); await shot(ven, 'pb-03-cargo', { alto: 1000, marks: [['.rc-codigo', 1], ['[data-qr]', 2], ['a[href*="sello"]', 3]] });
  await go(ven, `ventanilla/sello&id=${idB}&f=1&pos[]=sd&tam=m`); await ven.waitForTimeout(600); await shot(ven, 'pb-04-sello-form', { alto: 900, marks: [['fieldset', 1], ['.sello-hoja', 2]] });
  await C.pdf(ven, '/tmp/sello_b.pdf'); execSync('pdftoppm -r 80 -png -singlefile /tmp/sello_b.pdf /tmp/sello_b');
  fs.writeFileSync('/tmp/nota_b.html', `<meta charset=utf-8><body style="margin:0;background:#dde3ea;display:flex;justify-content:center;padding:16px;font-family:serif"><div style="position:relative;width:460px;height:596px;background:#fff;box-shadow:0 2px 8px #0006;overflow:hidden"><div style="padding:40px 120px 30px 36px;font-size:10px;line-height:1.55;color:#333"><p style="text-align:right">Laja, 10 de diciembre de 2026</p><p><b>Señor Alcalde Municipal<br>Presente.-</b></p><p><b>Ref.: Solicitud de pago de la factura N° 1234</b></p><p>De mi consideración: me dirijo a usted para solicitar el pago de la factura N° 1234 por la provisión de materiales de construcción entregados a las obras municipales, por un monto de Bs 18.450,00.</p><p>Adjunto la factura original y la nota de entrega.</p><p style="margin-top:60px;text-align:center">Marcelo Quispe Choque<br>Ferretería Altiplano S.R.L.</p></div><img src="file:///tmp/sello_b.png" style="position:absolute;inset:0;width:100%;height:100%;mix-blend-mode:multiply"></div></body>`);
  const m = await ses(B); await m.setViewportSize({ width: 560, height: 640 }); await m.goto('file:///tmp/nota_b.html'); await m.screenshot({ path: C.IMG + 'pb-05-sello-sobre-copia.jpg', type: 'jpeg', quality: 88 });
  await recepcionar(smaf, nurB); await go(smaf, 'bandeja/pendientes');
  const pub = await ses(B); const consulta = async nombre => { await pub.goto(B + '/index.php?r=consulta/index', { waitUntil: 'domcontentloaded' }); await pub.fill('[name=nur]', nurB); await pub.fill('[name=codigo]', codB); await pub.click('button.btn.primary'); await pub.waitForLoadState('domcontentloaded'); await shot(pub, nombre, { alto: 1180, marks: [['.cs-estado', 1], ['.cs-actual', 2], ['.cs-linea', 3]] }); };
  await derivarA(smaf, idB, 'Pinto Narvaez', { prov: 'Verificar el ingreso de los materiales a almacén y emitir conformidad.', accion: 'Elaborar informe', foto: 'pb-06-smaf-deriva', marks: [['select[name=destino]', 1], ['[name=proveido]', 2], ['button[value=oficial]', 3]], alto: 900 });
  await consulta('pb-07-consulta-en-almacen');
  const alm = await ses(B, 'u428'); await recepcionar(alm, nurB); await responder(alm, nurB, 'Certificación', 'Campero Vino', 'Conformidad de almacén — factura N° 1234', 'Se verificó el ingreso de los materiales de la factura N° 1234 en cantidad y calidad conformes.', 'pb-08-conformidad');
  await derivarA(alm, idB, 'Campero Vino', { prov: 'Conformidad de almacén emitida. Se adjunta el acta.', archivo: 'Conformidad_Almacen.pdf', accion: 'Para su consideración' });
  await recepcionar(smaf, nurB); await derivarA(smaf, idB, 'Chuca Ordo', { prov: 'Con conformidad de almacén y disponibilidad: tramitar el pago al proveedor.', accion: 'Para su consideración', archivo: 'Conformidad_Almacen.pdf' }).catch(async e => { console.log('  ⚠', e.message.split('\n')[0]); });
  const dir = await ses(B, 'u406'); await recepcionar(dir, nurB); await go(dir, 'bandeja/pendientes'); await dir.locator('article.item', { hasText: nurB }).locator('input[type=checkbox]').first().check(); await dir.click('button:has-text("Archivar")'); await dir.waitForLoadState('domcontentloaded'); await dir.fill('[name=nueva_carpeta]', 'Pagos a proveedores 2026'); await dir.fill('[name=observacion]', 'Pago autorizado y tramitado.'); await dir.click('button.btn.primary'); await dir.waitForLoadState('domcontentloaded');
  await consulta('pb-09-consulta-concluido');
  await go(ven, 'seguimiento/ver&id=' + idB); await shot(ven, 'pb-10-seguimiento', { alto: 1500, marks: [['.card', 1], ['.paso', 2]] });
  fs.writeFileSync(__dirname + '/casoB.json', JSON.stringify({ nurB, codB, idB }));
  for (const f of fs.readdirSync(C.IMG).filter(f => /^p[ab]-/.test(f))) fs.renameSync(C.IMG + f, __dirname + '/img/' + f);
  await C.close(); console.log('FIN casos'); })().catch(e => { console.error(e); process.exit(1); });
