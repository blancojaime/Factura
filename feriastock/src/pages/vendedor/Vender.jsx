import { useMemo, useState } from 'react'
import { Search, Banknote, QrCode, BookUser, Minus, Plus, ShieldAlert, CheckCircle2, ShoppingBag } from 'lucide-react'
import { useAuth } from '../../auth/AuthContext'
import { db, meta } from '../../db/local'
import { useLive } from '../../hooks/estado'
import { registrarVenta } from '../../db/operaciones'
import { verificarPin } from '../../utils/pin'
import { Pantalla, Hoja, Campo, FotoProducto, Chips, Aviso, Vacio } from '../../components/ui'
import { bs, fmtCant, parseNum, r2 } from '../../utils/format'

const CATS = [{ v: 'todas', t: 'Todo' }, { v: 'calzado_nuevo', t: 'Calzado nuevo' }, { v: 'calzado_2da', t: '2da mano' }, { v: 'telas', t: 'Telas' }]

export default function Vender() {
  const { perfil } = useAuth()
  const [cat, setCat] = useState('todas'), [q, setQ] = useState(''), [prod, setProd] = useState(null), [ok, setOk] = useState('')
  const items = useLive(async () => {
    const stock = await db.stock.where('almacen_id').equals(perfil.almacen_id).toArray()
    const variantes = await db.variantes.bulkGet([...new Set(stock.map((s) => s.variante_id))])
    const por = {}
    for (const s of stock) {
      const v = variantes.find((x) => x?.id === s.variante_id)
      if (!v || s.cantidad <= 0) continue
      ;(por[v.producto_id] ||= []).push({ ...v, cantidad: s.cantidad })
    }
    const prods = await db.productos.bulkGet(Object.keys(por))
    return prods.filter((p) => p?.activo).map((p) => ({ ...p, vars: por[p.id].sort((a, b) => a.etiqueta.localeCompare(b.etiqueta, 'es', { numeric: true })) }))
  }, [perfil.almacen_id], [])
  const lista = useMemo(() => (items || []).filter((p) => (cat === 'todas' || p.categoria === cat) && p.nombre.toLowerCase().includes(q.toLowerCase())), [items, cat, q])

  return (
    <Pantalla titulo={perfil.almacen?.nombre || 'Vender'}>
      {ok && <Aviso tipo="ok"><CheckCircle2 className="mr-1 inline" />{ok}</Aviso>}
      <div className="relative mb-3"><Search className="absolute left-3 top-3.5 text-slate-500" /><input className="input !pl-11" placeholder="Buscar producto" value={q} onChange={(e) => setQ(e.target.value)} /></div>
      <div className="mb-3 overflow-x-auto"><Chips valor={cat} onChange={setCat} opciones={CATS} /></div>
      {lista.length === 0 && <Vacio icono={ShoppingBag}>No hay mercadería en tu puesto.<br />Pídele al dueño que te haga un traspaso.</Vacio>}
      <div className="grid grid-cols-2 gap-3">
        {lista.map((p) => (
          <button key={p.id} onClick={() => { setOk(''); setProd(p) }} className="overflow-hidden rounded-2xl border-2 border-slate-300 bg-white text-left active:scale-[.98]">
            <FotoProducto path={p.foto_path} className="h-36 w-full" />
            <div className="p-2"><div className="truncate text-base font-extrabold">{p.nombre}</div>
              <div className="text-lg font-extrabold text-marca">{bs(p.precio_venta)}{p.unidad === 'metro' && <span className="text-sm"> /m</span>}</div>
              <div className="text-sm text-slate-600">{fmtCant(p.vars.reduce((a, v) => a + v.cantidad, 0))} {p.unidad === 'metro' ? 'm' : 'pares'}</div></div>
          </button>
        ))}
      </div>
      {prod && <VentaHoja key={prod.id} prod={prod} perfil={perfil} onCerrar={() => setProd(null)} onListo={(t) => { setProd(null); setOk(t) }} />}
    </Pantalla>
  )
}

function VentaHoja({ prod, perfil, onCerrar, onListo }) {
  const telas = prod.unidad === 'metro'
  const [paso, setPaso] = useState(2)                       // paso 1 = tocar la foto; 2 = talla y precio; 3 = pago
  const [vid, setVid] = useState(prod.vars.length === 1 ? prod.vars[0].id : null)
  const [cant, setCant] = useState(telas ? '' : 1)
  const [precio, setPrecio] = useState(String(prod.precio_venta).replace('.', ','))
  const [pin, setPin] = useState(''), [autorizado, setAutorizado] = useState(false)
  const [cli, setCli] = useState({ nombre: '', celular: '' }), [fiado, setFiado] = useState(false)
  const [error, setError] = useState(''), [ocupado, setOcupado] = useState(false)

  const v = prod.vars.find((x) => x.id === vid)
  const c = telas ? parseNum(cant) : cant
  const p = parseNum(precio)
  const bajo = p < prod.precio_minimo
  const total = r2((c || 0) * (p || 0))

  const validar = () => {
    if (!v) return 'Elige una talla' + (telas ? ' (rollo)' : '')
    if (!(c > 0)) return telas ? 'Escribe cuántos metros' : 'Elige la cantidad'
    if (c > v.cantidad + 0.0001) return `Solo hay ${fmtCant(v.cantidad)} ${telas ? 'm' : 'pares'}`
    if (!(p > 0)) return 'Escribe el precio'
    if (bajo && !autorizado) return `El precio mínimo es ${bs(prod.precio_minimo)}. Pide la clave al dueño.`
    return ''
  }
  const verPin = async () => {
    setError('')
    try {
      const ver = await meta('verificador')
      if (!ver) return setError('El dueño aún no puso su clave. No se puede vender bajo el mínimo.')
      if (await verificarPin(pin, ver)) { setAutorizado(true); setPin('') } else setError('Clave incorrecta')
    } catch (e) { setError(e.message) }
  }
  const siguiente = () => { const e = validar(); if (e) return setError(e); setError(''); setPaso(3) }
  const cobrar = async (metodo) => {
    if (metodo === 'fiado' && (!cli.nombre.trim() || cli.celular.replace(/\D/g, '').length < 8)) return setError('Escribe el nombre y el celular (8 números) del cliente')
    setOcupado(true)
    await registrarVenta({ perfil, metodo, cliente: cli, lineas: [{ variante_id: v.id, cantidad: c, precio: p, autorizado: bajo && autorizado }] })
    onListo(`Venta guardada: ${prod.nombre} · ${bs(total)} (${{ efectivo: 'Efectivo', qr: 'QR', fiado: 'Fiado' }[metodo]})`)
  }

  return (
    <Hoja abierta onCerrar={onCerrar} titulo={paso === 2 ? prod.nombre : `Cobrar ${bs(total)}`}>
      {error && <Aviso tipo="error">{error}</Aviso>}
      {paso === 2 && (<>
        <FotoProducto path={prod.foto_path} className="mb-3 h-40 w-full rounded-xl" />
        <div className="mb-1 text-base font-bold">{telas ? 'Elige el rollo' : 'Elige la talla'}</div>
        <div className="mb-3 flex flex-wrap gap-2">
          {prod.vars.map((x) => (
            <button key={x.id} onClick={() => { setVid(x.id); setError('') }} className={`btn !min-w-[72px] flex-col !py-1 ${vid === x.id ? 'btn-primario' : 'btn-secundario'}`}>
              <span className="text-xl">{x.etiqueta}</span><span className="text-xs font-semibold">{fmtCant(x.cantidad)}{telas ? ' m' : ''}</span>
            </button>
          ))}
        </div>
        {telas ? (
          <Campo etiqueta="¿Cuántos metros?"><input className="input" inputMode="decimal" placeholder="Ej. 2,5" value={cant} onChange={(e) => setCant(e.target.value)} /></Campo>
        ) : (
          <div className="mb-3 flex items-center justify-center gap-4">
            <button className="btn btn-secundario !h-14 !w-14" aria-label="Menos" onClick={() => setCant(Math.max(1, cant - 1))}><Minus /></button>
            <span className="min-w-[3ch] text-center text-4xl font-extrabold">{cant}</span>
            <button className="btn btn-secundario !h-14 !w-14" aria-label="Más" onClick={() => setCant(cant + 1)}><Plus /></button>
            <span className="text-lg font-bold">pares</span>
          </div>
        )}
        <Campo etiqueta={`Precio ${telas ? 'por metro' : 'por par'} (Bs.)`} ayuda="Cambia el precio si hubo regateo.">
          <input className="input" inputMode="decimal" value={precio} onChange={(e) => { setPrecio(e.target.value); setAutorizado(false) }} />
        </Campo>
        {bajo && !autorizado && (
          <div className="mb-3 rounded-xl border-2 border-orange-700 bg-orange-50 p-3">
            <p className="mb-2 font-bold"><ShieldAlert className="mr-1 inline" />Precio bajo el mínimo ({bs(prod.precio_minimo)}). Pide la clave al dueño.</p>
            <div className="flex gap-2"><input className="input" type="password" inputMode="numeric" maxLength={6} placeholder="Clave del dueño" value={pin} onChange={(e) => setPin(e.target.value)} />
              <button className="btn btn-primario" onClick={verPin}>Validar</button></div>
          </div>
        )}
        {bajo && autorizado && <Aviso tipo="ok">Precio autorizado por el dueño.</Aviso>}
        <div className="mb-3 text-center text-3xl font-extrabold">{bs(total)}</div>
        <button className="btn btn-primario btn-grande" onClick={siguiente}>Siguiente: forma de pago</button>
      </>)}
      {paso === 3 && !fiado && (
        <div className="grid gap-3">
          <button disabled={ocupado} className="btn btn-primario btn-grande !min-h-[84px] !text-2xl" onClick={() => cobrar('efectivo')}><Banknote size={34} />Efectivo</button>
          <button disabled={ocupado} className="btn btn-grande !min-h-[84px] !text-2xl !bg-info text-white" onClick={() => cobrar('qr')}><QrCode size={34} />QR</button>
          <button disabled={ocupado} className="btn btn-grande !min-h-[84px] !text-2xl !bg-aviso text-white" onClick={() => setFiado(true)}><BookUser size={34} />Fiado</button>
          <button className="btn btn-secundario" onClick={() => setPaso(2)}>Volver</button>
        </div>
      )}
      {paso === 3 && fiado && (<>
        <Campo etiqueta="Nombre del cliente"><input className="input" value={cli.nombre} onChange={(e) => setCli({ ...cli, nombre: e.target.value })} autoFocus /></Campo>
        <Campo etiqueta="Celular del cliente"><input className="input" inputMode="tel" value={cli.celular} onChange={(e) => setCli({ ...cli, celular: e.target.value })} /></Campo>
        <button disabled={ocupado} className="btn btn-grande !bg-aviso text-white" onClick={() => cobrar('fiado')}>Guardar fiado · {bs(total)}</button>
        <button className="btn btn-secundario mt-2 w-full" onClick={() => setFiado(false)}>Volver</button>
      </>)}
    </Hoja>
  )
}
