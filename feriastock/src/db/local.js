import Dexie from 'dexie'

// Base de datos local del celular (IndexedDB). Todo se lee de aquí: la app funciona sin internet.
export const db = new Dexie('feriastock')

db.version(1).stores({
  meta: 'k',                                   // perfil, verificador de clave, última sincronización
  almacenes: 'id',
  usuarios: 'id',
  productos: 'id, categoria',
  costos: 'producto_id',                       // solo dueño
  variantes: 'id, producto_id',
  stock: '[almacen_id+variante_id], almacen_id, variante_id',
  ventas: 'id, fecha, vendedor_id',
  detalle_ventas: 'id, venta_id',
  fiados: 'id, estado',
  abonos: 'id, fiado_id, fecha',
  gastos: 'id, fecha',
  cierres: 'id, fecha',
  traspasos: 'id, fecha',
  traspaso_items: 'id, traspaso_id',
  solicitudes: 'id, venta_id',
  fotos: 'path',                               // fotos comprimidas guardadas en el celular
  sync_queue: '++seq, estado',                 // cola de envío en orden cronológico
})

export const limpiarTodo = () => Promise.all(db.tables.map((t) => t.clear()))

export async function meta(k) { return (await db.meta.get(k))?.v }
export const ponerMeta = (k, v) => db.meta.put({ k, v })
