import { useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import { Plus, Search, Package } from 'lucide-react'
import { db } from '../../db/local'
import { useLive } from '../../hooks/estado'
import { Pantalla, FotoProducto, Chips, Vacio } from '../../components/ui'
import { bs, fmtCant } from '../../utils/format'

const CATS = [{ v: 'todas', t: 'Todo' }, { v: 'calzado_nuevo', t: 'Calzado nuevo' }, { v: 'calzado_2da', t: '2da mano' }, { v: 'telas', t: 'Telas' }]
export const NOMBRE_CAT = { calzado_nuevo: 'Calzado nuevo', calzado_2da: 'Calzado 2da mano', telas: 'Telas' }

export default function Mercaderia() {
  const [cat, setCat] = useState('todas'), [q, setQ] = useState('')
  const datos = useLive(async () => {
    const [productos, variantes, stock, almacenes] = await Promise.all([db.productos.toArray(), db.variantes.toArray(), db.stock.toArray(), db.almacenes.toArray()])
    const dep = almacenes.find((a) => a.tipo === 'deposito')?.id
    const prodDe = Object.fromEntries(variantes.map((v) => [v.id, v.producto_id]))
    const t = {}
    for (const s of stock) { const p = prodDe[s.variante_id]; t[p] ||= { dep: 0, puestos: 0 }; t[p][s.almacen_id === dep ? 'dep' : 'puestos'] += s.cantidad }
    return { productos: productos.filter((p) => p.activo), t }
  }, [], null)
  const lista = useMemo(() => (datos?.productos || []).filter((p) => (cat === 'todas' || p.categoria === cat) && p.nombre.toLowerCase().includes(q.toLowerCase())).sort((a, b) => a.nombre.localeCompare(b.nombre, 'es')), [datos, cat, q])
  return (
    <Pantalla titulo="Mercadería" accion={<Link to="/mercaderia/nuevo" className="btn btn-primario"><Plus />Nuevo</Link>}>
      <div className="relative mb-3"><Search className="absolute left-3 top-3.5 text-slate-500" /><input className="input !pl-11" placeholder="Buscar producto" value={q} onChange={(e) => setQ(e.target.value)} /></div>
      <div className="mb-3 overflow-x-auto"><Chips valor={cat} onChange={setCat} opciones={CATS} /></div>
      {datos && lista.length === 0 && <Vacio icono={Package}>Todavía no hay mercadería.<br />Toca "Nuevo" para agregar la primera.</Vacio>}
      <div className="grid gap-3">
        {lista.map((p) => {
          const t = datos.t[p.id] || { dep: 0, puestos: 0 }, u = p.unidad === 'metro' ? 'm' : 'pares'
          return (
            <Link key={p.id} to={`/mercaderia/${p.id}`} className="flex gap-3 rounded-2xl border-2 border-slate-300 bg-white p-2">
              <FotoProducto path={p.foto_path} className="h-24 w-24 shrink-0 rounded-xl" />
              <div className="min-w-0 flex-1">
                <div className="truncate text-lg font-extrabold">{p.nombre}</div>
                <div className="text-sm font-semibold text-slate-600">{NOMBRE_CAT[p.categoria]}</div>
                <div className="font-extrabold text-marca">{bs(p.precio_venta)}</div>
                <div className="text-sm"><b>Depósito:</b> {fmtCant(t.dep)} {u} · <b>Puestos:</b> {fmtCant(t.puestos)} {u}</div>
              </div>
            </Link>
          )
        })}
      </div>
    </Pantalla>
  )
}
