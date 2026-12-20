import { useEffect, useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import { Plus, Archive } from 'lucide-react'
import { useAuth } from '../../auth/AuthContext'
import { db } from '../../db/local'
import { useLive } from '../../hooks/estado'
import { crearProducto, actualizarProducto, ajusteStock, agregarVariante, archivarProducto, depositoId } from '../../db/operaciones'
import { Pantalla, Campo, Chips, FotoInput, Aviso } from '../../components/ui'
import { bs, fmtCant, parseNum } from '../../utils/format'

const TALLAS = ['34', '35', '36', '37', '38', '39', '40', '41', '42', '43', '44', '45']
const CATS = [{ v: 'calzado_nuevo', t: 'Calzado nuevo' }, { v: 'calzado_2da', t: 'Calzado 2da mano' }, { v: 'telas', t: 'Telas' }]
const ESTADOS = [{ v: 'nuevo', t: 'Nuevo' }, { v: 'muy_bueno', t: 'Muy bueno' }, { v: 'regular', t: 'Regular' }]

export default function ProductoForm() {
  const { id } = useParams(), nuevo = !id
  const { perfil } = useAuth(), nav = useNavigate()
  const existente = useLive(() => (id ? db.productos.get(id) : null), [id])
  const costoDb = useLive(() => (id ? db.costos.get(id) : null), [id])
  const vars = useLive(() => (id ? db.variantes.where('producto_id').equals(id).toArray() : []), [id], [])
  const dep = useLive(() => depositoId(), [])
  const stockDep = useLive(async () => Object.fromEntries((await db.stock.where('almacen_id').equals(dep || '').toArray()).map((s) => [s.variante_id, s.cantidad])), [dep], {})

  const [f, setF] = useState({ nombre: '', categoria: 'calzado_nuevo', estado: 'nuevo', costo: '', precio_venta: '', precio_minimo: '', stock_minimo: '3' })
  const [foto, setFoto] = useState(null), [error, setError] = useState(''), [ocupado, setOcupado] = useState(false)
  const [tallas, setTallas] = useState({})                       // talla -> cantidad (nuevo calzado)
  const [rollos, setRollos] = useState([{ metros: '' }])         // nuevo telas
  const [extra, setExtra] = useState({})                         // variante.id -> cantidad a sumar
  const [nuevaTalla, setNuevaTalla] = useState('')
  const telas = f.categoria === 'telas'

  useEffect(() => {
    if (existente) setF({ nombre: existente.nombre, categoria: existente.categoria, estado: existente.estado, costo: String(costoDb?.costo_unitario ?? '').replace('.', ','),
      precio_venta: String(existente.precio_venta).replace('.', ','), precio_minimo: String(existente.precio_minimo).replace('.', ','), stock_minimo: String(existente.stock_minimo) })
  }, [existente, costoDb])
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value })

  const leer = () => {
    const d = { nombre: f.nombre, categoria: f.categoria, estado: f.categoria === 'calzado_2da' ? f.estado : 'nuevo', precio_venta: parseNum(f.precio_venta), precio_minimo: parseNum(f.precio_minimo), stock_minimo: parseNum(f.stock_minimo) || 0 }
    if (!d.nombre.trim()) return [null, 'Escribe el nombre']
    if (!(d.precio_venta > 0)) return [null, 'Escribe el precio de venta']
    if (Number.isNaN(d.precio_minimo) || d.precio_minimo > d.precio_venta) return [null, 'El precio mínimo no puede ser mayor al precio de venta']
    const costo = parseNum(f.costo)
    if (Number.isNaN(costo) || costo < 0) return [null, 'Escribe cuánto te costó (tu costo)']
    return [{ d, costo }, '']
  }

  const guardar = async () => {
    const [ok, err] = leer(); if (err) return setError(err)
    setOcupado(true)
    try {
      if (nuevo) {
        const variantes = telas
          ? rollos.map((r, i) => ({ tipo: 'rollo', etiqueta: `Rollo ${i + 1}`, cantidad: parseNum(r.metros) || 0 })).filter((r) => r.cantidad > 0)
          : Object.entries(tallas).map(([t, c]) => ({ tipo: 'talla', etiqueta: t, cantidad: Number(c) || 0 })).filter((v) => v.cantidad > 0)
        if (!variantes.length) { setOcupado(false); return setError(telas ? 'Agrega al menos un rollo con sus metros' : 'Escribe cuántos pares tienes de al menos una talla') }
        await crearProducto({ perfil, datos: ok.d, costo: ok.costo, variantes, foto })
      } else {
        await actualizarProducto({ perfil, id, datos: ok.d, costo: ok.costo, foto })
        for (const [vid, c] of Object.entries(extra)) { const n = parseNum(c); if (n) await ajusteStock({ perfil, almacen_id: dep, variante_id: vid, delta: n, motivo: 'ajuste manual' }) }
        if (nuevaTalla.trim()) await agregarVariante({ perfil, producto_id: id, tipo: telas ? 'rollo' : 'talla', etiqueta: nuevaTalla.trim(), cantidad: 0 })
      }
      nav('/mercaderia')
    } catch (e) { setError(e.message); setOcupado(false) }
  }

  if (!nuevo && existente === undefined) return <Pantalla titulo="Mercadería" atras="/mercaderia" />

  return (
    <Pantalla titulo={nuevo ? 'Nueva mercadería' : 'Editar'} atras="/mercaderia">
      {error && <Aviso tipo="error">{error}</Aviso>}
      <FotoInput etiqueta="Foto del producto" actual={existente?.foto_path} onBlob={setFoto} />
      <Campo etiqueta="Nombre"><input className="input" value={f.nombre} onChange={set('nombre')} placeholder={telas ? 'Ej. Tela Oxford azul' : 'Ej. Zapatilla deportiva negra'} /></Campo>
      <div className="mb-3"><span className="mb-1 block font-bold">Tipo</span><Chips valor={f.categoria} onChange={(v) => setF({ ...f, categoria: v })} opciones={CATS} /></div>
      {f.categoria === 'calzado_2da' && <div className="mb-3"><span className="mb-1 block font-bold">Estado</span><Chips valor={f.estado} onChange={(v) => setF({ ...f, estado: v })} opciones={ESTADOS} /></div>}
      <div className="grid grid-cols-2 gap-3">
        <Campo etiqueta={`Tu costo (${telas ? 'por metro' : 'por par'})`}><input className="input" inputMode="decimal" value={f.costo} onChange={set('costo')} /></Campo>
        <Campo etiqueta="Precio de venta"><input className="input" inputMode="decimal" value={f.precio_venta} onChange={set('precio_venta')} /></Campo>
        <Campo etiqueta="Precio mínimo" ayuda="Lo más bajo que aceptas al regatear"><input className="input" inputMode="decimal" value={f.precio_minimo} onChange={set('precio_minimo')} /></Campo>
        <Campo etiqueta="Avisar si quedan" ayuda={telas ? 'metros o menos' : 'pares o menos'}><input className="input" inputMode="decimal" value={f.stock_minimo} onChange={set('stock_minimo')} /></Campo>
      </div>

      {nuevo && !telas && (<>
        <h2 className="mb-1 mt-2 text-xl font-extrabold">¿Cuántos pares de cada talla?</h2>
        <p className="mb-2 text-slate-600">Déjalo vacío si no tienes esa talla. Se guarda en el Depósito.</p>
        <div className="grid grid-cols-3 gap-2">
          {TALLAS.map((t) => (
            <label key={t} className="flex items-center gap-2 rounded-xl border-2 border-slate-400 bg-white p-1">
              <span className="w-9 text-center text-xl font-extrabold">{t}</span>
              <input className="input !min-h-[44px] !border-0 !p-1" inputMode="numeric" placeholder="0" value={tallas[t] || ''} onChange={(e) => setTallas({ ...tallas, [t]: e.target.value.replace(/\D/g, '') })} />
            </label>
          ))}
        </div>
      </>)}
      {nuevo && telas && (<>
        <h2 className="mb-1 mt-2 text-xl font-extrabold">Rollos y metros</h2>
        {rollos.map((r, i) => (
          <Campo key={i} etiqueta={`Rollo ${i + 1} (metros)`}><input className="input" inputMode="decimal" placeholder="Ej. 25" value={r.metros} onChange={(e) => setRollos(rollos.map((x, j) => (j === i ? { metros: e.target.value } : x)))} /></Campo>
        ))}
        <button className="btn btn-secundario mb-3 w-full" onClick={() => setRollos([...rollos, { metros: '' }])}><Plus />Agregar otro rollo</button>
      </>)}
      {!nuevo && (<>
        <h2 className="mb-1 mt-2 text-xl font-extrabold">Existencias en el Depósito</h2>
        <p className="mb-2 text-slate-600">Escribe cuánto <b>agregas</b> (o con signo menos si corriges).</p>
        {vars.sort((a, b) => a.etiqueta.localeCompare(b.etiqueta, 'es', { numeric: true })).map((v) => (
          <div key={v.id} className="mb-2 flex items-center gap-3 rounded-xl border-2 border-slate-300 bg-white p-2">
            <div className="flex-1"><div className="text-lg font-extrabold">{v.tipo === 'talla' ? `Talla ${v.etiqueta}` : v.etiqueta}</div><div className="text-slate-600">Hay {fmtCant(stockDep[v.id] || 0)} {telas ? 'm' : 'pares'}</div></div>
            <input className="input !w-28" inputMode="decimal" placeholder="+0" value={extra[v.id] || ''} onChange={(e) => setExtra({ ...extra, [v.id]: e.target.value })} />
          </div>
        ))}
        <Campo etiqueta={telas ? 'Agregar un rollo nuevo (nombre)' : 'Agregar una talla nueva'}><input className="input" value={nuevaTalla} onChange={(e) => setNuevaTalla(e.target.value)} placeholder={telas ? 'Ej. Rollo 4' : 'Ej. 46'} /></Campo>
        <p className="mb-3 text-sm text-slate-600">Precio actual: {bs(existente?.precio_venta)}. Después de crearla, agrega sus existencias aquí.</p>
      </>)}
      <button className="btn btn-primario btn-grande" disabled={ocupado} onClick={guardar}>Guardar</button>
      {!nuevo && <button className="btn btn-secundario btn-grande mt-3" onClick={async () => { if (window.confirm('¿Quitar este producto de la lista? (el historial se conserva)')) { await archivarProducto({ id, activo: false }); nav('/mercaderia') } }}><Archive />Quitar de la lista</button>}
    </Pantalla>
  )
}
