import { useState } from 'react'
import { Undo2 } from 'lucide-react'
import { db } from '../../db/local'
import { useLive, useOnline } from '../../hooks/estado'
import { supabase } from '../../lib/supabase'
import { sincronizar } from '../../sync/engine'
import { Pantalla, Aviso, Vacio } from '../../components/ui'
import { bs, fechaCorta } from '../../utils/format'

export default function Anulaciones() {
  const online = useOnline(), [error, setError] = useState('')
  const lista = useLive(async () => {
    const sol = (await db.solicitudes.toArray()).filter((s) => s.estado === 'pendiente')
    const usr = Object.fromEntries((await db.usuarios.toArray()).map((u) => [u.id, u.nombre]))
    const out = []
    for (const s of sol) out.push({ s, venta: await db.ventas.get(s.venta_id), quien: usr[s.solicitado_por] })
    return out
  }, [], [])
  const resolver = async (id, aprobar) => {
    setError('')
    const { error: e } = await supabase.rpc('fs_resolver_anulacion', { p_solicitud: id, p_aprobar: aprobar })
    if (e) return setError(e.message)
    await sincronizar()
  }
  return (
    <Pantalla titulo="Pedidos de anulación" atras="/mas">
      {error && <Aviso tipo="error">{error}</Aviso>}
      {!online && <Aviso tipo="alerta">Necesitas internet para aprobar o rechazar.</Aviso>}
      {lista.length === 0 && <Vacio icono={Undo2}>No hay pedidos pendientes.</Vacio>}
      {lista.map(({ s, venta, quien }) => (
        <div key={s.id} className="mb-3 rounded-2xl border-2 border-slate-300 bg-white p-3">
          <div className="text-lg font-extrabold">{quien} pide anular una venta de {venta ? bs(venta.total) : '—'}</div>
          <div className="text-slate-600">{venta && fechaCorta(venta.fecha)} · {venta?.metodo_pago}</div>
          <p className="my-2">Motivo: “{s.motivo}”</p>
          <div className="grid grid-cols-2 gap-2">
            <button className="btn btn-peligro" disabled={!online} onClick={() => resolver(s.id, true)}>Anular venta</button>
            <button className="btn btn-secundario" disabled={!online} onClick={() => resolver(s.id, false)}>Rechazar</button>
          </div>
        </div>
      ))}
    </Pantalla>
  )
}
