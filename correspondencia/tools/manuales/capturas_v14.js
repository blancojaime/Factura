// Capturas de las novedades v1.4 (instancia demo con nombres reales; ver tools/presentacion/seed_laja.php)
const C = require('./cap.js'); const { execSync } = require('child_process'); const { ses, go, shot, optLabel, B, fs } = C;
const sql = q => execSync(`mariadb -uroot --default-character-set=utf8mb4 correspondencia -N -e "${q}"`).toString().trim();
(async () => { await C.launch();
  const ven = await ses(B, 'u435'); await go(ven, 'ventanilla/nueva');
  await ven.fill('[name=remitente]', 'Marcelo Quispe Choque'); await ven.fill('[name=institucion]', 'Ferretería Altiplano S.R.L.'); await ven.fill('[name=celular]', '71234567'); await ven.fill('[name=documento]', 'Nota CE-0381/2026'); await ven.fill('[name=fojas]', '3'); await ven.fill('[name=anexos]', 'Factura N° 1234'); await ven.fill('[name=referencia]', 'Solicitud de pago de la factura N° 1234');
  await ven.selectOption('select[name=destino]', { label: await optLabel(ven, 'select[name=destino]', 'Yujra') }); await ven.fill('[name=proveido]', 'Para trámite de pago a proveedor'); await ven.click('button.btn.primary'); await ven.waitForLoadState('domcontentloaded');
  const id = sql("SELECT id FROM hojas_ruta WHERE ext_remitente='Marcelo Quispe Choque' ORDER BY id DESC LIMIT 1"), nur = sql(`SELECT nur FROM hojas_ruta WHERE id=${id}`), cod = sql(`SELECT codigo_consulta FROM hojas_ruta WHERE id=${id}`);
  const alc = await ses(B, 'u401'); await go(alc, 'bandeja/entrada'); await alc.locator('article.item', { hasText: nur }).locator('button', { hasText: 'Recepcionar' }).first().click(); await alc.waitForLoadState('domcontentloaded');
  await go(alc, 'hoja/derivar&id=' + id); await alc.selectOption('select[name=destino]', { label: await optLabel(alc, 'select[name=destino]', 'Campero Vino') }); await alc.fill('[name=proveido]', 'Verificar disponibilidad y tramitar el pago a la brevedad.'); await alc.check('[name=urgente]'); await alc.click('button[value=oficial]'); await alc.waitForLoadState('domcontentloaded');
  sql(`UPDATE derivaciones SET fecha_envio=NOW()-INTERVAL 3 DAY, fecha_recepcion=NOW()-INTERVAL 3 DAY WHERE hoja_id=${id} ORDER BY id LIMIT 1`); sql(`UPDATE derivaciones SET fecha_envio=NOW()-INTERVAL 2 DAY WHERE hoja_id=${id} AND estado='no_recibido'`);
  const smaf = await ses(B, 'u402'); await go(smaf, 'bandeja/entrada'); await smaf.locator('article.item', { hasText: nur }).locator('button', { hasText: 'Recepcionar' }).first().click(); await smaf.waitForLoadState('domcontentloaded'); sql(`UPDATE derivaciones SET fecha_recepcion=NOW()-INTERVAL 1 DAY WHERE hoja_id=${id} AND estado='pendiente'`);
  // 1) Cargo con enlace al reverso
  await go(ven, 'ventanilla/cargo&id=' + id); await shot(ven, '100-cargo-reverso', { alto: 700, marks: [['a.btn', 1, 'Reverso con QR'], ['.papel-sel select', 2]] });
  // 2) Pantalla del reverso
  await go(ven, 'hoja/reverso&id=' + id); await ven.waitForTimeout(600); await shot(ven, '101-reverso-pantalla', { alto: 1000, marks: [['select[name=pos]', 1], ['select[name=tam]', 2], ['.papel-sel select', 3], ['button[data-print]', 4], ['.rv-q', 5]] });
  // 3) Reverso impreso en PDF → imagen
  await ven.goto(`${B}/index.php?r=hoja/reverso&id=${id}`); await ven.waitForTimeout(600); await C.pdf(ven, '/tmp/reverso.pdf'); execSync('pdftoppm -r 70 -png -singlefile /tmp/reverso.pdf /tmp/reverso'); fs.copyFileSync('/tmp/reverso.png', C.IMG + '102-reverso-impreso.png');
  const qrUrl = execSync('zbarimg -q --raw /tmp/reverso.png 2>/dev/null || true').toString().trim();
  execSync('pdftoppm -r 200 -png -singlefile /tmp/reverso.pdf /tmp/reverso200'); fs.writeFileSync(C.dir + '/qr_reverso.txt', execSync('zbarimg -q --raw /tmp/reverso200.png 2>/dev/null || true').toString());
  // 4) Hoja de ruta con selector de papel y reverso
  await go(alc, 'hoja/imprimir&id=' + id); await alc.waitForTimeout(600); await shot(alc, '103-hoja-papel-reverso', { alto: 760, marks: [['.papel-sel select', 1], ['input[name=reverso]', 2], ['a.btn', 3, 'solo el reverso']] });
  // 5) Consulta pública abierta con el QR (sin sesión)
  const pub = await ses(B); await pub.goto(`${B}/index.php?r=consulta/index&nur=${encodeURIComponent(nur)}&codigo=${cod}`, { waitUntil: 'domcontentloaded' }); await shot(pub, '104-consulta-qr', { alto: 1400, marks: [['.cs-actual', 1], ['.cs-linea', 2], ['.cs-concl', 3]] });
  // 6) Seguimiento interno
  await go(alc, 'seguimiento/ver&id=' + id); await shot(alc, '105-seguimiento-interno', { alto: 1250, marks: [['.prov', 1], ['.cs-concl', 2]] });
  // 7) Entidad (papel y dirección pública)
  const adm = await ses(B, 'admin', 'Admin12345'); await go(adm, 'admin/entidad'); await adm.fill('[name=url_publica]', 'https://gamlaja.com'); await shot(adm, '106-entidad-papel', { alto: 900, marks: [['[name=url_publica]', 1], ['[name=papel]', 2]] });
  // 8) Importación: historial
  await go(adm, 'admin/importar'); await shot(adm, '107-importar-historial', { alto: 800, marks: [['table.t', 1], ['button', 2, 'Eliminar registros']] });
  // 9) Diagnóstico
  await go(adm, 'admin/diagnostico'); await shot(adm, '108-diagnostico', { alto: 1100, marks: [['table.t', 1]] });
  fs.writeFileSync(C.dir + '/datos14.json', JSON.stringify({ id, nur, cod, qrUrl }));
  await C.close(); console.log('FIN v14', nur, cod); })().catch(e => { console.error(e); process.exit(1); });
