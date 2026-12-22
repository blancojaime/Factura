// Reparte las fechas de los trámites de ejemplo en varios días (más realista) y recaptura seguimiento/consulta.
const C = require('../manuales/cap.js'); const { execSync } = require('child_process'); const { ses, go, shot, fs, B } = C;
const sql = q => execSync(`mariadb -uroot --default-character-set=utf8mb4 correspondencia -N -e "${q}"`).toString().trim();
const A = JSON.parse(fs.readFileSync(__dirname + '/casoA.json')), Bj = JSON.parse(fs.readFileSync(__dirname + '/casoB.json'));
function repartir(hoja, inicioDias, saltosHoras) { const ids = sql(`SELECT id FROM derivaciones WHERE hoja_id=${hoja} ORDER BY id`).split('\n'); let h = inicioDias * 24; ids.forEach((id, i) => { h -= saltosHoras[i % saltosHoras.length]; sql(`UPDATE derivaciones SET fecha_envio=NOW()-INTERVAL ${Math.round(h)} HOUR, fecha_recepcion=IF(fecha_recepcion IS NULL, NULL, NOW()-INTERVAL ${Math.round(h) - 2} HOUR) WHERE id=${id}`); }); sql(`UPDATE hojas_ruta SET creado_en=NOW()-INTERVAL ${inicioDias * 24} HOUR WHERE id=${hoja}`); }
repartir(A.hA, 6, [0, 3, 30, 20, 26, 10, 22, 8, 20]); repartir(Bj.idB, 3, [0, 4, 20, 26, 18, 2]);
(async () => { await C.launch(); const alc = await ses(B, 'u401'), ven = await ses(B, 'u435'), pub = await ses(B);
  await go(alc, 'seguimiento/ver&id=' + A.hA); await shot(alc, 'pa-16-seguimiento', { alto: 1500, marks: [['.card', 1], ['.paso', 2]] });
  await go(ven, 'seguimiento/ver&id=' + Bj.idB); await shot(ven, 'pb-10-seguimiento', { alto: 1500, marks: [['.card', 1], ['.paso', 2]] });
  await pub.goto(B + '/index.php?r=consulta/index', { waitUntil: 'domcontentloaded' }); await pub.fill('[name=nur]', Bj.nurB); await pub.fill('[name=codigo]', Bj.codB); await pub.click('button.btn.primary'); await pub.waitForLoadState('domcontentloaded'); await shot(pub, 'pb-09-consulta-concluido', { alto: 1180, marks: [['.cs-estado', 1], ['.cs-actual', 2], ['.cs-linea', 3]] });
  for (const f of fs.readdirSync(C.IMG).filter(f => /^p[ab]-/.test(f))) fs.renameSync(C.IMG + f, __dirname + '/img/' + f);
  await C.close(); console.log('fechas ok'); })();
