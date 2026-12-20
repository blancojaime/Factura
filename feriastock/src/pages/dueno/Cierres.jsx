import { useState } from 'react'
import { CheckCircle2, AlertTriangle, ClipboardCheck } from 'lucide-react'
import { useAuth } from '../../auth/AuthContext'
import { db } from '../../db/local'
import { useLive, useOnline } from '../../hooks/estado'
import { supabase } from '../../lib/supabase'
import { sincronizar } from '../../sync/engine'
import { datosPdfCierre } from '../../db/consultas'
import { pdfCierre } from '../../pdf/cargar'
import BotonPdf from '../../components/BotonPdf'
import { Pantalla, Hoja, Aviso, Vacio } from '../../components/ui'
import { bs, fechaCorta } from '../../utils/format'

export default function Cierres() {
  const { perfil } = useAuth(), online = useOnline()
  const lista = useLive(async () => (await db.cierres.toArray()).sort((a, b) => b.fecha.localeCompare(a.fecha) || (b.creado_en || '').localeCompare(a.creado_en || '')), [], [])
  const nombres = useLive(async () => ({ ...Object.fromEntries((await db.usuarios.toArray()).map((u) => [u.id, u.nombre])), ...Object.fromEntries((await db.almacenes.toArray()).map((a) => [a.id, a.nombre])) }), [], {})
  const [sel, setSel] = useState(null), [datos, setDatos] = useState(null), [error, setError] = useState('')
  const abrir = async (c) => { setSel(c); setError(''); setDatos(await datosPdfCierre(c, perfil.negocio?.nombre || 'FeriaStock')) }
  const aprobar = async () => {
    setError('')
    const { error: e } = await supabase.rpc('fs_aprobar_cierre', { p_cierre: sel.id })
    if (e) return setError(e.message)
    await sincronizar(); setSel(null)
  }
  return (
    <Pantalla titulo="Cierres del día" atras="/mas">
      {lista.length === 0 && <Vacio icono={ClipboardCheck}>Aún no hay cierres.</Vacio>}
      {lista.map((c) => (
        <button key={c.id} onClick={() => abrir(c)} className="mb-2 flex w-full items-center justify-between rounded-2xl border-2 border-slate-300 bg-white p-3 text-left">
          <div><div className="text-lg font-extrabold">{nombres[c.vendedor_id] || 'Vendedor'} · {nombres[c.almacen_id]}</div><div className="text-slate-600">{fechaCorta(c.fecha)} · {c.estado === 'aprobado' ? 'Aprobado' : 'Por aprobar'}</div></div>
          <div className={`text-right font-extrabold ${c.diferencia === 0 ? 'text-marca' : 'text-peligro'}`}>{c.diferencia === 0 ? <CheckCircle2 /> : <><AlertTriangle className="inline" /> {c.diferencia < 0 ? '-' : '+'}{bs(Math.abs(c.diferencia))}</>}</div>
        </button>
      ))}
      <Hoja abierta={!!sel} onCerrar={() => setSel(null)} titulo="Cierre del día">
        {sel && datos && (<>
          {error && <Aviso tipo="error">{error}</Aviso>}
          <p className="text-lg font-bold">{datos.vendedor} · {datos.puesto} · {fechaCorta(datos.fecha)}</p>
          <div className="my-3 grid gap-1 text-lg">
            <div className="flex justify-between"><span>Efectivo</span><b>{bs(datos.ventas_efectivo)}</b></div>
            <div className="flex justify-between"><span>QR</span><b>{bs(datos.ventas_qr)}</b></div>
            <div className="flex justify-between"><span>Fiados</span><b>{bs(datos.ventas_fiado)}</b></div>
            <div className="flex justify-between"><span>Gastos</span><b>- {bs(datos.gastos_total)}</b></div>
            <div className="flex justify-between border-t-2 pt-1"><span>Esperado</span><b>{bs(datos.efectivo_esperado)}</b></div>
            <div className="flex justify-between"><span>Entregado</span><b>{bs(datos.efectivo_entregado)}</b></div>
          </div>
          <div className={`rounded-xl p-3 text-center text-xl font-extrabold text-white ${sel.diferencia === 0 ? 'bg-green-700' : 'bg-red-700'}`}>{sel.diferencia === 0 ? 'Cuadra exacto' : sel.diferencia < 0 ? `Faltan ${bs(-sel.diferencia)}` : `Sobran ${bs(sel.diferencia)}`}</div>
          <BotonPdf generar={(f) => pdfCierre(datos, f)} nombre={`cierre-${sel.fecha}-${datos.puesto.replace(/\s+/g, '')}`} titulo="Cierre del día" texto={`Cierre ${datos.puesto} · ${sel.fecha}`} />
          {sel.estado === 'pendiente' && <button className="btn btn-primario btn-grande" disabled={!online} onClick={aprobar}>{online ? 'Aprobar cierre' : 'Necesitas internet para aprobar'}</button>}
        </>)}
      </Hoja>
    </Pantalla>
  )
}
