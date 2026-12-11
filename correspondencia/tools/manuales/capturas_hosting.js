// Instalación REAL en Apache (puerto 8081) siguiendo el manual de hosting; guarda capturas img/h-*.jpg
const C = require('./cap.js'); const { execSync } = require('child_process'); const H = 'http://127.0.0.1:8081';
(async () => { await C.launch(); const p = await C.ses(H); p.setDefaultTimeout(30000);
  await p.goto(H + '/install.php', { waitUntil: 'domcontentloaded' }); console.log(p.url());
  await p.fill('[name=host]', 'localhost'); await p.fill('[name=dbname]', 'hosting_prueba'); await p.fill('[name=dbuser]', 'hp_user'); await p.fill('[name=dbpass]', 'ClaveSegura#2026');
  await p.fill('[name=entidad]', 'Gobierno Autónomo Municipal de Ejemplo'); await p.fill('[name=sigla]', 'GAME'); await p.fill('[name=adm_nombre]', 'Administrador del Sistema'); await p.fill('[name=adm_login]', 'admin'); await p.fill('[name=adm_pass]', 'Admin12345');
  await C.shot(p, 'h-01-install-form', { alto: 900, marks: [['[name=host]', 1], ['[name=dbname]', 2], ['[name=dbuser]', 3], ['[name=dbpass]', 4], ['[name=entidad]', 5], ['[name=sigla]', 6], ['[name=adm_login]', 7], ['[name=adm_pass]', 8], ['button', 9]] });
  await p.click('button'); await p.waitForLoadState('domcontentloaded'); await C.shot(p, 'h-02-install-ok', { alto: 700 }); console.log((await p.textContent('body')).replace(/\s+/g, ' ').slice(0, 400));
  await p.close(); console.log('FIN');
  await C.close(); })().catch(e => { console.error(e); process.exit(1); });
