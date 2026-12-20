import 'fake-indexeddb/auto'
import { describe, it, expect, beforeEach } from 'vitest'
import { db, limpiarTodo, ponerMeta } from '../db/local'
import { sincronizar, esTransitorio } from '../sync/engine'
import { registrarVenta, registrarGasto, crearTraspaso, registrarAbono, crearProducto, registrarCierre } from '../db/operaciones'

const perfil = { id: 'u-vend', negocio_id: 'n1', almacen_id: 'puesto1', rol: 'vendedor' }
const dueno = { id: 'u-dueno', negocio_id: 'n1', almacen_id: 'dep', rol: 'dueno' }

// Supabase falso: guarda lo recibido y puede simular fallos
function falso({ falla = () => null } = {}) {
  const recibidos = []
  const respuesta = (tabla, op, payload) => {
    const e = falla(tabla, op, payload)
    if (e) return Promise.resolve(e)
    recibidos.push({ tabla, op, payload }); return Promise.resolve({ error: null })
  }
  const consulta = (data = []) => {
    const q = { select: () => q, order: () => q, gte: () => q, in: () => q, range: () => Promise.resolve({ data, error: null }) }
    return q
  }
  return {
    recibidos,
    from: (tabla) => ({
      upsert: (payload, o) => respuesta(tabla, o?.ignoreDuplicates ? 'insert' : 'upsert', payload),
      update: (valores) => ({ eq: () => respuesta(tabla, 'update', valores) }),
      select: () => consulta([]),
    }),
    rpc: (fn, args) => (fn === 'fs_obtener_verificador' ? Promise.resolve({ data: [], error: null }) : respuesta(fn, 'rpc', args)),
    storage: { from: () => ({ upload: (path) => respuesta('storage', 'upload', { path }), download: () => Promise.resolve({ data: null }) }) },
  }
}

beforeEach(async () => {
  await limpiarTodo()
  await db.stock.bulkPut([{ almacen_id: 'puesto1', variante_id: 'v38', negocio_id: 'n1', cantidad: 5 },
    { almacen_id: 'puesto1', variante_id: 'rollo1', negocio_id: 'n1', cantidad: 30 },
    { almacen_id: 'dep', variante_id: 'v38', negocio_id: 'n1', cantidad: 10 }])
  await db.almacenes.bulkPut([{ id: 'dep', tipo: 'deposito' }, { id: 'puesto1', tipo: 'puesto' }])
  await ponerMeta('perfil', perfil)
})

describe('venta offline', () => {
  it('descuenta stock local, encola en orden y sube sin duplicar', async () => {
    const v = await registrarVenta({ perfil, metodo: 'efectivo', lineas: [{ variante_id: 'v38', cantidad: 2, precio: 150 }] })
    expect(v.total).toBe(300)
    expect((await db.stock.get(['puesto1', 'v38'])).cantidad).toBe(3)
    const cola = await db.sync_queue.orderBy('seq').toArray()
    expect(cola.map((c) => c.tabla)).toEqual(['ventas', 'detalle_ventas'])

    const sb = falso()
    const r = await sincronizar(sb, { traer: false })
    expect(r.ok).toBe(true)
    expect(sb.recibidos.map((x) => x.tabla)).toEqual(['ventas', 'detalle_ventas'])
    expect(sb.recibidos[0].op).toBe('insert')           // ignora duplicados (ON CONFLICT DO NOTHING)
    expect(await db.sync_queue.count()).toBe(0)
  })

  it('telas con metros decimales (2,5 m)', async () => {
    await registrarVenta({ perfil, metodo: 'qr', lineas: [{ variante_id: 'rollo1', cantidad: 2.5, precio: 30 }] })
    expect((await db.stock.get(['puesto1', 'rollo1'])).cantidad).toBe(27.5)
    expect((await db.ventas.toArray())[0].total).toBe(75)
  })

  it('fiado crea la deuda con el saldo completo y el abono la reduce', async () => {
    await registrarVenta({ perfil, metodo: 'fiado', cliente: { nombre: 'Juana', celular: '71234567' }, lineas: [{ variante_id: 'v38', cantidad: 1, precio: 200 }] })
    const f = (await db.fiados.toArray())[0]
    expect(f.saldo).toBe(200)
    await registrarAbono({ perfil, fiado: f, monto: 50, metodo: 'efectivo' })
    expect((await db.fiados.get(f.id)).saldo).toBe(150)
    await registrarAbono({ perfil, fiado: await db.fiados.get(f.id), monto: 150, metodo: 'qr' })
    expect((await db.fiados.get(f.id)).estado).toBe('pagado')
  })
})

describe('cola de sincronización', () => {
  it('sin señal se detiene y conserva todo; al volver sube en orden', async () => {
    await registrarVenta({ perfil, metodo: 'efectivo', lineas: [{ variante_id: 'v38', cantidad: 1, precio: 100 }] })
    await registrarGasto({ perfil, concepto: 'Almuerzo', monto: 20 })
    const caido = falso({ falla: () => ({ error: { message: 'TypeError: Failed to fetch' }, status: 0 }) })
    const r1 = await sincronizar(caido, { traer: false })
    expect(r1.ok).toBe(false)
    expect(await db.sync_queue.where('estado').equals('pendiente').count()).toBe(3)

    const sb = falso()
    await sincronizar(sb, { traer: false })
    expect(sb.recibidos.map((x) => x.tabla)).toEqual(['ventas', 'detalle_ventas', 'gastos'])
    expect(await db.sync_queue.count()).toBe(0)
  })

  it('un error de regla (RLS) marca el registro con problema y sigue con los demás', async () => {
    await registrarGasto({ perfil, concepto: 'Mal', monto: 10 })
    await registrarGasto({ perfil, concepto: 'Bien', monto: 20 })
    const sb = falso({ falla: (t, o, p) => (p.concepto === 'Mal' ? { error: { code: '42501', message: 'RLS' }, status: 403 } : null) })
    await sincronizar(sb, { traer: false })
    expect(sb.recibidos.map((x) => x.payload.concepto)).toEqual(['Bien'])
    const fallidos = await db.sync_queue.where('estado').equals('fallido').toArray()
    expect(fallidos).toHaveLength(1)
  })

  it('clasifica errores', () => {
    expect(esTransitorio({ error: { message: 'Failed to fetch' }, status: 0 })).toBe(true)
    expect(esTransitorio({ error: { code: '42501', message: 'x' }, status: 403 })).toBe(false)
    expect(esTransitorio({ error: { code: 'PGRST301', message: 'JWT expired' }, status: 401 })).toBe(true)
    expect(esTransitorio({ error: null })).toBe(false)
  })

  it('un intento sin señal no deja trabada la sincronización posterior', async () => {
    await registrarGasto({ perfil, concepto: 'A', monto: 1 })
    Object.defineProperty(globalThis, 'navigator', { value: { onLine: false }, configurable: true })
    const r = await sincronizar(falso(), { traer: false })
    expect(r.motivo).toBe('sin-red')
    Object.defineProperty(globalThis, 'navigator', { value: { onLine: true }, configurable: true })
    const sb = falso()
    expect((await sincronizar(sb, { traer: false })).ok).toBe(true)
    expect(sb.recibidos).toHaveLength(1)
  })

  it('no se pisa a sí misma si se llama dos veces a la vez', async () => {
    await registrarGasto({ perfil, concepto: 'A', monto: 1 })
    const sb = falso()
    await Promise.all([sincronizar(sb, { traer: false }), sincronizar(sb, { traer: false })])
    expect(sb.recibidos).toHaveLength(1)
  })
})

describe('dueño', () => {
  it('traspaso mueve stock local y encola cabecera + renglones', async () => {
    await ponerMeta('perfil', dueno)
    await crearTraspaso({ perfil: dueno, destino_id: 'puesto1', items: [{ variante_id: 'v38', cantidad: 4 }], nota: 'x' })
    expect((await db.stock.get(['dep', 'v38'])).cantidad).toBe(6)
    expect((await db.stock.get(['puesto1', 'v38'])).cantidad).toBe(9)
    expect((await db.sync_queue.toArray()).map((c) => c.tabla)).toEqual(['traspasos', 'traspaso_items'])
  })

  it('producto nuevo con tallas: producto → costo → variantes → ajustes de stock', async () => {
    await ponerMeta('perfil', dueno)
    await crearProducto({
      perfil: dueno, costo: 90,
      datos: { nombre: 'Zapatilla', categoria: 'calzado_nuevo', estado: 'nuevo', precio_venta: 200, precio_minimo: 150, stock_minimo: 3 },
      variantes: [{ tipo: 'talla', etiqueta: '38', cantidad: 4 }, { tipo: 'talla', etiqueta: '39', cantidad: 0 }],
    })
    const cola = await db.sync_queue.orderBy('seq').toArray()
    expect(cola.map((c) => c.tabla ?? c.fn)).toEqual(['productos', 'productos_costos', 'variantes', 'fs_ajustar_stock', 'variantes'])
    const sb = falso(); await sincronizar(sb, { traer: false })
    expect(sb.recibidos).toHaveLength(5)
  })

  it('cierre guarda la diferencia', async () => {
    await registrarCierre({ perfil, datos: { ventas_efectivo: 100, ventas_qr: 0, ventas_fiado: 0, gastos_total: 20, efectivo_esperado: 80, efectivo_entregado: 70 } })
    expect((await db.cierres.toArray())[0].diferencia).toBe(-10)
  })
})
