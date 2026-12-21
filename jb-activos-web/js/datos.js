// Capa de datos de JB-Activos Web.
// Dos implementaciones con la MISMA interfaz:
//   · LocalBackend    → modo DEMO / sin servidor: todo en IndexedDB del navegador (un solo equipo).
//   · SupabaseBackend → modo EN LÍNEA: base compartida (Postgres) + fotos (Storage) + usuarios (Auth).
import { CONFIG_WEB } from '../config.js';

export const TABLAS = ['edificios', 'ambientes', 'cuentas', 'aux_cta', 'activos', 'docs_almacen'];
export const ROLES = ['ADMIN', 'INVENTARIADOR', 'ALMACEN'];
export const uuid = () => (crypto.randomUUID ? crypto.randomUUID() : 'id-' + Date.now().toString(36) + Math.random().toString(36).slice(2));
const ahora = () => new Date().toISOString();

// ───────────────────────── IndexedDB mínimo ─────────────────────────
function abrirIdb(nombre, stores) {
  return new Promise((ok, err) => {
    const r = indexedDB.open(nombre, 1);
    r.onupgradeneeded = () => { for (const s of stores) if (!r.result.objectStoreNames.contains(s)) r.result.createObjectStore(s, { keyPath: s === 'fotos' || s === 'kv' ? 'k' : 'id' }); };
    r.onsuccess = () => ok(r.result);
    r.onerror = () => err(r.error);
  });
}
const tx = (db, s, modo, fn) => new Promise((ok, err) => {
  const t = db.transaction(s, modo); const st = t.objectStore(s); let res;
  try { res = fn(st); } catch (e) { err(e); return; }
  t.oncomplete = () => ok(res && 'result' in res ? res.result : res); t.onerror = () => err(t.error);
});
const idbTodo = (db, s) => new Promise((ok, err) => { const r = db.transaction(s).objectStore(s).getAll(); r.onsuccess = () => ok(r.result); r.onerror = () => err(r.error); });
const idbGet = (db, s, k) => new Promise((ok, err) => { const r = db.transaction(s).objectStore(s).get(k); r.onsuccess = () => ok(r.result); r.onerror = () => err(r.error); });
const idbPut = (db, s, v) => tx(db, s, 'readwrite', (st) => st.put(v));
const idbDel = (db, s, k) => tx(db, s, 'readwrite', (st) => st.delete(k));

async function hash(clave, sal) {
  const k = await crypto.subtle.importKey('raw', new TextEncoder().encode(clave), 'PBKDF2', false, ['deriveBits']);
  const bits = await crypto.subtle.deriveBits({ name: 'PBKDF2', salt: new TextEncoder().encode(sal), iterations: 100000, hash: 'SHA-256' }, k, 256);
  return [...new Uint8Array(bits)].map((b) => b.toString(16).padStart(2, '0')).join('');
}
export const emailDe = (usuario) => `${usuario.toLowerCase().trim()}@${CONFIG_WEB.EMAIL_DOMINIO || 'gmail.com'}`;
const AVISO_CONFIRM = 'Supabase está intentando enviar un correo de confirmación. Entre a Supabase → Authentication → Sign In / Providers → Email, DESACTIVE «Confirm email», guarde, borre el usuario en Authentication → Users si aparece, y reintente.';
export function traducirError(msg) {
  const m = String(msg || '');
  if (/rate limit|over_email_send/i.test(m)) return AVISO_CONFIRM;
  if (/not confirmed|email_not_confirmed/i.test(m)) return AVISO_CONFIRM;
  if (/already registered|already been registered|already exists/i.test(m)) return 'Ese usuario ya existe.';
  if (/invalid login/i.test(m)) return 'Usuario o contraseña incorrectos.';
  if (/fetch|network|Load failed/i.test(m)) return 'No hay conexión con el servidor. Revise su internet.';
  return m;
}
export const usuarioValido = (u) => /^[a-z0-9._-]{3,30}$/.test(u);

// ───────────────────────── Modo DEMO (local) ─────────────────────────
export class LocalBackend {
  modo = 'demo';
  async init() {
    this.db = await abrirIdb('jb_activos_web_demo', [...TABLAS, 'perfiles', 'fotos', 'kv']);
    const s = await idbGet(this.db, 'kv', 'sesion');
    this._ses = s ? s.v : null;
  }
  async hayUsuarios() { return (await idbTodo(this.db, 'perfiles')).length > 0; }
  sesion() { return this._ses; }
  async login(usuario, clave) {
    const p = (await idbTodo(this.db, 'perfiles')).find((x) => x.usuario === usuario.toLowerCase().trim());
    if (!p || p.hash !== (await hash(clave, p.sal))) throw new Error('Usuario o contraseña incorrectos.');
    if (!p.activo) throw new Error('El usuario está desactivado.');
    this._ses = { id: p.id, usuario: p.usuario, nombre: p.nombre, rol: p.rol };
    await idbPut(this.db, 'kv', { k: 'sesion', v: this._ses });
    return this._ses;
  }
  async registrar(usuario, clave, nombre, rol) {
    usuario = usuario.toLowerCase().trim();
    if (!usuarioValido(usuario)) throw new Error('Usuario: 3 a 30 caracteres (letras minúsculas, números, punto, guion).');
    if (clave.length < 6) throw new Error('La contraseña debe tener al menos 6 caracteres.');
    const todos = await idbTodo(this.db, 'perfiles');
    if (todos.some((x) => x.usuario === usuario)) throw new Error('Ese usuario ya existe.');
    const sal = uuid();
    const p = { id: uuid(), usuario, nombre: nombre || usuario, rol: todos.length ? rol || 'INVENTARIADOR' : 'ADMIN', activo: true, sal, hash: await hash(clave, sal) };
    await idbPut(this.db, 'perfiles', p);
    return p;
  }
  async logout() { this._ses = null; await idbDel(this.db, 'kv', 'sesion'); }
  async perfiles() { return (await idbTodo(this.db, 'perfiles')).map(({ sal, hash: h, ...r }) => r); }
  async actualizarPerfil(id, cambios) { const p = await idbGet(this.db, 'perfiles', id); await idbPut(this.db, 'perfiles', { ...p, ...cambios }); }
  async cambiarClave(clave) {
    const p = await idbGet(this.db, 'perfiles', this._ses.id); p.sal = uuid(); p.hash = await hash(clave, p.sal); await idbPut(this.db, 'perfiles', p);
  }
  async todo(t) { return idbTodo(this.db, t); }
  async guardar(t, fila) { fila.actualizado = ahora(); await idbPut(this.db, t, fila); return fila; }
  async guardarVarios(t, filas) { for (const f of filas) await this.guardar(t, f); }
  async borrar(t, id) { await idbDel(this.db, t, id); }
  async getKv(k) { const r = await idbGet(this.db, 'kv', 'x_' + k); return r ? r.v : null; }
  async setKv(k, v) { await idbPut(this.db, 'kv', { k: 'x_' + k, v }); }
  async getConfig() { const r = await idbGet(this.db, 'kv', 'config'); return r ? r.v : {}; }
  async setConfig(c) { await idbPut(this.db, 'kv', { k: 'config', v: c }); }
  async subirFoto(ruta, blob) { await idbPut(this.db, 'fotos', { k: ruta, blob }); }
  async urlFoto(ruta) {
    if (!ruta) return null;
    this._u = this._u || new Map();
    if (this._u.has(ruta)) return this._u.get(ruta);
    const f = await idbGet(this.db, 'fotos', ruta); if (!f) return null;
    const u = URL.createObjectURL(f.blob); this._u.set(ruta, u); return u;
  }
  async blobFoto(ruta) { const f = await idbGet(this.db, 'fotos', ruta); return f ? f.blob : null; }
  pendientes() { return 0; }
  async diagnostico() { return ['Modo DEMO: los datos se guardan solo en este navegador (no hay servidor).']; }
}

// ───────────────────────── Modo EN LÍNEA (Supabase) ─────────────────────────
export class SupabaseBackend {
  modo = 'online';
  async init() {
    if (!window.supabase) throw new Error('No se cargó la biblioteca de Supabase.');
    this.sb = window.supabase.createClient(CONFIG_WEB.SUPABASE_URL, CONFIG_WEB.SUPABASE_ANON_KEY, { auth: { persistSession: true, autoRefreshToken: true } });
    this.outbox = await abrirIdb('jb_activos_web_cola', ['cola', 'fotos', 'kv']);
    const { data } = await this.sb.auth.getSession();
    this._ses = null;
    if (data.session) { try { await this._cargarPerfil(data.session.user); } catch { /* sin red: se reintenta */ } }
    window.addEventListener('online', () => this.vaciarCola());
    this._urls = new Map();
  }
  async _cargarPerfil(user) {
    const { data, error } = await this.sb.from('perfiles').select('*').eq('id', user.id).maybeSingle();
    if (error) throw error;
    if (!data) throw new Error('Su perfil aún no existe. Intente de nuevo.');
    this._ses = { id: data.id, usuario: data.usuario, nombre: data.nombre, rol: data.activo ? data.rol : 'PENDIENTE' };
    await idbPut(this.outbox, 'kv', { k: 'ses', v: this._ses });
  }
  async hayUsuarios() { return true; }
  sesion() { return this._ses; }
  async login(usuario, clave) {
    let r; try { r = await this.sb.auth.signInWithPassword({ email: emailDe(usuario), password: clave }); } catch (e) { throw new Error('No hay conexión con el servidor. Revise su internet.'); }
    const { data, error } = r;
    if (error) throw new Error(traducirError(error.message));
    await this._cargarPerfil(data.user);
    return this._ses;
  }
  async registrar(usuario, clave, nombre, rol) {
    usuario = usuario.toLowerCase().trim();
    if (!usuarioValido(usuario)) throw new Error('Usuario: 3 a 30 caracteres (letras minúsculas, números, punto, guion).');
    if (clave.length < 6) throw new Error('La contraseña debe tener al menos 6 caracteres.');
    // Cliente aparte para no cambiar la sesión actual (el administrador crea usuarios).
    const aux = window.supabase.createClient(CONFIG_WEB.SUPABASE_URL, CONFIG_WEB.SUPABASE_ANON_KEY, { auth: { persistSession: false, autoRefreshToken: false } });
    const { data, error } = await aux.auth.signUp({ email: emailDe(usuario), password: clave, options: { data: { nombre: nombre || usuario } } });
    if (error) throw new Error(traducirError(error.message));
    if (data.user && !data.session) throw new Error(AVISO_CONFIRM);
    if (this._ses && this._ses.rol === 'ADMIN' && rol && data.user) await this.actualizarPerfil(data.user.id, { rol });
    return data.user;
  }
  async logout() { await this.sb.auth.signOut(); this._ses = null; this._urls.clear(); }
  async perfiles() { const { data, error } = await this.sb.from('perfiles').select('id,usuario,nombre,rol,activo').order('usuario'); if (error) throw error; return data; }
  async actualizarPerfil(id, cambios) { const { error } = await this.sb.from('perfiles').update(cambios).eq('id', id); if (error) throw error; }
  async cambiarClave(clave) { const { error } = await this.sb.auth.updateUser({ password: clave }); if (error) throw error; }

  async todo(t) {
    const out = []; const paso = 1000;
    for (let desde = 0; ; desde += paso) {
      const { data, error } = await this.sb.from(t).select('*').range(desde, desde + paso - 1);
      if (error) throw error;
      out.push(...data);
      if (data.length < paso) break;
    }
    return out;
  }
  _esRed(e) { return !navigator.onLine || /fetch|network|Failed to fetch|Load failed/i.test(String(e && e.message)); }
  async guardar(t, fila) {
    fila.actualizado = ahora();
    try { const { error } = await this.sb.from(t).upsert(fila); if (error) throw error; }
    catch (e) { if (this._esRed(e)) { await this._encolar({ id: uuid(), op: 'guardar', t, fila }); return fila; } throw e; }
    return fila;
  }
  async guardarVarios(t, filas) {
    for (let i = 0; i < filas.length; i += 200) {
      const lote = filas.slice(i, i + 200).map((f) => ({ ...f, actualizado: ahora() }));
      const { error } = await this.sb.from(t).upsert(lote);
      if (error) throw error;
    }
  }
  async borrar(t, id) {
    try { const { error } = await this.sb.from(t).delete().eq('id', id); if (error) throw error; }
    catch (e) { if (this._esRed(e)) { await this._encolar({ id: uuid(), op: 'borrar', t, rid: id }); return; } throw e; }
  }
  async getKv(k) { const { data, error } = await this.sb.from('config').select('valor').eq('clave', k).maybeSingle(); if (error) throw error; return data ? data.valor : null; }
  async setKv(k, v) { const { error } = await this.sb.from('config').upsert({ clave: k, valor: v }); if (error) throw error; }
  async getConfig() { const { data, error } = await this.sb.from('config').select('valor').eq('clave', 'general').maybeSingle(); if (error) throw error; return data ? data.valor : {}; }
  async setConfig(c) { const { error } = await this.sb.from('config').upsert({ clave: 'general', valor: c }); if (error) throw error; }
  async subirFoto(ruta, blob) {
    try { const { error } = await this.sb.storage.from('fotos').upload(ruta, blob, { upsert: true, contentType: blob.type || 'image/jpeg' }); if (error) throw error; }
    catch (e) { if (this._esRed(e)) { await idbPut(this.outbox, 'fotos', { k: ruta, blob }); await this._encolar({ id: uuid(), op: 'foto', ruta }); return; } throw e; }
  }
  async urlFoto(ruta) {
    if (!ruta) return null;
    const loc = await idbGet(this.outbox, 'fotos', ruta); if (loc) return URL.createObjectURL(loc.blob);
    const c = this._urls.get(ruta); if (c && c.hasta > Date.now()) return c.url;
    const { data, error } = await this.sb.storage.from('fotos').createSignedUrl(ruta, 3600);
    if (error) return null;
    this._urls.set(ruta, { url: data.signedUrl, hasta: Date.now() + 3000 * 1000 }); return data.signedUrl;
  }
  async blobFoto(ruta) {
    const loc = await idbGet(this.outbox, 'fotos', ruta); if (loc) return loc.blob;
    const { data, error } = await this.sb.storage.from('fotos').download(ruta); return error ? null : data;
  }
  // Cola de cambios hechos sin conexión (fichas, fotos). Se envía sola al volver la señal.
  async _encolar(op) { await idbPut(this.outbox, 'cola', op); this._n = (await idbTodo(this.outbox, 'cola')).length; window.dispatchEvent(new Event('cola')); }
  pendientes() { return this._n || 0; }
  async vaciarCola() {
    const ops = (await idbTodo(this.outbox, 'cola'));
    for (const o of ops) {
      try {
        if (o.op === 'guardar') { const { error } = await this.sb.from(o.t).upsert(o.fila); if (error) throw error; }
        else if (o.op === 'borrar') { const { error } = await this.sb.from(o.t).delete().eq('id', o.rid); if (error) throw error; }
        else if (o.op === 'foto') {
          const f = await idbGet(this.outbox, 'fotos', o.ruta);
          if (f) { const { error } = await this.sb.storage.from('fotos').upload(o.ruta, f.blob, { upsert: true, contentType: f.blob.type || 'image/jpeg' }); if (error) throw error; await idbDel(this.outbox, 'fotos', o.ruta); }
        }
        await idbDel(this.outbox, 'cola', o.id);
      } catch (e) { if (this._esRed(e)) break; await idbDel(this.outbox, 'cola', o.id); }
    }
    this._n = (await idbTodo(this.outbox, 'cola')).length; window.dispatchEvent(new Event('cola'));
  }
  async diagnostico() {
    const r = [];
    for (const t of [...TABLAS, 'perfiles', 'config']) {
      const { error } = await this.sb.from(t).select('*', { count: 'exact', head: true });
      r.push(`${error ? '✗' : '✓'} tabla ${t}${error ? ' → ' + error.message : ''}`);
    }
    const { error } = await this.sb.storage.from('fotos').list('', { limit: 1 });
    r.push(`${error ? '✗' : '✓'} almacenamiento «fotos»${error ? ' → ' + error.message : ''}`);
    return r;
  }
}

export async function crearBackend() {
  const ok = CONFIG_WEB.SUPABASE_URL && CONFIG_WEB.SUPABASE_ANON_KEY && window.supabase;
  const b = ok ? new SupabaseBackend() : new LocalBackend();
  await b.init();
  if (b.modo === 'online') { b._n = (await idbTodo(b.outbox, 'cola')).length; }
  return b;
}
