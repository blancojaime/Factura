import { useState } from 'react'
import { Link } from 'react-router-dom'
import { ArrowRightLeft, Users, ClipboardCheck, Undo2, ScrollText, KeyRound, LogOut, ChevronRight } from 'lucide-react'
import { useAuth } from '../../auth/AuthContext'
import { db } from '../../db/local'
import { useLive } from '../../hooks/estado'
import { Pantalla } from '../../components/ui'

export default function Mas() {
  const { perfil, salir } = useAuth()
  const cierres = useLive(async () => (await db.cierres.toArray()).filter((c) => c.estado === 'pendiente').length, [], 0)
  const anul = useLive(async () => (await db.solicitudes.toArray()).filter((s) => s.estado === 'pendiente').length, [], 0)
  const Item = ({ to, icono: I, t, n }) => (
    <Link to={to} className="mb-2 flex min-h-[64px] items-center gap-3 rounded-2xl border-2 border-slate-300 bg-white px-4">
      <I size={28} className="text-marca" /><span className="flex-1 text-lg font-extrabold">{t}</span>
      {n > 0 && <span className="rounded-full bg-red-700 px-3 py-1 font-extrabold text-white">{n}</span>}<ChevronRight />
    </Link>
  )
  return (
    <Pantalla titulo="Más">
      <p className="mb-3 text-slate-600">Hola, {perfil.nombre} · {perfil.negocio?.nombre}</p>
      <Item to="/mas/traspasos" icono={ArrowRightLeft} t="Traspasos al puesto" />
      <Item to="/mas/cierres" icono={ClipboardCheck} t="Cierres del día" n={cierres} />
      <Item to="/mas/anulaciones" icono={Undo2} t="Pedidos de anulación" n={anul} />
      <Item to="/mas/equipo" icono={Users} t="Puestos y vendedores" />
      <Item to="/mas/auditoria" icono={ScrollText} t="Historial de cambios" />
      <Item to="/mas/clave" icono={KeyRound} t="Mi clave de autorización" />
      <button className="btn btn-secundario btn-grande mt-4" onClick={salir}><LogOut />Cerrar sesión</button>
    </Pantalla>
  )
}
