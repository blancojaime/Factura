// Cálculos a partir de lo guardado en el celular (funcionan sin internet).
import { db } from './local'
import { r2 } from '../utils/format'

// Totales del día de un vendedor/puesto -> datos listos para el cierre y su PDF
export async function totalesDelDia({ vendedor_id, almacen_id, fecha }) {
  const ventas = (await db.ventas.where('fecha').equals(fecha).toArray())
    .filter((v) => v.vendedor_id === vendedor_id && v.estado === 'activa')
  const suma = (m) => r2(ventas.filter((v) => v.metodo_pago === m).reduce((a, v) => a + v.total, 0))
  const gastos = (await db.gastos.where('fecha').equals(fecha).toArray()).filter((g) => g.vendedor_id === vendedor_id)
  const abonos_efectivo = r2((await db.abonos.where('fecha').equals(fecha).toArray())
    .filter((a) => a.creado_por === vendedor_id && a.metodo === 'efectivo').reduce((s, a) => s + a.monto, 0))
  const gastos_total = r2(gastos.reduce((a, g) => a + g.monto, 0))
  const ventas_efectivo = suma('efectivo')
  return {
    ventas, gastos, gastos_total, abonos_efectivo, ventas_efectivo,
    ventas_qr: suma('qr'), ventas_fiado: suma('fiado'),
    efectivo_esperado: r2(ventas_efectivo + abonos_efectivo - gastos_total),
  }
}

// Datos para el PDF de un cierre ya guardado
export async function datosPdfCierre(cierre, negocioNombre) {
  const [alm, usr] = await Promise.all([db.almacenes.get(cierre.almacen_id), db.usuarios.get(cierre.vendedor_id)])
  const gastos = (await db.gastos.where('fecha').equals(cierre.fecha).toArray()).filter((g) => g.vendedor_id === cierre.vendedor_id)
  const abonos_efectivo = r2((await db.abonos.where('fecha').equals(cierre.fecha).toArray())
    .filter((a) => a.creado_por === cierre.vendedor_id && a.metodo === 'efectivo').reduce((s, a) => s + a.monto, 0))
  return {
    negocio: negocioNombre, puesto: alm?.nombre || 'Puesto', vendedor: usr?.nombre || 'Vendedor', fecha: cierre.fecha,
    ventas_efectivo: cierre.ventas_efectivo, ventas_qr: cierre.ventas_qr, ventas_fiado: cierre.ventas_fiado,
    abonos_efectivo, gastos: gastos.map((g) => ({ concepto: g.concepto, monto: g.monto })), gastos_total: cierre.gastos_total,
    efectivo_esperado: cierre.efectivo_esperado, efectivo_entregado: cierre.efectivo_entregado,
  }
}

// Datos para la nota de traspaso
export async function datosPdfTraspaso(t, negocioNombre) {
  const items = await db.traspaso_items.where('traspaso_id').equals(t.id).toArray()
  const filas = []
  for (const it of items) {
    const v = await db.variantes.get(it.variante_id)
    const p = v && (await db.productos.get(v.producto_id))
    filas.push({
      producto: p?.nombre || 'Producto', unidad: p?.unidad || 'par', cantidad: it.cantidad,
      detalle: v ? (v.tipo === 'talla' ? `Talla ${v.etiqueta}` : v.etiqueta) : '',
    })
  }
  const [o, d, u] = await Promise.all([db.almacenes.get(t.origen_id), db.almacenes.get(t.destino_id), db.usuarios.get(t.creado_por)])
  return { negocio: negocioNombre, origen: o?.nombre || 'Depósito', destino: d?.nombre || 'Puesto', fecha: t.fecha, responsable: u?.nombre || 'Dueño', nota: t.nota, items: filas }
}

// Lo que hay en un lugar (para "qué quedó en el puesto")
export async function existenciasDe(almacen_id) {
  const stock = (await db.stock.where('almacen_id').equals(almacen_id).toArray()).filter((s) => s.cantidad > 0)
  const filas = []
  for (const s of stock) {
    const v = await db.variantes.get(s.variante_id)
    const p = v && (await db.productos.get(v.producto_id))
    if (p) filas.push({ variante: v, producto: p, cantidad: s.cantidad })
  }
  return filas.sort((a, b) => a.producto.nombre.localeCompare(b.producto.nombre, 'es'))
}
