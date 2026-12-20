import { useState } from 'react'
import { CheckCircle2, AlertTriangle, Undo2 } from 'lucide-react'
import { useAuth } from '../../auth/AuthContext'
import { db } from '../../db/local'
import { useLive } from '../../hooks/estado'
import { totalesDelDia } from '../../db/consultas'
import { registrarCierre, solicitarAnulacion } from '../../db/operaciones'
import { pdfCierre } from '../../pdf/cargar'
import BotonPdf from '../../components/BotonPdf'
import { Pantalla, Hoja, Campo, Aviso } from '../../components/ui'
import { bs, hoy, parseNum, r2, horaLocal, fechaLarga } from '../../utils/format'

export default function Cierre() {
  const { perfil } = useAuth()
  const fecha = hoy()
  const d = useLive(() => totalesDelDia({ vendedor_id: perfil.id, almacen_id: perfil.almacen_id, fecha }), [fecha], null)
  const cerrado = useLive(async () => (await db.cierres.where('fecha').equals(fecha).toArray()).find((c) => c.vendedor_id === perfil.id), [fecha], undefined)
  const solicitudes = useLive(() => db.solicitudes.toArray(), [], [])
  const [entregado, setEntregado] = useState(''), [nota, setNota] = useState(''), [anular, setAnular] = useState(null), [motivo, setMotivo] = useState('')
  if (!d) return <Pantalla titulo="Cierre del día" />

  const monto = parseNum(entregado)
  const dif = Number.isNaN(monto) ? null : r2(monto - d.efectivo_esperado)
  const ventasTotal = r2(d.ventas_efectivo + d.ventas_qr + d.ventas_fiado)

  const datosPdf = (c) => ({
    negocio: perfil.negocio?.nombre || 'FeriaStock', puesto: perfil.almacen?.nombre || 'Puesto', vendedor: perfil.nombre, fecha,
    ventas_efectivo: c?.ventas_efectivo ?? d.ventas_efectivo, ventas_qr: c?.ventas_qr ?? d.ventas_qr, ventas_fiado: c?.ventas_fiado ?? d.ventas_fiado,
    abonos_efectivo: d.abonos_efectivo, gastos: d.gastos.map((g) => ({ concepto: g.concepto, monto: g.monto })),
    gastos_total: c?.gastos_total ?? d.gastos_total, efectivo_esperado: c?.efectivo_esperado ?? d.efectivo_esperado,
    efectivo_entregado: c?.efectivo_entregado ?? monto,
  })

  const enviar = async () => {
    if (dif === null) return
    await registrarCierre({ perfil, datos: { ...d, efectivo_entregado: monto, nota } })
  }
  const pedir = async () => {
    if (motivo.trim().length < 3) return
    await solicitarAnulacion({ perfil, venta: anular, motivo }); setAnular(null); setMotivo('')
  }
  const pendiente = (id) => solicitudes.find((s) => s.venta_id === id && s.estado === 'pendiente')

  return (
    <Pantalla titulo="Cierre del día">
      <p className="mb-3 text-slate-600">{fechaLarga(fecha)} · {perfil.almacen?.nombre}</p>
      <div className="mb-3 grid grid-cols-2 gap-3">
        <div className="rounded-2xl bg-green-100 p-3"><div className="font-bold">Efectivo</div><div className="text-2xl font-extrabold">{bs(d.ventas_efectivo)}</div></div>
        <div className="rounded-2xl bg-blue-100 p-3"><div className="font-bold">QR</div><div className="text-2xl font-extrabold">{bs(d.ventas_qr)}</div></div>
        <div className="rounded-2xl bg-orange-100 p-3"><div className="font-bold">Fiados</div><div className="text-2xl font-extrabold">{bs(d.ventas_fiado)}</div></div>
        <div className="rounded-2xl bg-red-100 p-3"><div className="font-bold">Gastos</div><div className="text-2xl font-extrabold">- {bs(d.gastos_total)}</div></div>
      </div>
      {d.abonos_efectivo > 0 && <p className="mb-2 font-semibold">+ Cobros de fiados en efectivo: {bs(d.abonos_efectivo)}</p>}
      <div className="mb-3 rounded-2xl border-2 border-slate-900 bg-white p-4 text-center">
        <div className="font-bold">Efectivo que debes entregar</div>
        <div className="text-4xl font-extrabold">{bs(d.efectivo_esperado)}</div>
        <div className="text-sm text-slate-600">Total vendido hoy: {bs(ventasTotal)}</div>
      </div>

      {cerrado ? (<>
        <Aviso tipo={cerrado.diferencia === 0 ? 'ok' : 'alerta'}>
          Cierre enviado: entregaste {bs(cerrado.efectivo_entregado)}. {cerrado.diferencia === 0 ? 'Cuadra exacto.' : cerrado.diferencia < 0 ? `Faltante de ${bs(-cerrado.diferencia)}.` : `Sobrante de ${bs(cerrado.diferencia)}.`}
          {cerrado.estado === 'aprobado' && ' · Aprobado por el dueño.'}
        </Aviso>
        <BotonPdf generar={(f) => pdfCierre(datosPdf(cerrado), f)} nombre={`cierre-${fecha}`} titulo="Cierre del día" texto={`Cierre del día ${fecha} · ${perfil.almacen?.nombre}`} />
      </>) : (<>
        <Campo etiqueta="¿Cuánto efectivo entregas? (Bs.)"><input className="input !min-h-[60px] !text-2xl" inputMode="decimal" value={entregado} onChange={(e) => setEntregado(e.target.value)} /></Campo>
        {dif !== null && (
          <div className={`mb-3 rounded-2xl p-4 text-center text-xl font-extrabold text-white ${dif === 0 ? 'bg-green-700' : 'bg-red-700'}`}>
            {dif === 0 ? <><CheckCircle2 className="mr-1 inline" />Cuadra exacto</> : dif < 0 ? <><AlertTriangle className="mr-1 inline" />Faltan {bs(-dif)}</> : <>Sobran {bs(dif)}</>}
          </div>
        )}
        <Campo etiqueta="Nota (opcional)"><input className="input" value={nota} onChange={(e) => setNota(e.target.value)} /></Campo>
        <button className="btn btn-primario btn-grande" disabled={dif === null} onClick={enviar}>Enviar cierre al dueño</button>
        {dif !== null && <BotonPdf generar={(f) => pdfCierre(datosPdf(null), f)} nombre={`cierre-${fecha}`} titulo="Cierre del día" texto={`Cierre del día ${fecha} · ${perfil.almacen?.nombre}`} />}
      </>)}

      <h2 className="mb-2 mt-6 text-xl font-extrabold">Mis ventas de hoy</h2>
      {d.ventas.length === 0 && <p className="text-slate-600">Todavía no vendiste nada hoy.</p>}
      {[...d.ventas].reverse().map((v) => (
        <div key={v.id} className="mb-2 flex items-center justify-between rounded-2xl border-2 border-slate-300 bg-white p-3">
          <div><div className="text-lg font-extrabold">{bs(v.total)}</div><div className="text-slate-600">{horaLocal(v.creado_en)} · {{ efectivo: 'Efectivo', qr: 'QR', fiado: 'Fiado' }[v.metodo_pago]}</div></div>
          {pendiente(v.id) ? <span className="font-bold text-aviso">Anulación pedida</span>
            : <button className="btn btn-secundario" onClick={() => setAnular(v)}><Undo2 size={20} />Anular</button>}
        </div>
      ))}
      <Hoja abierta={!!anular} onCerrar={() => setAnular(null)} titulo="Pedir anulación">
        <p className="mb-3">Solo el dueño puede anular una venta. Le enviaremos tu pedido.</p>
        <Campo etiqueta="¿Por qué se anula?"><input className="input" value={motivo} onChange={(e) => setMotivo(e.target.value)} placeholder="Ej. Me equivoqué de talla" /></Campo>
        <button className="btn btn-primario btn-grande" onClick={pedir}>Enviar pedido al dueño</button>
      </Hoja>
    </Pantalla>
  )
}
