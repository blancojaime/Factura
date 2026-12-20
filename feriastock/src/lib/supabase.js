import { createClient } from '@supabase/supabase-js'

const url = import.meta.env.VITE_SUPABASE_URL
const key = import.meta.env.VITE_SUPABASE_ANON_KEY

export const configurado = Boolean(url && key)

export const supabase = createClient(url || 'http://localhost:54321', key || 'sin-clave', {
  auth: { persistSession: true, autoRefreshToken: true, storageKey: 'feriastock-auth' },
})

// Cliente sin sesión guardada: sirve para crear la cuenta de un vendedor sin cerrar la sesión del dueño.
export function clienteTemporal() {
  return createClient(url, key, {
    auth: { persistSession: false, autoRefreshToken: false, detectSessionInUrl: false, storageKey: 'feriastock-temp' },
  })
}

// Celular o correo -> correo interno (los vendedores no necesitan correo real)
export function emailDe(identificador) {
  const t = String(identificador || '').trim().toLowerCase()
  if (t.includes('@')) return t
  return `${t.replace(/\D/g, '')}@feriastock.app`
}
