import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { Store, Loader2 } from 'lucide-react'
import { useAuth } from '../auth/AuthContext'
import { supabase, emailDe, configurado } from '../lib/supabase'
import { Campo, Aviso } from '../components/ui'

function Marco({ titulo, children }) {
  return (
    <main className="mx-auto flex min-h-full max-w-md flex-col justify-center p-5">
      <div className="mb-5 flex flex-col items-center gap-1 text-center">
        <Store size={56} className="text-marca" />
        <h1 className="text-3xl font-extrabold">FeriaStock</h1>
        <p className="text-lg font-semibold text-slate-700">{titulo}</p>
      </div>
      {!configurado && <Aviso tipo="error">Falta configurar Supabase (archivo .env.local). Mira la guía de despliegue.</Aviso>}
      {children}
    </main>
  )
}

export function Login() {
  const { entrar } = useAuth()
  const [id, setId] = useState(''), [clave, setClave] = useState('')
  const [error, setError] = useState(''), [cargando, setCargando] = useState(false)
  const ir = async (e) => {
    e.preventDefault(); setError(''); setCargando(true)
    try { await entrar(id, clave) } catch (er) { setError(er.message) }
    setCargando(false)
  }
  return (
    <Marco titulo="Entra a tu puesto">
      <form onSubmit={ir}>
        {error && <Aviso tipo="error">{error}</Aviso>}
        <Campo etiqueta="Tu celular (o correo)">
          <input className="input" inputMode="tel" autoComplete="username" value={id} onChange={(e) => setId(e.target.value)} placeholder="Ej. 71234567" required />
        </Campo>
        <Campo etiqueta="Tu clave (PIN de 6 números)">
          <input className="input" type="password" inputMode="numeric" autoComplete="current-password" value={clave} onChange={(e) => setClave(e.target.value)} required />
        </Campo>
        <button className="btn btn-primario btn-grande" disabled={cargando}>{cargando ? <Loader2 className="animate-spin" /> : 'Entrar'}</button>
      </form>
      <p className="mt-6 text-center">¿Eres dueño y es tu primera vez?</p>
      <Link to="/registro" className="btn btn-secundario btn-grande mt-2">Crear mi negocio</Link>
    </Marco>
  )
}

export async function crearNegocio({ negocio, nombre, celular }) {
  const { error } = await supabase.rpc('fs_crear_negocio', { p_negocio: negocio.trim(), p_nombre: nombre.trim(), p_celular: celular.trim() || null })
  if (error) throw new Error(error.message)
}

export function Registro() {
  const { refrescar } = useAuth()
  const nav = useNavigate()
  const [f, setF] = useState({ negocio: '', nombre: '', celular: '', pin: '' })
  const [error, setError] = useState(''), [cargando, setCargando] = useState(false)
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value })
  const ir = async (e) => {
    e.preventDefault(); setError('')
    if (!/^\d{6}$/.test(f.pin)) return setError('El PIN debe tener exactamente 6 números')
    if (f.celular.replace(/\D/g, '').length < 8) return setError('Escribe tu celular de 8 números')
    setCargando(true)
    try {
      const { error: er } = await supabase.auth.signUp({ email: emailDe(f.celular), password: f.pin })
      if (er && !/already/i.test(er.message)) throw new Error(er.message)
      if (er) { const r = await supabase.auth.signInWithPassword({ email: emailDe(f.celular), password: f.pin }); if (r.error) throw new Error('Ese celular ya tiene cuenta. Entra con tu PIN.') }
      const { data: { session } } = await supabase.auth.getSession()
      if (!session) throw new Error('No se pudo iniciar sesión. Revisa que "Confirm email" esté desactivado en Supabase.')
      await crearNegocio(f)
      await refrescar(); nav('/')
    } catch (er) { setError(er.message) }
    setCargando(false)
  }
  return (
    <Marco titulo="Crea tu negocio">
      <form onSubmit={ir}>
        {error && <Aviso tipo="error">{error}</Aviso>}
        <Campo etiqueta="Nombre de tu negocio"><input className="input" value={f.negocio} onChange={set('negocio')} placeholder="Ej. Calzados Mamani" required /></Campo>
        <Campo etiqueta="Tu nombre"><input className="input" value={f.nombre} onChange={set('nombre')} required /></Campo>
        <Campo etiqueta="Tu celular"><input className="input" inputMode="tel" value={f.celular} onChange={set('celular')} required /></Campo>
        <Campo etiqueta="Elige un PIN de 6 números" ayuda="Con tu celular y este PIN entrarás a la app.">
          <input className="input" type="password" inputMode="numeric" maxLength={6} value={f.pin} onChange={set('pin')} required />
        </Campo>
        <button className="btn btn-primario btn-grande" disabled={cargando}>{cargando ? <Loader2 className="animate-spin" /> : 'Crear mi negocio'}</button>
      </form>
      <Link to="/" className="btn btn-secundario btn-grande mt-3">Ya tengo cuenta</Link>
    </Marco>
  )
}

// Hay sesión pero todavía no hay negocio (se cortó el registro): lo completa aquí
export function CompletarRegistro() {
  const { refrescar, salir, sinConexion, errorPerfil } = useAuth()
  const [f, setF] = useState({ negocio: '', nombre: '', celular: '' })
  const [error, setError] = useState('')
  const ir = async (e) => {
    e.preventDefault(); setError('')
    try { await crearNegocio(f); await refrescar() } catch (er) { setError(er.message) }
  }
  return (
    <Marco titulo="Falta un paso">
      {sinConexion && <Aviso tipo="alerta">Sin señal. Conéctate a internet para continuar.</Aviso>}
      {errorPerfil && (
        <Aviso tipo="error">
          Hay internet, pero Supabase no pudo leer tu cuenta: «{errorPerfil}».
          {/relation|does not exist|schema cache|Could not find/i.test(errorPerfil) && ' Parece que falta ejecutar el script SQL en Supabase (Paso 2 de la guía).'}
        </Aviso>
      )}
      {error && <Aviso tipo="error">{error}</Aviso>}
      <form onSubmit={ir}>
        <Campo etiqueta="Nombre de tu negocio"><input className="input" value={f.negocio} onChange={(e) => setF({ ...f, negocio: e.target.value })} required /></Campo>
        <Campo etiqueta="Tu nombre"><input className="input" value={f.nombre} onChange={(e) => setF({ ...f, nombre: e.target.value })} required /></Campo>
        <Campo etiqueta="Tu celular"><input className="input" value={f.celular} onChange={(e) => setF({ ...f, celular: e.target.value })} /></Campo>
        <button className="btn btn-primario btn-grande">Terminar</button>
      </form>
      <button className="btn btn-secundario btn-grande mt-3" onClick={salir}>Salir</button>
    </Marco>
  )
}
