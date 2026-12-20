import { db, meta, ponerMeta } from '../db/local'
import { supabase } from '../lib/supabase'
import { diasAtras } from '../utils/format'

// ---------- estado observable (para la barra superior) ----------
let sincronizando = false
const oyentes = new Set()
const avisar = () => oyentes.forEach((f) => f())
export const suscribir = (f) => { oyentes.add(f); return () => oyentes.delete(f) }
export const estaSincronizando = () => sincronizando

const sinRed = () => typeof navigator !== 'undefined' && navigator.onLine === false

// ---------- cola ----------
// op: insert (ignora duplicados) · upsert (crea o actualiza) · update · rpc · upload (foto)
export function encolar(tabla, payload, op = 'insert', extra = {}) {
  return db.sync_queue.add({ tabla, op, payload, estado: 'pendiente', intentos: 0, creado_en: Date.now(), ...extra })
}

let temporizador = null
export function pedirSync() {
  clearTimeout(temporizador)
  temporizador = setTimeout(() => { if (!sinRed()) sincronizar().catch(() => {}) }, 400)
}

export async function ejecutarItem(sb, it) {
  const { op, tabla, payload } = it
  if (op === 'insert') return sb.from(tabla).upsert(payload, { onConflict: it.onConflict || 'id', ignoreDuplicates: true })
  if (op === 'upsert') return sb.from(tabla).upsert(payload, { onConflict: it.onConflict || 'id' })
  if (op === 'update') {
    let q = sb.from(tabla).update(payload.valores)
    for (const [k, v] of Object.entries(payload.match)) q = q.eq(k, v)
    return q
  }
  if (op === 'rpc') return sb.rpc(it.fn, payload)
  if (op === 'upload') {
    const f = await db.fotos.get(payload.path)
    if (!f) return { error: null }
    const r = await sb.storage.from('fotos').upload(payload.path, f.blob, { contentType: f.blob.type, upsert: false })
    // si ya estaba subida (reintento), lo damos por bueno
    if (r.error && /already exists|Duplicate/i.test(r.error.message || '')) return { error: null }
    return r
  }
  return { error: { message: 'Operación desconocida: ' + op } }
}

// ¿Falló por falta de señal/sesión (se reintenta) o por una regla (se marca con problema)?
export function esTransitorio(res) {
  const e = res?.error
  if (!e) return false
  if (sinRed()) return true
  if (res.status === 401 || res.status === 0 || res.status >= 500) return true
  if (e.code === 'PGRST301' || /jwt/i.test(e.message || '')) return true
  if (!e.code && /fetch|network|load failed|timeout|abort/i.test(String(e.message || e))) return true
  return false
}

const msg = (e) => String(e?.message || e || 'Error')

export function sincronizar(sb = supabase, { traer = true } = {}) {
  if (corriendo) return corriendo
  if (sinRed()) return Promise.resolve({ ok: false, motivo: 'sin-red' })   // sin señal: ni se toma el candado
  corriendo = (async () => {
    sincronizando = true; avisar()
    try {
      for (;;) {
        const it = await db.sync_queue.where('estado').equals('pendiente').first()
        if (!it) break
        let res
        try { res = await ejecutarItem(sb, it) } catch (e) { res = { error: { message: msg(e) }, status: 0 } }
        if (!res.error) { await db.sync_queue.delete(it.seq); continue }
        if (esTransitorio(res)) {
          await db.sync_queue.update(it.seq, { intentos: it.intentos + 1, error: msg(res.error) })
          return { ok: false, motivo: 'red' }
        }
        await db.sync_queue.update(it.seq, { estado: 'fallido', error: msg(res.error) })
      }
      if (traer) await traerDatos(sb)
      await ponerMeta('ultima_sync', Date.now())
      return { ok: true }
    } catch (e) {
      return { ok: false, motivo: msg(e) }
    } finally {
      sincronizando = false; corriendo = null; avisar()
    }
  })()
  return corriendo
}
let corriendo = null

// ---------- descarga ----------
async function traerTodo(hacer) {
  const filas = []
  for (let d = 0; ; d += 1000) {
    const { data, error } = await hacer().range(d, d + 999)
    if (error) throw error
    filas.push(...data)
    if (data.length < 1000) break
  }
  return filas
}
const trozos = (arr, n) => Array.from({ length: Math.ceil(arr.length / n) }, (_, i) => arr.slice(i * n, i * n + n))

async function reemplazar(tabla, filas) {
  await db.transaction('rw', db[tabla], async () => { await db[tabla].clear(); await db[tabla].bulkPut(filas) })
}

export async function traerDatos(sb = supabase) {
  const perfil = await meta('perfil')
  if (!perfil) return
  if (await db.sync_queue.where('estado').equals('pendiente').count()) return  // primero se envía lo local
  const dueno = perfil.rol === 'dueno'
  const d30 = diasAtras(30), d90 = diasAtras(90)

  // catálogo: se reemplaza completo
  const cat = [
    ['almacenes', () => sb.from('almacenes').select('*').order('id')],
    ['usuarios', () => sb.from('usuarios').select('*').order('id')],
    ['productos', () => sb.from('productos').select('*').order('id')],
    ['variantes', () => sb.from('variantes').select('*').order('id')],
    ['stock', () => sb.from('stock').select('*').order('almacen_id').order('variante_id')],
  ]
  if (dueno) cat.push(['costos', () => sb.from('productos_costos').select('*').order('producto_id')])
  const bajados = {}
  for (const [t, q] of cat) bajados[t] = await traerTodo(q)
  for (const [t, filas] of Object.entries(bajados)) await reemplazar(t, filas)

  // movimientos: se mezclan (nunca se borra lo que aún no subió)
  const mov = [
    ['ventas', () => sb.from('ventas').select('*').gte('fecha', d30).order('id')],
    ['fiados', () => sb.from('fiados').select('*').order('id')],
    ['abonos', () => sb.from('abonos').select('*').gte('fecha', d90).order('id')],
    ['gastos', () => sb.from('gastos').select('*').gte('fecha', d30).order('id')],
    ['cierres', () => sb.from('cierres').select('*').gte('fecha', d30).order('id')],
    ['traspasos', () => sb.from('traspasos').select('*').gte('fecha', d30).order('id')],
    ['solicitudes', () => sb.from('solicitudes_anulacion').select('*').order('id')],
  ]
  const movs = {}
  for (const [t, q] of mov) movs[t] = await traerTodo(q)
  for (const [t, filas] of Object.entries(movs)) await db[t].bulkPut(filas)

  for (const [tabla, col, ids] of [
    ['detalle_ventas', 'venta_id', movs.ventas.map((v) => v.id)],
    ['traspaso_items', 'traspaso_id', movs.traspasos.map((v) => v.id)],
  ]) {
    for (const grupo of trozos(ids, 100)) {
      const { data, error } = await sb.from(tabla).select('*').in(col, grupo)
      if (error) throw error
      await db[tabla].bulkPut(data)
    }
  }

  // clave del dueño para validar el precio mínimo sin internet
  const { data: ver } = await sb.rpc('fs_obtener_verificador')
  if (ver?.[0]) await ponerMeta('verificador', ver[0] && { salt: ver[0].salt, hash: ver[0].hash, iter: ver[0].iter })

  await cachearFotos(sb, bajados.productos)
}

export async function cachearFotos(sb, productos, max = 40) {
  let n = 0
  for (const p of productos) {
    if (!p.foto_path || (await db.fotos.get(p.foto_path))) continue
    if (n++ >= max) break
    const { data } = await sb.storage.from('fotos').download(p.foto_path)
    if (data) await db.fotos.put({ path: p.foto_path, blob: data })
  }
}

// ---------- arranque automático ----------
let iniciado = false
export function iniciarSync() {
  if (iniciado || typeof window === 'undefined') return
  iniciado = true
  window.addEventListener('online', () => { sincronizar().catch(() => {}); avisar() })
  window.addEventListener('offline', avisar)
  setInterval(() => { if (!sinRed()) sincronizar().catch(() => {}) }, 60000)
  sincronizar().catch(() => {})
}
