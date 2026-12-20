// Utilidades de interfaz
export const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
export const $ = (sel, r = document) => r.querySelector(sel);
export const $$ = (sel, r = document) => [...r.querySelectorAll(sel)];
export function toast(msg, error = false) {
  const d = document.createElement('div'); d.textContent = msg; if (error) d.className = 'err';
  $('#toast').appendChild(d); setTimeout(() => d.remove(), error ? 6000 : 3000);
}
export const msgError = (e) => (e && e.message ? e.message : String(e));
export async function seguro(fn) { try { return await fn(); } catch (e) { console.error(e); toast(msgError(e), true); return undefined; } }

/** Ventana modal. Devuelve {el, cerrar}. */
export function modal(titulo, cuerpo, acciones = []) {
  const el = document.createElement('div'); el.className = 'modal';
  el.innerHTML = `<div class="caja"><h2>${esc(titulo)}</h2><div class="cuerpo">${cuerpo}</div><div class="acc"></div></div>`;
  const acc = $('.acc', el);
  const cerrar = () => el.remove();
  for (const a of acciones) {
    const b = document.createElement('button'); b.textContent = a.t; b.className = a.cls || ''; b.type = 'button';
    b.onclick = async () => { if (a.fn) { b.disabled = true; try { const r = await a.fn(el); if (r !== false) cerrar(); } catch (e) { toast(msgError(e), true); } b.disabled = false; } else cerrar(); };
    acc.appendChild(b);
  }
  $('#modales').appendChild(el);
  return { el, cerrar };
}
export const hayModal = () => !!$('#modales .modal');
export function confirmar(texto, ok = 'Aceptar', cls = '') {
  return new Promise((res) => {
    modal('Confirmar', `<p>${esc(texto)}</p>`, [{ t: 'Cancelar', cls: 'sec', fn: () => { res(false); } }, { t: ok, cls, fn: () => { res(true); } }]);
  });
}
export function pedir(titulo, etiqueta, valor = '') {
  return new Promise((res) => {
    const m = modal(titulo, `<label>${esc(etiqueta)}</label><input id="__p" value="${esc(valor)}">`, [{ t: 'Cancelar', cls: 'sec', fn: () => { res(null); } }, { t: 'Aceptar', fn: (el) => { res($('#__p', el).value.trim()); } }]);
    setTimeout(() => $('#__p', m.el).focus(), 50);
  });
}
export const opts = (lista, sel, vacio) => (vacio !== undefined ? `<option value="">${esc(vacio)}</option>` : '') + lista.map(([v, t]) => `<option value="${esc(v)}"${String(v) === String(sel) ? ' selected' : ''}>${esc(t)}</option>`).join('');
export const val = (id, r = document) => { const e = $('#' + id, r); return e ? e.value.trim() : ''; };
export const abrirArchivo = (accept, multiple = false) => new Promise((res) => {
  const i = document.createElement('input'); i.type = 'file'; i.accept = accept; i.multiple = multiple;
  i.onchange = () => res(multiple ? [...i.files] : i.files[0] || null); i.click();
});
export const fechaHora = (iso) => (iso ? new Date(iso).toLocaleString('es-BO') : '');
export const ctx = { ir: (h) => { location.hash = h; }, redibujar: () => {}, estado: {} };
