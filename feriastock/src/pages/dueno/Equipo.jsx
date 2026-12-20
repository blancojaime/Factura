import { useState } from 'react'
import { Plus, UserPlus, Store } from 'lucide-react'
import { useAuth } from '../../auth/AuthContext'
import { db } from '../../db/local'
import { useLive, useOnline } from '../../hooks/estado'
import { clienteTemporal, supabase, emailDe } from '../../lib/supabase'
import { crearPuesto, actualizarUsuario } from '../../db/operaciones'
import { sincronizar } from '../../sync/engine'
import { Pantalla, Hoja, Campo, Aviso } from '../../components/ui'

export default function Equipo() {
  const { perfil } = useAuth(), online = useOnline()
  const puestos = useLive(async () => (await db.almacenes.toArray()).filter((a) => a.tipo === 'puesto'), [], [])
  const vendedores = useLive(async () => (await db.usuarios.toArray()).filter((u) => u.rol === 'vendedor'), [], [])
  const [nuevoPuesto, setNuevoPuesto] = useState(''), [ver, setVer] = useState(false)
  const [f, setF] = useState({ nombre: '', celular: '', pin: '', almacen_id: '' }), [error, setError] = useState(''), [ok, setOk] = useState(''), [ocupado, setOcupado] = useState(false)

  const agregarPuesto = async () => { if (nuevoPuesto.trim()) { await crearPuesto({ perfil, nombre: nuevoPuesto }); setNuevoPuesto('') } }

  const crearVendedor = async () => {
    setError('')
    if (!f.nombre.trim()) return setError('Escribe el nombre')
    if (f.celular.replace(/\D/g, '').length < 8) return setError('Escribe el celular (8 números)')
    if (!/^\d{6}$/.test(f.pin)) return setError('El PIN debe tener 6 números')
    if (!f.almacen_id) return setError('Elige el puesto donde venderá')
    setOcupado(true)
    try {
      const { data, error: er } = await clienteTemporal().auth.signUp({ email: emailDe(f.celular), password: f.pin })
      if (er) throw new Error(/already/i.test(er.message) ? 'Ese celular ya tiene una cuenta' : er.message)
      const id = data.user?.id
      if (!id) throw new Error('No se pudo crear la cuenta')
      const { error: e2 } = await supabase.from('usuarios').insert({ id, negocio_id: perfil.negocio_id, rol: 'vendedor', nombre: f.nombre.trim(), celular: f.celular.trim(), almacen_id: f.almacen_id })
      if (e2) throw new Error(e2.message)
      await sincronizar()
      setOk(`Listo. ${f.nombre} entra con el celular ${f.celular} y el PIN ${f.pin}.`)
      setF({ nombre: '', celular: '', pin: '', almacen_id: '' }); setVer(false)
    } catch (e) { setError(e.message) }
    setOcupado(false)
  }

  return (
    <Pantalla titulo="Puestos y vendedores" atras="/mas">
      {ok && <Aviso tipo="ok">{ok}</Aviso>}
      <h2 className="mb-2 text-xl font-extrabold">Puestos</h2>
      {puestos.map((p) => <div key={p.id} className="mb-2 flex items-center gap-2 rounded-xl border-2 border-slate-300 bg-white p-3 text-lg font-bold"><Store className="text-marca" />{p.nombre}</div>)}
      <div className="mb-5 flex gap-2"><input className="input" placeholder="Ej. Puesto 3 - Feria 16 de Julio" value={nuevoPuesto} onChange={(e) => setNuevoPuesto(e.target.value)} />
        <button className="btn btn-primario" onClick={agregarPuesto}><Plus />Crear</button></div>

      <h2 className="mb-2 text-xl font-extrabold">Vendedores</h2>
      {vendedores.map((v) => (
        <div key={v.id} className={`mb-2 rounded-xl border-2 bg-white p-3 ${v.activo ? 'border-slate-300' : 'border-red-300 opacity-70'}`}>
          <div className="text-lg font-extrabold">{v.nombre} <span className="font-semibold text-slate-600">· {v.celular}</span></div>
          <select className="input mt-2" value={v.almacen_id || ''} onChange={(e) => actualizarUsuario({ id: v.id, valores: { almacen_id: e.target.value } })}>
            {puestos.map((p) => <option key={p.id} value={p.id}>{p.nombre}</option>)}
          </select>
          <button className={`btn mt-2 w-full ${v.activo ? 'btn-secundario' : 'btn-primario'}`} onClick={() => actualizarUsuario({ id: v.id, valores: { activo: !v.activo } })}>{v.activo ? 'Desactivar acceso' : 'Reactivar acceso'}</button>
        </div>
      ))}
      <button className="btn btn-primario btn-grande" disabled={!online || puestos.length === 0} onClick={() => setVer(true)}><UserPlus />Agregar vendedor</button>
      {!online && <p className="mt-2 text-center text-aviso">Necesitas internet para crear vendedores.</p>}
      {puestos.length === 0 && <p className="mt-2 text-center text-aviso">Crea primero un puesto.</p>}
      <Hoja abierta={ver} onCerrar={() => setVer(false)} titulo="Nuevo vendedor">
        {error && <Aviso tipo="error">{error}</Aviso>}
        <Campo etiqueta="Nombre"><input className="input" value={f.nombre} onChange={(e) => setF({ ...f, nombre: e.target.value })} /></Campo>
        <Campo etiqueta="Celular"><input className="input" inputMode="tel" value={f.celular} onChange={(e) => setF({ ...f, celular: e.target.value })} /></Campo>
        <Campo etiqueta="PIN de 6 números" ayuda="Díselo en persona. Con el celular y este PIN entra a la app."><input className="input" inputMode="numeric" maxLength={6} value={f.pin} onChange={(e) => setF({ ...f, pin: e.target.value })} /></Campo>
        <Campo etiqueta="Puesto donde vende"><select className="input" value={f.almacen_id} onChange={(e) => setF({ ...f, almacen_id: e.target.value })}><option value="">— Elegir —</option>{puestos.map((p) => <option key={p.id} value={p.id}>{p.nombre}</option>)}</select></Campo>
        <button className="btn btn-primario btn-grande" disabled={ocupado} onClick={crearVendedor}>Crear vendedor</button>
      </Hoja>
    </Pantalla>
  )
}
