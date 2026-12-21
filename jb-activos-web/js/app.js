import { crearBackend } from './datos.js';
import { S, cargar, rol, esAdmin, puedeInventariar, puedeAlmacen, cfg } from './dominio.js';
import { $, $$, esc, toast, seguro, ctx, hayModal, val } from './ui.js';
import { vistaInicio, vistaEdificios, vistaCatalogo, vistaCodificar, vistaEtiquetas } from './vistas1.js';
import { vistaActivos, vistaReportes } from './vistas2.js';
import { vistaAlmacen, vistaIntercambio, vistaConfig } from './vistas3.js';
import { vistaPlan } from './vistas4.js';

const RUTAS = {
  inicio: ['🏠 Inicio', vistaInicio, () => true],
  edificios: ['🏢 Edificios', vistaEdificios, () => true],
  catalogo: ['📚 Catálogo', vistaCatalogo, () => true],
  codificar: ['🔢 Codificar', vistaCodificar, puedeInventariar],
  etiquetas: ['🏷 Stickers', vistaEtiquetas, puedeInventariar],
  activos: ['📋 Fichas', vistaActivos, () => true],
  reportes: ['📄 Reportes', vistaReportes, () => true],
  almacen: ['📦 Unidad AF', vistaAlmacen, puedeAlmacen],
  plan: ['🗓 Planificación', vistaPlan, esAdmin],
  intercambio: ['🔁 Intercambio', vistaIntercambio, puedeInventariar],
  config: ['⚙ Configuración', vistaConfig, () => true],
};
const ruta = () => { const r = (location.hash || '#/inicio').replace('#/', ''); return RUTAS[r] && RUTAS[r][2]() ? r : 'inicio'; };
const app = () => $('#app');

function pantallaLogin(primera) {
  const online = S.be.modo === 'online';
  app().innerHTML = `<div class="login"><div class="card"><img src="icons/logo_jb.png" alt="JB"><h2>JB-Activos Web</h2><p class="mini">Inventario y codificación de activos fijos en línea</p>
  ${!online ? '<div class="aviso">MODO DEMO: los datos se guardan solo en este navegador.</div>' : ''}
  <div id="lf"><label>Usuario</label><input id="l_u" autocomplete="username" autocapitalize="none"><label>${primera ? 'Contraseña (mínimo 6)' : 'Contraseña'}</label><input id="l_c" type="password" autocomplete="${primera ? 'new-password' : 'current-password'}">
  <div id="l_nom" style="display:none"><label>Nombre completo</label><input id="l_n"></div>
  <button id="l_ok" style="width:100%;margin-top:14px">${primera ? 'Crear administrador' : 'Ingresar'}</button>
  ${online && !primera ? '<button id="l_reg" class="sec" style="width:100%;margin-top:8px">Solicitar acceso (nuevo usuario)</button>' : ''}</div></div></div>`;
  let registrando = primera;
  if (primera) $('#l_nom').style.display = 'block';
  const reg = $('#l_reg');
  if (reg) reg.addEventListener('click', () => { registrando = !registrando; $('#l_nom').style.display = registrando ? 'block' : 'none'; $('#l_ok').textContent = registrando ? 'Enviar solicitud' : 'Ingresar'; reg.textContent = registrando ? 'Ya tengo usuario' : 'Solicitar acceso (nuevo usuario)'; });
  const enviar = () => seguro(async () => {
    const u = val('l_u'), c = $('#l_c').value;
    if (registrando) {
      await S.be.registrar(u, c, val('l_n') || u);
      try { await S.be.login(u, c); } catch (e) { if (primera || !online) throw e; }
      if (!S.be.sesion()) { toast('Solicitud enviada. Espere la aprobación del administrador.'); return; }
    } else await S.be.login(u, c);
    await iniciar();
  });
  $('#l_ok').onclick = enviar; $('#l_c').onkeydown = (e) => { if (e.key === 'Enter') enviar(); };
}

function pantallaPendiente() {
  app().innerHTML = `<div class="login"><div class="card"><h2>Acceso pendiente</h2><p>Su usuario <b>${esc(S.ses.usuario)}</b> aún no tiene un rol asignado o está desactivado. Pida al administrador que lo habilite y vuelva a ingresar.</p><button id="out">Salir</button></div></div>`;
  $('#out').onclick = async () => { await S.be.logout(); S.ses = null; arrancar(); };
}

function cascaron() {
  const online = S.be.modo === 'online';
  app().innerHTML = `<header class="top"><img src="icons/logo_jb.png" alt="JB"><h1>JB-Activos Web <span class="badge ${online ? '' : 'na'}" style="vertical-align:middle">${online ? 'EN LÍNEA' : 'DEMO'}</span></h1>
  <span id="est" class="badge na" style="display:none"></span><div class="usr"><b>${esc(S.ses.nombre || S.ses.usuario)}</b><br>${esc(rol())} · <a href="#" id="salir" style="color:#fff">Salir</a></div></header>
  <nav class="menu"></nav><main id="vista"></main>`;
  $('#salir').onclick = async (e) => { e.preventDefault(); await S.be.logout(); S.ses = null; arrancar(); };
  estadoRed();
}
function estadoRed() {
  const b = $('#est'); if (!b) return; const p = S.be.pendientes(); const off = !navigator.onLine;
  b.style.display = off || p ? '' : 'none'; b.textContent = (off ? 'Sin conexión' : '') + (p ? ` · ${p} por enviar` : '');
}
window.addEventListener('online', estadoRed); window.addEventListener('offline', estadoRed); window.addEventListener('cola', estadoRed);

function dibujar() {
  if (!$('#vista')) return; const r = ruta(); ctx.sucio = false;
  $('nav.menu').innerHTML = Object.entries(RUTAS).filter(([, v]) => v[2]()).map(([k, v]) => `<a href="#/${k}" data-r="${k}">${v[0]}</a>`).join('');
  $$('nav.menu a').forEach((a) => a.classList.toggle('act', a.dataset.r === r));
  seguro(async () => RUTAS[r][1]($('#vista')));
}
ctx.redibujar = dibujar; ctx.ir = (h) => { location.hash = h; };
window.addEventListener('hashchange', dibujar);

let poll = null;
async function iniciar() {
  S.ses = S.be.sesion();
  if (!S.ses) return pantallaLogin(!(await S.be.hayUsuarios()));
  if (!['ADMIN', 'INVENTARIADOR', 'ALMACEN'].includes(S.ses.rol)) return pantallaPendiente();
  app().innerHTML = '<p class="cargando">Cargando datos…</p>';
  try { await cargar(); } catch (e) { app().innerHTML = `<div class="login"><div class="card"><h3>No se pudo cargar</h3><p>${esc(e.message)}</p><p class="mini">Revise la conexión o la configuración del servidor (Configuración → Probar conexión).</p><button id="rt">Reintentar</button></div></div>`; $('#rt').onclick = () => location.reload(); return; }
  cascaron(); dibujar();
  clearInterval(poll);
  if (S.be.modo === 'online') poll = setInterval(async () => { if (!hayModal() && navigator.onLine && !['codificar', 'etiquetas'].includes(ruta()) && !ctx.sucio && !/^(INPUT|TEXTAREA|SELECT)$/.test((document.activeElement && document.activeElement.tagName) || '')) { try { await cargar(); dibujar(); } catch { /* sin red */ } } }, 45000);
}
async function arrancar() { try { S.be = S.be || await crearBackend(); await iniciar(); } catch (e) { app().innerHTML = `<div class="login"><div class="card"><h3>Error</h3><p>${esc(e.message)}</p></div></div>`; console.error(e); } }
window.__jb = { S, cfg, esAdmin };
arrancar();
if ('serviceWorker' in navigator && (location.protocol === 'https:' || location.hostname === 'localhost')) navigator.serviceWorker.register('sw.js').catch(() => {});
