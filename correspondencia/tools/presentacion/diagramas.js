const C = require('../manuales/cap.js'); const fs = require('fs');
const css = `body{margin:0;font-family:Arial,sans-serif;background:#fff;color:#1d2b3a}.n{position:absolute;width:250px;border-radius:14px;color:#fff;padding:12px 10px;text-align:center;box-shadow:0 3px 10px #0003}.n b{font-size:21px;display:block}.n small{font-size:15px;opacity:.92;display:block;margin-top:4px}.n i{font-size:14px;font-style:normal;opacity:.85}.num{position:absolute;width:44px;height:44px;border-radius:50%;background:#e03131;color:#fff;font:700 24px Arial;display:flex;align-items:center;justify-content:center;border:3px solid #fff;box-shadow:0 2px 6px #0004}.lg{position:absolute;font-size:19px;line-height:1.45}`;
const nodo = (x, y, c, t, s, p) => `<div class="n" style="left:${x}px;top:${y}px;background:${c}"><b>${t}</b><i>${p}</i><small>${s}</small></div>`;
const flecha = (x1, y1, x2, y2, col = '#16457a', dash = '') => `<line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke="${col}" stroke-width="5" ${dash} marker-end="url(#a${col.slice(1)})"/>`;
const defs = c => `<marker id="a${c.slice(1)}" markerWidth="10" markerHeight="10" refX="8" refY="5" orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="${c}"/></marker>`;
const num = (n, x, y) => `<div class="num" style="left:${x}px;top:${y}px">${n}</div>`;
const A = `<style>${css}</style><body style="width:1600px;height:800px;position:relative"><svg width="1600" height="800" style="position:absolute;left:0;top:0"><defs>${defs('#16457a')}${defs('#1f6f3d')}${defs('#8b1e3f')}${defs('#777777')}</defs>
${flecha(480, 255, 700, 175, '#16457a')}${flecha(1000, 170, 1160, 250, '#16457a')}${flecha(1130, 345, 960, 400, '#1f6f3d')}${flecha(660, 420, 440, 345, '#1f6f3d')}${flecha(170, 405, 495, 575, '#16457a')}${flecha(640, 545, 330, 390, '#1f6f3d')}${flecha(240, 250, 240, 165, '#777777', 'stroke-dasharray="10 8"')}</svg>
${nodo(110, 280, '#16457a', 'Alcalde', 'ALCALDE (SA) MUNICIPAL', 'Yujra Coronado Vicente')}
${nodo(700, 80, '#3f3d9a', 'Sec. Adm. Financiero', 'SECRETARIO MUNICIPAL ADMINISTRATIVO FINANCIERO', 'Campero Vino Jhonny')}
${nodo(1180, 270, '#0f766e', 'Planificación y Presupuestos', 'JEFE DE UNIDAD', 'Valencia Mamani Nelzon')}
${nodo(700, 400, '#3f3d9a', 'Sec. Adm. Financiero', 'recibe la certificación y arma su informe', 'Campero Vino Jhonny')}
${nodo(480, 540, '#8b1e3f', 'Director Jurídico', 'DIRECTOR (A) JURIDICO', 'Albarracín Troche Anadeiska')}
${nodo(110, 60, '#a16207', 'Sec. de Obras Públicas', 'COPIA (solo conocimiento)', 'Apaza Cocarico José G.')}
${num(1, 560, 185)}${num(2, 1070, 190)}${num(3, 1100, 395)}${num(4, 520, 380)}${num(5, 255, 500)}${num(6, 470, 440)}
<div class="lg" style="left:1180px;top:520px;width:380px"><b>Recorrido</b><br>① Alcalde → Secretario (urgente, con archivo)<br>② Secretario → Planificación<br>③ Planificación → Secretario (certificación)<br>④ Secretario → Alcalde (informe)<br>⑤ Alcalde → Jurídico (con archivo)<br>⑥ Jurídico → Alcalde (informe legal)<br><span style="color:#a16207">- - ➜ copia al Secretario de Obras</span></div></body>`;
const B = `<style>${css}</style><body style="width:1600px;height:640px;position:relative"><svg width="1600" height="640" style="position:absolute;left:0;top:0"><defs>${defs('#16457a')}${defs('#777777')}${defs('#1f6f3d')}</defs>
${flecha(250, 150, 330, 150)}${flecha(580, 150, 640, 150)}${flecha(890, 150, 960, 150)}${flecha(1210, 150, 1290, 150)}${flecha(1415, 230, 1415, 360)}${flecha(1285, 440, 900, 440, '#1f6f3d')}</svg>
${nodo(0, 80, '#a16207', 'Proveedor', 'Ferretería Altiplano S.R.L.', 'Marcelo Quispe Choque')}
${nodo(330, 80, '#c2410c', 'Ventanilla', 'RESPONSABLE DE ARCHIVO', 'Lucas Gironda Elizabeth G.')}
${nodo(640, 80, '#3f3d9a', 'Sec. Adm. Financiero', 'SECRETARIO MUNICIPAL ADMINISTRATIVO FINANCIERO', 'Campero Vino Jhonny')}
${nodo(960, 80, '#0f766e', 'Almacenes', 'RESPONSABLE DE ALMACENES', 'Pinto Narvaez Macgyver')}
${nodo(1290, 80, '#3f3d9a', 'Sec. Adm. Financiero', 'recibe la conformidad', 'Campero Vino Jhonny')}
${nodo(1290, 360, '#16457a', 'Director Adm. Financiero', 'DIRECTOR (A) ADMINISTRATIVO FINANCIERO', 'Chuca Ordoñez Edwin Tony')}
${nodo(640, 360, '#1f6f3d', 'Pago y archivo', 'Trámite concluido y archivado', '')}
<div class="lg" style="left:20px;top:300px;width:560px"><b>📱 El proveedor consulta cuando quiera</b><br>con el <b>NUR</b> y el <b>código de control</b> de su cargo: ve en qué oficina está su pago, sin llamar ni ir a preguntar.</div>
${num(1, 262, 100)}${num(2, 592, 100)}${num(3, 902, 100)}${num(4, 1222, 100)}${num(5, 1430, 270)}${num(6, 1080, 395)}</body>`;
(async () => { await C.launch(); const p = await C.ses(C.B);
  for (const [n, html, h] of [['dg-mapa-A', A, 800], ['dg-mapa-B', B, 640]]) { await p.setViewportSize({ width: 1600, height: h }); await p.setContent(html); await p.screenshot({ path: __dirname + '/img/' + n + '.png' }); console.log(n); }
  await C.close(); })();
