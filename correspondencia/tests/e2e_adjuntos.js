// Prueba E2E v1.3: adjuntar archivos digitales al derivar. Uso: BASE=http://127.0.0.1:8080 node tests/e2e_adjuntos.js (instancia demo con usuarios u401/u402/u404, clave Demo12345)
const { chromium } = require(process.env.PW || '/opt/node-tools/node_modules/playwright'); const fs = require('fs'), path = require('path');
const B = process.env.BASE || 'http://127.0.0.1:8080'; let fallos = 0; const ok = (c, m) => { console.log((c ? '  OK   ' : '  FALLA') + ' ' + m); if (!c) fallos++; };
const PDF = path.join(__dirname, '../tools/manuales/Presupuesto_2027.pdf');
async function sesion(b, u) { const c = await b.newContext({ viewport: { width: 1280, height: 900 } }); await c.route(/cdnjs/, r => r.abort()); const p = await c.newPage(); p.setDefaultTimeout(15000); p.on('dialog', d => d.accept()); await p.goto(B + '/index.php?r=auth/login'); await p.fill('[name=login]', u); await p.fill('[name=password]', 'Demo12345'); await p.click('button.btn.primary'); await p.waitForLoadState('domcontentloaded'); return p; }
(async () => { const b = await chromium.launch(); const ana = await sesion(b, 'u401');
  await ana.goto(B + '/index.php?r=documento/index'); await ana.click('a.tipo-card:has-text("Informe")');
  await ana.selectOption('select[name=_dest]', await ana.locator('select[name=_dest] option', { hasText: 'SECRETARIO MUNICIPAL ADMINISTRATIVO FINANCIERO' }).first().getAttribute('value')); await ana.fill('[name=referencia]', 'Prueba adjuntos al derivar'); await ana.fill('#contenido', 'Texto de prueba.'); await ana.click('button.btn.primary'); await ana.waitForLoadState('domcontentloaded');
  const nur = (await ana.textContent('main > p')).match(/GAME\/\d+-\d+/)[0];
  const href = await ana.getAttribute('main > p a[href*="hoja%2Fderivar"]', 'href'); const derUrl = new URL(href, B + '/').toString();
  const dest = async p => p.selectOption('select[name=destino]', await p.locator('select[name=destino] option', { hasText: 'SECRETARIO MUNICIPAL ADMINISTRATIVO FINANCIERO' }).first().getAttribute('value'));
  // 1) tipo no permitido: no debe derivar
  await ana.goto(derUrl); await dest(ana); await ana.fill('[name=proveido]', 'Con archivo malo'); const mal = '/tmp/virus.exe'; fs.writeFileSync(mal, 'MZ falso'); await ana.setInputFiles('input[name="archivos[]"]', mal); await ana.click('button[value=oficial]'); await ana.waitForLoadState('domcontentloaded');
  ok(/no permitido/i.test(await ana.textContent('body')), 'archivo .exe rechazado con mensaje claro');
  await ana.goto(derUrl); ok(/Aún no hay derivaciones/.test(await ana.textContent('body')), 'al fallar el archivo NO se derivó nada');
  // 2) archivo válido
  await dest(ana); await ana.fill('[name=proveido]', 'Adjunto el presupuesto'); await ana.setInputFiles('input[name="archivos[]"]', PDF); await ana.click('button[value=oficial]'); await ana.waitForLoadState('domcontentloaded');
  const t = await ana.textContent('body'); ok(/Se adjuntaron 1 archivo/.test(t) && /Presupuesto_2027\.pdf/.test(t), 'derivación con PDF registrada y archivo listado');
  // 3) destinatario ve y descarga
  const beto = await sesion(b, 'u402'); await beto.goto(B + '/index.php?r=bandeja/entrada'); const enl = beto.locator('article.item', { hasText: nur }).locator('a.adj');
  ok(await enl.count() === 1, 'Beto ve el archivo adjunto en su Entrada');
  const url = new URL(await enl.getAttribute('href'), B + '/').toString(); const r = await beto.request.get(url); const buf = await r.body(); ok(r.status() === 200 && buf.equals(fs.readFileSync(PDF)), 'Beto descarga el archivo idéntico al original');
  // 4) un tercero sin acceso no puede
  const luis = await sesion(b, 'u404'); const r2 = await luis.request.get(url); ok(r2.status() === 404, 'un usuario sin acceso al trámite no puede descargarlo (' + r2.status() + ')');
  // 5) seguimiento muestra el archivo
  await ana.goto(B + '/index.php?r=seguimiento/index'); await ana.locator('main table a').filter({ hasText: nur }).first().click().catch(() => {}); await ana.waitForLoadState('domcontentloaded');
  ok(/Presupuesto_2027\.pdf/.test(await ana.textContent('body')), 'el seguimiento muestra el archivo de la derivación');
  // 6) archivo mayor al límite del servidor
  const grande = '/tmp/grande.pdf'; fs.writeFileSync(grande, Buffer.concat([Buffer.from('%PDF-1.4\n'), Buffer.alloc(3.5 * 1048576, 'a')]));
  await ana.goto(derUrl); await ana.selectOption('select[name=destino]', await ana.locator('select[name=destino] option', { hasText: 'SECRETARIO MUNICIPAL DE DESARROLLO HUMANO' }).first().getAttribute('value')); await ana.fill('[name=proveido]', 'Copia grande'); await ana.setInputFiles('input[name="archivos[]"]', grande); await ana.click('button[value=copia]'); await ana.waitForLoadState('domcontentloaded');
  ok(/superó el límite/i.test(await ana.textContent('body')), 'envío mayor al límite del servidor muestra aviso claro (no error de sesión)');
  await b.close(); console.log(fallos ? `\n${fallos} FALLO(S)` : '\nTODO OK'); process.exit(fallos ? 1 : 0); })().catch(e => { console.error(e); process.exit(1); });
