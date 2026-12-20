import { useEffect, useRef, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { ArrowLeft, X, Camera, ImageIcon, Package, Loader2 } from 'lucide-react'
import { useFotoUrl } from '../hooks/estado'
import { comprimirImagen } from '../utils/imagen'

export function Pantalla({ titulo, atras, accion, children }) {
  const nav = useNavigate()
  return (
    <div className="mx-auto max-w-2xl">
      <header className="sticky top-0 z-20 flex items-center gap-2 border-b-2 border-slate-200 bg-white px-3 py-2">
        {atras && (
          <button className="btn btn-secundario !px-3" aria-label="Volver" onClick={() => (atras === true ? nav(-1) : nav(atras))}>
            <ArrowLeft size={24} />
          </button>
        )}
        <h1 className="flex-1 truncate text-2xl font-extrabold">{titulo}</h1>
        {accion}
      </header>
      <div className="p-3">{children}</div>
    </div>
  )
}

export function Hoja({ abierta, onCerrar, titulo, children }) {
  useEffect(() => {
    if (!abierta) return
    const f = (e) => e.key === 'Escape' && onCerrar()
    window.addEventListener('keydown', f); return () => window.removeEventListener('keydown', f)
  }, [abierta, onCerrar])
  if (!abierta) return null
  return (
    <div className="fixed inset-0 z-50 flex items-end bg-black/60" onClick={onCerrar}>
      <div className="mx-auto max-h-[92%] w-full max-w-2xl overflow-y-auto rounded-t-3xl bg-white p-4 pb-8" onClick={(e) => e.stopPropagation()}>
        <div className="mb-3 flex items-center justify-between gap-2">
          <h2 className="text-xl font-extrabold">{titulo}</h2>
          <button className="btn btn-secundario !px-3" aria-label="Cerrar" onClick={onCerrar}><X size={24} /></button>
        </div>
        {children}
      </div>
    </div>
  )
}

export function Campo({ etiqueta, ayuda, children }) {
  return (
    <label className="mb-3 block">
      <span className="mb-1 block text-base font-bold">{etiqueta}</span>
      {children}
      {ayuda && <span className="mt-1 block text-sm text-slate-600">{ayuda}</span>}
    </label>
  )
}

export const Aviso = ({ tipo = 'info', children }) => {
  const c = { info: 'bg-blue-50 border-blue-700 text-blue-900', error: 'bg-red-50 border-red-700 text-red-900', ok: 'bg-green-50 border-green-700 text-green-900', alerta: 'bg-orange-50 border-orange-700 text-orange-900' }[tipo]
  return <div className={`mb-3 rounded-xl border-2 p-3 font-semibold ${c}`}>{children}</div>
}

export const Vacio = ({ icono: I = Package, children }) => (
  <div className="flex flex-col items-center gap-2 py-10 text-center text-slate-600"><I size={48} />{children}</div>
)

export const Chips = ({ opciones, valor, onChange }) => (
  <div className="flex flex-wrap gap-2">
    {opciones.map((o) => (
      <button key={o.v} type="button" onClick={() => onChange(o.v)}
        className={`btn !min-h-[48px] ${valor === o.v ? 'btn-primario' : 'btn-secundario'}`}>{o.t}</button>
    ))}
  </div>
)

export function FotoProducto({ path, className = '' }) {
  const url = useFotoUrl(path)
  return url
    ? <img src={url} alt="" className={`object-cover ${className}`} loading="lazy" />
    : <div className={`flex items-center justify-center bg-slate-200 text-slate-500 ${className}`}><Package size={36} /></div>
}

// Cámara o galería -> comprime a WebP < 100 KB -> entrega el blob
export function FotoInput({ onBlob, etiqueta = 'Foto', actual }) {
  const cam = useRef(), gal = useRef()
  const [vista, setVista] = useState(null)
  const [trabajando, setTrabajando] = useState(false)
  const [info, setInfo] = useState('')
  const urlActual = useFotoUrl(actual)
  useEffect(() => () => vista && URL.revokeObjectURL(vista), [vista])
  const elegir = async (e) => {
    const f = e.target.files?.[0]; e.target.value = ''
    if (!f) return
    setTrabajando(true); setInfo('')
    try {
      const blob = await comprimirImagen(f)
      setVista(URL.createObjectURL(blob)); onBlob(blob)
      setInfo(`Foto lista (${Math.round(blob.size / 1024)} KB)`)
    } catch { setInfo('No se pudo usar esa foto. Intenta con otra.') }
    setTrabajando(false)
  }
  const mostrar = vista || urlActual
  return (
    <div className="mb-3">
      <span className="mb-1 block text-base font-bold">{etiqueta}</span>
      <div className="flex items-center gap-3">
        <div className="flex h-24 w-24 shrink-0 items-center justify-center overflow-hidden rounded-xl bg-slate-200">
          {trabajando ? <Loader2 className="animate-spin" /> : mostrar ? <img src={mostrar} alt="" className="h-full w-full object-cover" /> : <Camera size={32} className="text-slate-500" />}
        </div>
        <div className="flex flex-1 flex-col gap-2">
          <button type="button" className="btn btn-secundario" onClick={() => cam.current.click()}><Camera size={22} />Tomar foto</button>
          <button type="button" className="btn btn-secundario" onClick={() => gal.current.click()}><ImageIcon size={22} />Galería</button>
        </div>
      </div>
      {info && <p className="mt-1 text-sm font-semibold text-slate-700">{info}</p>}
      <input ref={cam} type="file" accept="image/*" capture="environment" className="hidden" onChange={elegir} />
      <input ref={gal} type="file" accept="image/*" className="hidden" onChange={elegir} />
    </div>
  )
}
