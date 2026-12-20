import { createContext, useContext, useEffect, useState, useCallback } from 'react'
import { supabase, emailDe } from '../lib/supabase'
import { db, limpiarTodo, meta, ponerMeta } from '../db/local'
import { sincronizar } from '../sync/engine'

const Ctx = createContext(null)
export const useAuth = () => useContext(Ctx)

export function AuthProvider({ children }) {
  const [s, setS] = useState({ cargando: true, session: null, perfil: null, sinConexion: false, errorPerfil: '' })

  const cargarPerfil = useCallback(async (session) => {
    const cache = await meta('perfil')
    let { data, error } = await supabase
      .from('usuarios')
      .select('*, almacen:almacenes(id,nombre,tipo), negocio:negocios(id,nombre)')
      .eq('id', session.user.id)
      .maybeSingle()
    if (error && navigator.onLine !== false && !/fetch|network|load failed/i.test(error.message || '')) {
      // Reintento sin relaciones: lee cada tabla por separado (más simple y a prueba de fallos)
      const r = await supabase.from('usuarios').select('*').eq('id', session.user.id).maybeSingle()
      if (r.error) error = r.error
      else if (!r.data) { data = null; error = null }
      else {
        const [n, a] = await Promise.all([
          supabase.from('negocios').select('id,nombre').eq('id', r.data.negocio_id).maybeSingle(),
          r.data.almacen_id ? supabase.from('almacenes').select('id,nombre,tipo').eq('id', r.data.almacen_id).maybeSingle() : Promise.resolve({ data: null }),
        ])
        data = { ...r.data, negocio: n.data, almacen: a.data }; error = null
      }
    }
    if (error) {                                   // sin señal (o error del servidor): usamos lo guardado
      const sinRed = navigator.onLine === false || /fetch|network|load failed/i.test(error.message || '')
      const detalle = sinRed ? '' : error.message || 'Error desconocido'
      if (cache?.id === session.user.id) return setS({ cargando: false, session, perfil: cache, sinConexion: sinRed, errorPerfil: detalle })
      return setS({ cargando: false, session, perfil: null, sinConexion: sinRed, errorPerfil: detalle })
    }
    if (data) await ponerMeta('perfil', data)
    setS({ cargando: false, session, perfil: data || null, sinConexion: false, errorPerfil: '' })
  }, [])

  useEffect(() => {
    let vivo = true
    ;(async () => {
      const { data: { session } } = await supabase.auth.getSession()
      if (!vivo) return
      if (!session) return setS({ cargando: false, session: null, perfil: null, sinConexion: false })
      const cache = await meta('perfil')
      if (cache?.id === session.user.id) setS({ cargando: false, session, perfil: cache, sinConexion: false })  // abre al instante, aun sin internet
      cargarPerfil(session)
    })()
    const { data: sub } = supabase.auth.onAuthStateChange((evento, session) => {
      if (evento === 'SIGNED_OUT') setS({ cargando: false, session: null, perfil: null, sinConexion: false })
      else if (evento === 'SIGNED_IN' && session) setTimeout(() => cargarPerfil(session), 0)
    })
    return () => { vivo = false; sub.subscription.unsubscribe() }
  }, [cargarPerfil])

  const entrar = async (identificador, clave) => {
    const { error } = await supabase.auth.signInWithPassword({ email: emailDe(identificador), password: clave })
    if (error) throw new Error(/invalid login/i.test(error.message) ? 'Celular o clave incorrectos' : error.message)
  }

  const salir = async () => {
    const pend = await db.sync_queue.where('estado').equals('pendiente').count()
    if (pend > 0 && navigator.onLine) await sincronizar().catch(() => {})
    const quedan = await db.sync_queue.where('estado').equals('pendiente').count()
    if (quedan > 0 && !window.confirm(`Hay ${quedan} registros que aún no se enviaron. Si sales ahora se perderán. ¿Salir de todos modos?`)) return
    await supabase.auth.signOut().catch(() => {})
    await limpiarTodo()
    setS({ cargando: false, session: null, perfil: null, sinConexion: false })
  }

  const refrescar = () => (s.session ? cargarPerfil(s.session) : null)

  return <Ctx.Provider value={{ ...s, entrar, salir, refrescar }}>{children}</Ctx.Provider>
}
