const C = require('./cap.js'); const H = 'http://127.0.0.1:8081';
(async () => { await C.launch(); const p = await C.ses(H, 'admin', 'Admin12345'); p.setDefaultTimeout(60000);
  await C.shot(p, 'h-03-primer-ingreso-admin', { alto: 700 });
  await p.goto(H + '/index.php?r=admin/importar', { waitUntil: 'domcontentloaded' }); await p.setInputFiles('[name=archivo]', C.dir + '/../../database/Cargos_y_Oficinas_GAM.xlsx');
  await C.shot(p, 'h-04-importar', { alto: 600, marks: [['[name=archivo]', 1], ['button.btn.primary', 2]] });
  await p.click('button:has-text("Subir y revisar")'); await p.waitForLoadState('domcontentloaded'); await C.shot(p, 'h-05-importar-revision', { alto: 900, marks: [['button.btn.primary', 1, 'Confirmar']] });
  await p.click('button:has-text("Confirmar e importar")'); await p.waitForLoadState('domcontentloaded'); await p.waitForTimeout(500); await C.shot(p, 'h-06-importado', { alto: 800 });
  console.log((await p.textContent('main')).replace(/\s+/g, ' ').slice(0, 300));
  await C.close(); })().catch(e => { console.error(e); process.exit(1); });
