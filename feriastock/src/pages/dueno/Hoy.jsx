import { Link } from 'react-router-dom'
import { TrendingUp, Banknote, QrCode, BookUser, AlertTriangle, Trophy, ClipboardCheck, Undo2 } from 'lucide-react'
import { useAuth } from '../../auth/AuthContext'
import { db } from '../../db/local'
import { useLive } from '../../hooks/estado'
import { Pantalla } from '../../components/ui'
import { bs, hoy, fmtCant, r2, fechaLarga } from '../../utils/format'

const Tarjeta = ({ icono: I, titulo, valor, color }) => (
  <div className={`rounded-2xl p-4 ${color}`}><div className="flex items-center gap-2 font-bold"><I size={24} />{titulo}</div><div className="mt-1 text-2xl font-extrabold">{valor}</div></div>
)

export default function Hoy() {
  const { perfil } = useAuth()
  const fecha = hoy()
  const d = useLive(async () => {
    const ventas = (await db.ventas.where('fecha').equals(fecha).toArray()).filter((v) => v.estado === 'activa')
    const gastos = await db.gastos.where('fecha').equals(fecha).toArray()
    const abonos = await db.abonos.where('fecha').equals(fecha).toArray()
    const fiados = (await db.fiados.toArray()).filter((f) => f.estado === 'pendiente')
    const usuarios = await db.usuarios.toArray()
    const productos = (await db.productos.toArray()).filter((p) => p.activo)
    const variantes = await db.variantes.toArray(), stock = await db.stock.toArray()
    const costos = Object.fromEntries((await db.costos.toArray()).map((c) => [c.producto_id, c.costo_unitario]))
    const cierresPend = (await db.cierres.toArray()).filter((c) => c.estado === 'pendiente').length
    const anulPend = (await db.solicitudes.toArray()).filter((s) => s.estado === 'pendiente').length

    const ids = new Set(ventas.map((v) => v.id))
    const detalles = (await db.detalle_ventas.toArray()).filter((x) => ids.has(x.venta_id))
    const prodDeVar = Object.fromEntries(variantes.map((v) => [v.id, v.producto_id]))
    const ganancia = r2(detalles.reduce((a, x) => a + x.subtotal - x.cantidad * (costos[prodDeVar[x.variante_id]] || 0), 0))

    const suma = (m) => r2(ventas.filter((v) => v.metodo_pago === m).reduce((a, v) => a + v.total, 0))
    const efvo = suma('efectivo'), abEf = r2(abonos.filter((a) => a.metodo === 'efectivo').reduce((s, a) => s + a.monto, 0))
    const gas = r2(gastos.reduce((a, g) => a + g.monto, 0))
    const porVend = {}
    for (const v of ventas) porVend[v.vendedor_id] = r2((porVend[v.vendedor_id] || 0) + v.total)
    const ranking = Object.entries(porVend).map(([id, total]) => ({ nombre: usuarios.find((u) => u.id === id)?.nombre || 'Vendedor', total })).sort((a, b) => b.total - a.total)

    const totalProd = {}
    for (const s of stock) { const p = prodDeVar[s.variante_id]; totalProd[p] = (totalProd[p] || 0) + s.cantidad }
    const bajo = productos.filter((p) => (totalProd[p.id] || 0) <= p.stock_minimo).map((p) => ({ ...p, total: totalProd[p.id] || 0 }))
    return { total: r2(ventas.reduce((a, v) => a + v.total, 0)), efectivo: r2(efvo + abEf - gas), qr: suma('qr'), porCobrar: r2(fiados.reduce((a, f) => a + f.saldo, 0)), ganancia, ranking, bajo, cierresPend, anulPend }
  }, [fecha], null)

  return (
    <Pantalla titulo={perfil.negocio?.nombre || 'Hoy'}>
      <p className="mb-3 font-semibold text-slate-600">{fechaLarga(fecha)}</p>
      {!d ? null : (<>
        <div className="grid grid-cols-2 gap-3">
          <Tarjeta icono={TrendingUp} titulo="Venta total hoy" valor={bs(d.total)} color="bg-green-100" />
          <Tarjeta icono={Banknote} titulo="Efectivo en mano" valor={bs(d.efectivo)} color="bg-emerald-100" />
          <Tarjeta icono={QrCode} titulo="Total QR" valor={bs(d.qr)} color="bg-blue-100" />
          <Tarjeta icono={BookUser} titulo="Por cobrar" valor={bs(d.porCobrar)} color="bg-orange-100" />
        </div>
        <div className="mt-3 rounded-2xl border-2 border-slate-900 bg-white p-3 text-center"><span className="font-bold">Ganancia de hoy: </span><span className="text-xl font-extrabold">{bs(d.ganancia)}</span></div>

        {(d.cierresPend > 0 || d.anulPend > 0) && (
          <div className="mt-3 grid gap-2">
            {d.cierresPend > 0 && <Link to="/mas/cierres" className="btn btn-secundario justify-start"><ClipboardCheck />{d.cierresPend} cierre{d.cierresPend > 1 ? 's' : ''} por aprobar</Link>}
            {d.anulPend > 0 && <Link to="/mas/anulaciones" className="btn btn-secundario justify-start"><Undo2 />{d.anulPend} pedido{d.anulPend > 1 ? 's' : ''} de anulación</Link>}
          </div>
        )}

        <h2 className="mb-2 mt-5 flex items-center gap-2 text-xl font-extrabold"><Trophy className="text-amber-600" />Quién vendió más hoy</h2>
        {d.ranking.length === 0 ? <p className="text-slate-600">Aún no hay ventas hoy.</p> : d.ranking.map((r, i) => (
          <div key={r.nombre} className="mb-2 flex items-center justify-between rounded-2xl border-2 border-slate-300 bg-white p-3">
            <span className="text-lg font-bold">{i + 1}. {r.nombre}</span><span className="text-xl font-extrabold">{bs(r.total)}</span>
          </div>
        ))}

        <h2 className="mb-2 mt-5 flex items-center gap-2 text-xl font-extrabold"><AlertTriangle className="text-aviso" />Se está acabando</h2>
        {d.bajo.length === 0 ? <p className="text-slate-600">Todo tiene buen stock.</p> : d.bajo.map((p) => (
          <Link to={`/mercaderia/${p.id}`} key={p.id} className="mb-2 flex items-center justify-between rounded-2xl border-2 border-orange-700 bg-orange-50 p-3">
            <span className="font-bold">{p.nombre}</span><span className="font-extrabold text-aviso">Quedan {fmtCant(p.total)} {p.unidad === 'metro' ? 'm' : 'pares'}</span>
          </Link>
        ))}
      </>)}
    </Pantalla>
  )
}
