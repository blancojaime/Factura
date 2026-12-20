import { useState } from 'react'
import { MessageCircle, HandCoins, Search } from 'lucide-react'
import { useAuth } from '../auth/AuthContext'
import { db } from '../db/local'
import { useLive } from '../hooks/estado'
import { registrarAbono } from '../db/operaciones'
import { Pantalla, Hoja, Campo, Vacio, Chips, Aviso } from '../components/ui'
import { bs, parseNum, fechaCorta, telWhatsApp } from '../utils/format'
import { BookUser } from 'lucide-react'

export default function Fiados() {
  const { perfil } = useAuth()
  const [ver, setVer] = useState('pendiente'), [q, setQ] = useState(''), [sel, setSel] = useState(null)
  const lista = useLive(async () => (await db.fiados.toArray()).filter((f) => f.estado === ver)
    .sort((a, b) => (b.creado_en || '').localeCompare(a.creado_en || '')), [ver], [])
  const total = (lista || []).reduce((a, f) => a + f.saldo, 0)
  const filtrada = (lista || []).filter((f) => f.cliente_nombre.toLowerCase().includes(q.toLowerCase()) || f.cliente_celular.includes(q))
  const recordar = (f) => {
    const t = `Hola ${f.cliente_nombre}, te saludamos de ${perfil.negocio?.nombre || 'tu puesto'}. Te recordamos que tienes un saldo pendiente de ${bs(f.saldo)}. ¿Cuándo podrías pasar a cancelar? ¡Muchas gracias!`
    window.open(`https://wa.me/${telWhatsApp(f.cliente_celular)}?text=${encodeURIComponent(t)}`, '_blank')
  }
  return (
    <Pantalla titulo="Fiados">
      <Chips valor={ver} onChange={setVer} opciones={[{ v: 'pendiente', t: 'Deben' }, { v: 'pagado', t: 'Pagados' }]} />
      {ver === 'pendiente' && <div className="my-3 rounded-2xl bg-orange-100 p-4 text-center"><div className="font-bold">Por cobrar</div><div className="text-3xl font-extrabold text-aviso">{bs(total)}</div></div>}
      <div className="relative my-3"><Search className="absolute left-3 top-3.5 text-slate-500" /><input className="input !pl-11" placeholder="Buscar cliente" value={q} onChange={(e) => setQ(e.target.value)} /></div>
      {filtrada.length === 0 && <Vacio icono={BookUser}>{ver === 'pendiente' ? 'Nadie te debe dinero.' : 'Aún no hay fiados pagados.'}</Vacio>}
      {filtrada.map((f) => (
        <div key={f.id} className="mb-3 rounded-2xl border-2 border-slate-300 bg-white p-3">
          <div className="flex items-start justify-between gap-2">
            <div><div className="text-lg font-extrabold">{f.cliente_nombre}</div><div className="text-slate-600">{f.cliente_celular} · {fechaCorta((f.creado_en || '').slice(0, 10) || '0000-00-00')}</div></div>
            <div className="text-right"><div className="text-sm text-slate-600">Debe</div><div className="text-2xl font-extrabold text-peligro">{bs(f.saldo)}</div></div>
          </div>
          {f.estado === 'pendiente' && (
            <div className="mt-3 grid grid-cols-2 gap-2">
              <button className="btn btn-primario" onClick={() => setSel(f)}><HandCoins size={22} />Abonar</button>
              <button className="btn btn-secundario" onClick={() => recordar(f)}><MessageCircle size={22} />WhatsApp</button>
            </div>
          )}
        </div>
      ))}
      <Abono fiado={sel} onCerrar={() => setSel(null)} perfil={perfil} />
    </Pantalla>
  )
}

function Abono({ fiado, onCerrar, perfil }) {
  const [monto, setMonto] = useState(''), [metodo, setMetodo] = useState('efectivo'), [error, setError] = useState('')
  if (!fiado) return null
  const guardar = async () => {
    const m = parseNum(monto)
    if (!(m > 0)) return setError('Escribe cuánto pagó')
    if (m > fiado.saldo + 0.001) return setError(`No puede pagar más de ${bs(fiado.saldo)}`)
    await registrarAbono({ perfil, fiado, monto: m, metodo })
    setMonto(''); setError(''); onCerrar()
  }
  return (
    <Hoja abierta onCerrar={onCerrar} titulo={`Abono de ${fiado.cliente_nombre}`}>
      <p className="mb-3 text-lg">Debe: <b>{bs(fiado.saldo)}</b></p>
      {error && <Aviso tipo="error">{error}</Aviso>}
      <Campo etiqueta="¿Cuánto paga? (Bs.)"><input className="input" inputMode="decimal" value={monto} onChange={(e) => setMonto(e.target.value)} autoFocus /></Campo>
      <button className="btn btn-secundario mb-3 w-full" onClick={() => setMonto(String(fiado.saldo).replace('.', ','))}>Paga todo ({bs(fiado.saldo)})</button>
      <Chips valor={metodo} onChange={setMetodo} opciones={[{ v: 'efectivo', t: 'Efectivo' }, { v: 'qr', t: 'QR' }]} />
      <button className="btn btn-primario btn-grande mt-4" onClick={guardar}>Guardar abono</button>
    </Hoja>
  )
}
