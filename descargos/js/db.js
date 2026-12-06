'use strict';
const DB = (() => {
  let p;
  const open = () => p || (p = new Promise((ok, no) => {
    const r = indexedDB.open('descargos-muni', 1);
    r.onupgradeneeded = () => r.result.createObjectStore('d', { keyPath: 'id' });
    r.onsuccess = () => ok(r.result); r.onerror = () => no(r.error);
  }));
  const tx = async (mode, fn) => {
    const db = await open();
    return new Promise((ok, no) => { const t = db.transaction('d', mode); const r = fn(t.objectStore('d')); t.oncomplete = () => ok(r && r.result); t.onerror = () => no(t.error); t.onabort = () => no(t.error); });
  };
  return { all: () => tx('readonly', s => s.getAll()), get: id => tx('readonly', s => s.get(id)), put: o => tx('readwrite', s => s.put(o)), del: id => tx('readwrite', s => s.delete(id)), clear: () => tx('readwrite', s => s.clear()) };
})();
const CFGKEY = 'descargos-cfg';
function cargarCfg() {
  const base = R.CFG0();
  try { const s = JSON.parse(localStorage.getItem(CFGKEY) || '{}'); return Object.assign(base, s, { entidad: { ...base.entidad, ...s.entidad }, autoridad: { ...base.autoridad, ...s.autoridad }, financiero: { ...base.financiero, ...s.financiero }, plazos: { ...base.plazos, ...s.plazos }, escala: { ...base.escala, ...s.escala } }); }
  catch (e) { return base; }
}
function guardarCfg(c) { localStorage.setItem(CFGKEY, JSON.stringify(c)); }
