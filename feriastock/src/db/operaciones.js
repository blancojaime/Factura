// Toda escritura: primero se guarda en el celular (y se descuenta el stock local),
// y en la MISMA transacción se pone en la cola para enviarla cuando haya señal.
import { v4 as uuid } from 'uuid'
import { db } from './local'
import { encolar, pedirSync } from '../sync/engine'
import { hoy, ahora, r2 } from '../utils/format'
import { extensionDe } from '../utils/imagen'

const TABLAS_TX = () => [db.ventas, db.detalle_ventas, db.stock, db.fiados, db.abonos, db.gastos, db.cierres,
  db.traspasos, db.traspaso_items, db.solicitudes, db.productos, db.costos, db.variantes, db.almacenes,
  db.usuarios, db.fotos, db.sync_queue]
const tx = (fn) => db.transaction('rw', TABLAS_TX(), fn).then((r) => { pedirSync(); return r })

export async function moverStockLocal(negocio_id, almacen_id, variante_id, delta) {
  const fila = await db.stock.get([almacen_id, variante_id])
  if (fila) await db.stock.put({ ...fila, cantidad: r2(fila.cantidad + delta) })
  else await db.stock.put({ almacen_id, variante_id, negocio_id, cantidad: r2(delta) })
}

async function guardarFoto(blob, negocio_id, carpeta) {
  const path = `${negocio_id}/${carpeta}/${uuid()}.${extensionDe(blob)}`
  await db.fotos.put({ path, blob })
  await encolar('storage', { path }, 'upload')
  return path
}

// ---------------- VENTAS ----------------
export function registrarVenta({ perfil, lineas, metodo, cliente }) {
  const total = r2(lineas.reduce((a, l) => a + r2(l.cantidad * l.precio), 0))
  const venta = {
    id: uuid(), negocio_id: perfil.negocio_id, almacen_id: perfil.almacen_id, vendedor_id: perfil.id,
    fecha: hoy(), metodo_pago: metodo, total, estado: 'activa', creado_en: ahora(),
  }
  return tx(async () => {
    await db.ventas.add(venta); await encolar('ventas', venta)
    for (const l of lineas) {
      const d = {
        id: uuid(), venta_id: venta.id, negocio_id: perfil.negocio_id, variante_id: l.variante_id,
        cantidad: l.cantidad, precio_unitario: l.precio, subtotal: r2(l.cantidad * l.precio), autorizado_pin: !!l.autorizado,
      }
      await db.detalle_ventas.add(d); await encolar('detalle_ventas', d)
      await moverStockLocal(perfil.negocio_id, perfil.almacen_id, l.variante_id, -l.cantidad)
    }
    if (metodo === 'fiado') {
      const f = {
        id: uuid(), negocio_id: perfil.negocio_id, venta_id: venta.id, almacen_id: perfil.almacen_id, vendedor_id: perfil.id,
        cliente_nombre: cliente.nombre.trim(), cliente_celular: cliente.celular.trim(), monto_total: total,
      }
      await encolar('fiados', f)
      await db.fiados.add({ ...f, saldo: total, estado: 'pendiente', creado_en: venta.creado_en })
    }
    return venta
  })
}

export function registrarAbono({ perfil, fiado, monto, metodo }) {
  const a = {
    id: uuid(), fiado_id: fiado.id, negocio_id: perfil.negocio_id, almacen_id: fiado.almacen_id,
    monto: r2(monto), metodo, creado_por: perfil.id, fecha: hoy(), creado_en: ahora(),
  }
  return tx(async () => {
    await db.abonos.add(a); await encolar('abonos', a)
    const saldo = Math.max(r2(fiado.saldo - a.monto), 0)
    await db.fiados.update(fiado.id, { saldo, estado: saldo <= 0 ? 'pagado' : 'pendiente' })
  })
}

export function solicitarAnulacion({ perfil, venta, motivo }) {
  const s = { id: uuid(), negocio_id: perfil.negocio_id, venta_id: venta.id, solicitado_por: perfil.id, motivo: motivo.trim(), estado: 'pendiente', creado_en: ahora() }
  return tx(async () => { await db.solicitudes.add(s); await encolar('solicitudes_anulacion', s) })
}

// ---------------- GASTOS ----------------
export function registrarGasto({ perfil, concepto, monto, foto }) {
  return tx(async () => {
    const foto_path = foto ? await guardarFoto(foto, perfil.negocio_id, 'recibos') : null
    const g = {
      id: uuid(), negocio_id: perfil.negocio_id, almacen_id: perfil.almacen_id, vendedor_id: perfil.id,
      fecha: hoy(), concepto: concepto.trim(), monto: r2(monto), foto_path, creado_en: ahora(),
    }
    await db.gastos.add(g); await encolar('gastos', g)
    return g
  })
}

// ---------------- CIERRE ----------------
export function registrarCierre({ perfil, datos }) {
  const c = {
    id: uuid(), negocio_id: perfil.negocio_id, almacen_id: perfil.almacen_id, vendedor_id: perfil.id, fecha: hoy(),
    ventas_efectivo: r2(datos.ventas_efectivo), ventas_qr: r2(datos.ventas_qr), ventas_fiado: r2(datos.ventas_fiado),
    gastos_total: r2(datos.gastos_total), efectivo_esperado: r2(datos.efectivo_esperado),
    efectivo_entregado: r2(datos.efectivo_entregado), nota: datos.nota || null, estado: 'pendiente', creado_en: ahora(),
  }
  return tx(async () => {
    await db.cierres.add({ ...c, diferencia: r2(c.efectivo_entregado - c.efectivo_esperado) })
    await encolar('cierres', c)
    return c
  })
}

// ---------------- MERCADERÍA (dueño) ----------------
export async function depositoId() {
  return (await db.almacenes.toArray()).find((a) => a.tipo === 'deposito')?.id
}

export function ajusteStock({ perfil, almacen_id, variante_id, delta, motivo = 'ingreso' }) {
  return tx(async () => {
    await encolar(null, { p_id: uuid(), p_almacen: almacen_id, p_variante: variante_id, p_delta: delta, p_motivo: motivo }, 'rpc', { fn: 'fs_ajustar_stock' })
    await moverStockLocal(perfil.negocio_id, almacen_id, variante_id, delta)
  })
}

export function crearProducto({ perfil, datos, costo, variantes, foto }) {
  return tx(async () => {
    const dep = await depositoId()
    const foto_path = foto ? await guardarFoto(foto, perfil.negocio_id, 'productos') : null
    const p = {
      id: uuid(), negocio_id: perfil.negocio_id, nombre: datos.nombre.trim(), categoria: datos.categoria, estado: datos.estado,
      unidad: datos.categoria === 'telas' ? 'metro' : 'par', precio_venta: r2(datos.precio_venta), precio_minimo: r2(datos.precio_minimo),
      stock_minimo: datos.stock_minimo, foto_path, activo: true,
    }
    await db.productos.add({ ...p, creado_en: ahora(), actualizado_en: ahora() }); await encolar('productos', p, 'upsert')
    await db.costos.put({ producto_id: p.id, negocio_id: p.negocio_id, costo_unitario: r2(costo) })
    await encolar('productos_costos', { producto_id: p.id, negocio_id: p.negocio_id, costo_unitario: r2(costo) }, 'upsert', { onConflict: 'producto_id' })
    for (const v of variantes) {
      const fila = { id: uuid(), negocio_id: p.negocio_id, producto_id: p.id, tipo: v.tipo, etiqueta: v.etiqueta }
      await db.variantes.add({ ...fila, creado_en: ahora() }); await encolar('variantes', fila)
      if (v.cantidad > 0) {
        await encolar(null, { p_id: uuid(), p_almacen: dep, p_variante: fila.id, p_delta: v.cantidad, p_motivo: 'ingreso inicial' }, 'rpc', { fn: 'fs_ajustar_stock' })
        await moverStockLocal(p.negocio_id, dep, fila.id, v.cantidad)
      }
    }
    return p
  })
}

export function actualizarProducto({ perfil, id, datos, costo, foto }) {
  return tx(async () => {
    const valores = {
      nombre: datos.nombre.trim(), categoria: datos.categoria, estado: datos.estado, precio_venta: r2(datos.precio_venta),
      precio_minimo: r2(datos.precio_minimo), stock_minimo: datos.stock_minimo,
    }
    if (foto) valores.foto_path = await guardarFoto(foto, perfil.negocio_id, 'productos')
    await db.productos.update(id, valores)
    await encolar('productos', { match: { id }, valores }, 'update')
    await db.costos.put({ producto_id: id, negocio_id: perfil.negocio_id, costo_unitario: r2(costo) })
    await encolar('productos_costos', { producto_id: id, negocio_id: perfil.negocio_id, costo_unitario: r2(costo) }, 'upsert', { onConflict: 'producto_id' })
  })
}

export function archivarProducto({ id, activo }) {
  return tx(async () => { await db.productos.update(id, { activo }); await encolar('productos', { match: { id }, valores: { activo } }, 'update') })
}

export function agregarVariante({ perfil, producto_id, tipo, etiqueta, cantidad }) {
  return tx(async () => {
    const dep = await depositoId()
    const fila = { id: uuid(), negocio_id: perfil.negocio_id, producto_id, tipo, etiqueta }
    await db.variantes.add({ ...fila, creado_en: ahora() }); await encolar('variantes', fila)
    if (cantidad > 0) {
      await encolar(null, { p_id: uuid(), p_almacen: dep, p_variante: fila.id, p_delta: cantidad, p_motivo: 'ingreso' }, 'rpc', { fn: 'fs_ajustar_stock' })
      await moverStockLocal(perfil.negocio_id, dep, fila.id, cantidad)
    }
  })
}

// ---------------- TRASPASOS (dueño) ----------------
export function crearTraspaso({ perfil, destino_id, items, nota }) {
  return tx(async () => {
    const dep = await depositoId()
    const t = { id: uuid(), negocio_id: perfil.negocio_id, origen_id: dep, destino_id, creado_por: perfil.id, fecha: hoy(), nota: nota || null, creado_en: ahora() }
    await db.traspasos.add(t); await encolar('traspasos', t)
    for (const it of items) {
      const fila = { id: uuid(), traspaso_id: t.id, negocio_id: t.negocio_id, variante_id: it.variante_id, cantidad: it.cantidad }
      await db.traspaso_items.add(fila); await encolar('traspaso_items', fila)
      await moverStockLocal(t.negocio_id, dep, it.variante_id, -it.cantidad)
      await moverStockLocal(t.negocio_id, destino_id, it.variante_id, it.cantidad)
    }
    return t
  })
}

// ---------------- EQUIPO (dueño) ----------------
export function crearPuesto({ perfil, nombre }) {
  return tx(async () => {
    const a = { id: uuid(), negocio_id: perfil.negocio_id, nombre: nombre.trim(), tipo: 'puesto' }
    await db.almacenes.add({ ...a, activo: true }); await encolar('almacenes', a); return a
  })
}
export function actualizarUsuario({ id, valores }) {
  return tx(async () => { await db.usuarios.update(id, valores); await encolar('usuarios', { match: { id }, valores }, 'update') })
}
