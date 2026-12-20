import { useEffect, useState, useSyncExternalStore } from 'react'
import { useLiveQuery } from 'dexie-react-hooks'
import { db } from '../db/local'
import { suscribir, estaSincronizando } from '../sync/engine'

export function useOnline() {
  const [on, setOn] = useState(typeof navigator === 'undefined' ? true : navigator.onLine)
  useEffect(() => {
    const a = () => setOn(true), b = () => setOn(false)
    window.addEventListener('online', a); window.addEventListener('offline', b)
    return () => { window.removeEventListener('online', a); window.removeEventListener('offline', b) }
  }, [])
  return on
}
export const useSincronizando = () => useSyncExternalStore(suscribir, estaSincronizando)
export const useLive = (fn, deps = [], inicial) => useLiveQuery(fn, deps, inicial)
export const usePendientes = () => useLive(() => db.sync_queue.where('estado').equals('pendiente').count(), [], 0)
export const useFallidos = () => useLive(() => db.sync_queue.where('estado').equals('fallido').toArray(), [], [])

// Foto guardada en el celular (o descargada una vez) -> URL para <img>
export function useFotoUrl(path) {
  const foto = useLive(() => (path ? db.fotos.get(path) : undefined), [path])
  const [url, setUrl] = useState(null)
  useEffect(() => {
    if (!foto?.blob) { setUrl(null); return }
    const u = URL.createObjectURL(foto.blob)
    setUrl(u)
    return () => URL.revokeObjectURL(u)
  }, [foto])
  return url
}
