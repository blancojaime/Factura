import { useState } from 'react'
import { NavLink, Outlet } from 'react-router-dom'
import { Wifi, WifiOff, RefreshCw, AlertTriangle } from 'lucide-react'
import { useOnline, useSincronizando, usePendientes, useFallidos } from '../hooks/estado'
import { sincronizar } from '../sync/engine'
import { db } from '../db/local'
import { Hoja } from './ui'

export function BarraEstado() {
  const online = useOnline(), sinc = useSincronizando()
  const pend = usePendientes(), fallidos = useFallidos()
  const [ver, setVer] = useState(false)
  let color = 'bg-green-700', texto = 'En línea', Icono = Wifi
  if (!online) { color = 'bg-orange-600'; Icono = WifiOff; texto = `Sin señal · Guardando en el celular${pend ? ` (${pend})` : ''}` }
  else if (sinc) { color = 'bg-blue-700'; Icono = RefreshCw; texto = `Sincronizando ${pend} registro${pend === 1 ? '' : 's'}…` }
  else if (pend > 0) { color = 'bg-blue-700'; Icono = RefreshCw; texto = `${pend} registro${pend === 1 ? '' : 's'} por enviar` }
  return (
    <>
      <div className={`${color} flex min-h-[44px] items-center gap-2 px-3 py-1 text-sm font-bold text-white`} role="status">
        <Icono size={20} className={sinc ? 'animate-spin' : ''} />
        <span className="flex-1">{texto}</span>
        {online && !sinc && pend > 0 && (
          <button className="rounded-lg bg-white px-3 py-2 font-extrabold text-blue-800" onClick={() => sincronizar()}>Sincronizar ahora</button>
        )}
        {fallidos.length > 0 && (
          <button className="flex items-center gap-1 rounded-lg bg-red-700 px-3 py-2 font-extrabold" onClick={() => setVer(true)}>
            <AlertTriangle size={18} />{fallidos.length}
          </button>
        )}
      </div>
      <Hoja abierta={ver} onCerrar={() => setVer(false)} titulo="Registros con problema">
        <p className="mb-3">Estos registros no pudieron enviarse porque el sistema los rechazó. Avísale al dueño.</p>
        {fallidos.map((f) => (
          <div key={f.seq} className="mb-2 rounded-xl border-2 border-red-700 p-3 text-sm">
            <b>{f.tabla || f.fn}</b>: {f.error}
            <div className="mt-2 flex gap-2">
              <button className="btn btn-secundario flex-1" onClick={() => db.sync_queue.update(f.seq, { estado: 'pendiente' })}>Reintentar</button>
              <button className="btn btn-peligro flex-1" onClick={() => db.sync_queue.delete(f.seq)}>Descartar</button>
            </div>
          </div>
        ))}
      </Hoja>
    </>
  )
}

export function Layout({ tabs }) {
  return (
    <div className="flex h-full flex-col">
      <BarraEstado />
      <main className="flex-1 overflow-y-auto pb-24"><Outlet /></main>
      <nav className="fixed inset-x-0 bottom-0 z-30 border-t-2 border-slate-300 bg-white pb-[env(safe-area-inset-bottom)]">
        <ul className="mx-auto grid max-w-2xl grid-cols-4">
          {tabs.map(({ to, texto, icono: I }) => (
            <li key={to}>
              <NavLink to={to} className={({ isActive }) =>
                `flex min-h-[64px] flex-col items-center justify-center gap-0.5 text-sm font-bold ${isActive ? 'text-marca' : 'text-slate-700'}`}>
                {({ isActive }) => (<><I size={28} strokeWidth={isActive ? 2.8 : 2} />{texto}</>)}
              </NavLink>
            </li>
          ))}
        </ul>
      </nav>
    </div>
  )
}
