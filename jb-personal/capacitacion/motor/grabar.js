// Graba la pantalla de la aplicación siguiendo un plan JSON {url, usuario, clave, pasos:[{id, dur, acciones:[...]}]}
// y escribe <salida>.json con el instante de inicio de cada paso. Uso: node grabar.js plan.json salida_dir
const { chromium } = require('playwright');
const fs = require('fs');
const plan = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
const out = process.argv[3];
const { execFileSync } = require('child_process');
const path = require('path');
const dormir = (ms) => new Promise((r) => setTimeout(r, ms));

const CURSOR = `
(() => {
  if (window.__cur) return;
  const Z = 1.3;
  const add = () => {
    if (document.documentElement) document.documentElement.style.zoom = Z;
    if (!document.body || document.getElementById('__cur')) return;
    const c = document.createElement('div'); c.id = '__cur';
    c.style.cssText = 'position:fixed;left:-50px;top:-50px;width:22px;height:22px;margin:-11px 0 0 -11px;border-radius:50%;background:rgba(214,110,20,.55);border:3px solid #8a3a0a;z-index:2147483647;pointer-events:none;transition:left .7s ease,top .7s ease,transform .15s;box-shadow:0 0 0 0 rgba(214,110,20,.6)';
    document.body.appendChild(c);
    const st = document.createElement('style');
    st.textContent = '@keyframes __p{0%{box-shadow:0 0 0 0 rgba(214,110,20,.7)}100%{box-shadow:0 0 0 34px rgba(214,110,20,0)}} .__res{outline:4px solid #d66e14 !important;outline-offset:3px;border-radius:6px;transition:outline .2s}';
    document.head.appendChild(st);
    window.__cur = c;
  };
  document.addEventListener('DOMContentLoaded', add); document.addEventListener('readystatechange', add); add();
  setInterval(() => document.querySelectorAll('.banner').forEach((b) => { if (/Periodo de prueba|periodo de prueba/.test(b.textContent)) b.style.display = 'none'; }), 300);
  window.__mover = (x, y) => { add(); const c = document.getElementById('__cur'); c.style.left = (x / Z) + 'px'; c.style.top = (y / Z) + 'px'; };
  window.__pulso = () => { const c = document.getElementById('__cur'); if (c) { c.style.animation = 'none'; void c.offsetWidth; c.style.animation = '__p .5s'; } };
})();`;

(async () => {
  fs.mkdirSync(out, { recursive: true });
  const b = await chromium.launch();
  const ctx = await b.newContext({ viewport: { width: 1920, height: 1080 }, deviceScaleFactor: 1, locale: 'es-BO',
    recordVideo: { dir: out, size: { width: 1920, height: 1080 } } });
  await ctx.addInitScript(CURSOR);
  const t0 = Date.now();
  const p = await ctx.newPage();
  const errs = [];
  p.on('popup', (pp) => pp.close().catch(() => {}));
  p.on('dialog', (d) => d.accept().catch(() => {}));
  p.on('pageerror', (e) => errs.push('PAGEERR ' + e.message));
  const marcas = [];
  const loc = (s) => p.locator(s).first();
  const mover = async (s) => {
    const l = loc(s); await l.scrollIntoViewIfNeeded(); const r = await l.boundingBox();
    if (!r) return;
    await p.evaluate(([x, y]) => window.__mover(x, y), [r.x + Math.min(r.width / 2, 120), r.y + r.height / 2]);
    await dormir(800);
  };
  const acc = {
    ir: async (n) => { await mover(`nav a:text-is("${n}")`); await p.evaluate(() => window.__pulso()); await loc(`nav a:text-is("${n}")`).click(); await dormir(900); },
    click: async (s) => { await mover(s); await p.evaluate(() => window.__pulso()); await loc(s).click(); await dormir(700); },
    llenar: async ([s, v]) => { await mover(s); await loc(s).click(); const tipo = await loc(s).getAttribute('type');
      if (tipo === 'date' || tipo === 'time') { await loc(s).fill(String(v)); await loc(s).dispatchEvent('change'); } else { await loc(s).fill(''); await loc(s).pressSequentially(String(v), { delay: 70 }); } await dormir(300); },
    elegir: async ([s, v]) => { await mover(s); await loc(s).selectOption(v); await dormir(500); },
    marcar: async (s) => { await mover(s); await loc(s).check(); await dormir(400); },
    resaltar: async (s) => { await mover(s); await p.evaluate((q) => { document.querySelectorAll('.__res').forEach((e) => e.classList.remove('__res')); }, s);
      await loc(s).evaluate((e) => e.classList.add('__res')); await dormir(300); },
    quitar: async () => { await p.evaluate(() => document.querySelectorAll('.__res').forEach((e) => e.classList.remove('__res'))); },
    visor: async (a) => {            // muestra un PDF/DOCX/XLSX generado por la aplicación (api) como imagen a pantalla completa
      const [api, pagina] = Array.isArray(a) ? a : [a, 1];
      const b64 = await p.evaluate(async (u) => { const r = await fetch(u, { headers: { Authorization: 'Bearer ' + sessionStorage.getItem('tok') } }); const b = new Uint8Array(await r.arrayBuffer()); let s = ''; for (const x of b) s += String.fromCharCode(x); return btoa(s); }, api);
      const tmp = fs.mkdtempSync(path.join(require('os').tmpdir(), 'vis-'));
      const ext = /docx/.test(api) ? 'docx' : /xlsx/.test(api) ? 'xlsx' : 'pdf';
      fs.writeFileSync(path.join(tmp, 'd.' + ext), Buffer.from(b64, 'base64'));
      if (ext !== 'pdf') execFileSync('soffice', ['--headless', '--convert-to', 'pdf', '--outdir', tmp, path.join(tmp, 'd.' + ext)], { stdio: 'ignore' });
      execFileSync('pdftoppm', ['-png', '-r', '110', '-f', String(pagina), '-l', String(pagina), path.join(tmp, 'd.pdf'), path.join(tmp, 'img')]);
      const f = fs.readdirSync(tmp).find((x) => x.startsWith('img') && x.endsWith('.png'));
      const png = fs.readFileSync(path.join(tmp, f)).toString('base64');
      await p.evaluate((d) => { const o = document.createElement('div'); o.id = '__visor'; o.style.cssText = 'position:fixed;inset:0;background:rgba(40,25,15,.82);z-index:2147483000;display:flex;align-items:center;justify-content:center';
        o.innerHTML = '<img style="max-height:96%;max-width:96%;box-shadow:0 8px 40px #000;background:#fff" src="data:image/png;base64,' + d + '">'; document.body.appendChild(o); }, png);
      await dormir(800);
    },
    cerrar_visor: async () => { await p.evaluate(() => { const o = document.getElementById('__visor'); if (o) o.remove(); }); await dormir(300); },
    esperar: async (ms) => { await dormir(ms); },
    bajar: async (px) => { await p.mouse.wheel(0, px); await dormir(600); },
    archivo: async ([s, ruta]) => { await loc(s).setInputFiles(ruta); await dormir(500); },
    ir_url: async (u) => { await p.goto(plan.url + u); await dormir(1200); },
    js: async (code) => { await p.evaluate(code); await dormir(300); },
    tecla: async (k) => { await p.keyboard.press(k); await dormir(300); },
  };
  await p.goto(plan.url);
  if (plan.usuario) {
    await p.waitForSelector('input[name=username]');
    await p.fill('input[name=username]', plan.usuario); await p.fill('input[name=password]', plan.clave);
    await p.click('button[type=submit]'); await p.waitForSelector('nav');
  }
  for (const paso of plan.pasos) {
    const ini = Date.now();
    marcas.push({ id: paso.id, t: (ini - t0) / 1000 });
    for (const a of paso.acciones || []) {
      const k = Object.keys(a)[0];
      try { await acc[k](a[k]); } catch (e) { errs.push(`PASO ${paso.id} ${k}: ${e.message.split('\n')[0]}`); }
    }
    const resto = paso.dur * 1000 + 500 - (Date.now() - ini);
    if (resto > 0) await dormir(resto);
  }
  const fin = (Date.now() - t0) / 1000;
  await dormir(600);
  const vid = p.video();
  await ctx.close(); await b.close();
  const ruta = await vid.path();
  fs.writeFileSync(out + '/marcas.json', JSON.stringify({ marcas, fin, video: ruta, errores: errs }, null, 1));
  console.log(errs.length ? 'ERRORES:\n' + errs.join('\n') : 'OK sin errores', ruta);
})();
