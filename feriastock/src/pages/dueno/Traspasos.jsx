import { useMemo, useState } from 'react'
import { Plus, ArrowRightLeft, Search, Trash2, Eye } from 'lucide-react'
import { useAuth } from '../../auth/AuthContext'
import { db } from '../../db/local'
import { useLive } from '../../hooks/estado'
import { crearTraspaso, depositoId } from '../../db/operaciones'
import { datosPdfTraspaso, existenciasDe } from '../../db/consultas'
import { pdfTraspaso } from '../../pdf/cargar'
import BotonPdf from '../../components/BotonPdf'
import { Pantalla, Hoja, Campo, FotoProducto, Aviso, Vacio, Chips } from '../../components/ui'
import { fmtCant, parseNum, fechaCorta } from '../../utils/format'

export default function Traspasos() {
  const { perfil } = useAuth()
  const [modo, setModo] = useState('lista')        // lista | nuevo
  const [notaPdf, setNotaPdf] = useState(null)
  const [vista, setVista] = useState('traspasos'), [puestoVer, setPuestoVer] = useState('')
  const dep = useLive(() => depositoId(), [])
  const puestos = useLive(async () => (await db.almacenes.toArray()).filter((a) => a.tipo === 'puesto' && a.activo !== false), [], [])
  const lista = useLive(async () => (await db.traspasos.toArray()).sort((a, b) => (b.creado_en || '').localeCompare(a.creado_en || '')), [], [])
  const nombres = useLive(async () => Object.fromEntries((await db.almacenes.toArray()).map((a) => [a.id, a.nombre])), [], {})
  const quedo = useLive(() => (puestoVer ? existenciasDe(puestoVer) : []), [puestoVer], [])

  const abrirNota = async (t) => setNotaPdf({ t, datos: await datosPdfTraspaso(t, perfil.negocio?.nombre || 'FeriaStock') })

  if (modo === 'nuevo') return <NuevoTraspaso perfil={perfil} dep={dep} puestos={puestos} onCancelar={() => setModo('lista')} onListo={(t) => { setModo('lista'); abrirNota(t) }} />

  return (
    <Pantalla titulo="Traspasos" atras="/mas" accion={<button className="btn btn-primario" onClick={() => setModo('nuevo')}><Plus />Nuevo</button>}>
      <div className="mb-3"><Chips valor={vista} onChange={setVista} opciones={[{ v: 'traspasos', t: 'Enviados' }, { v: 'puesto', t: 'Qué hay en un puesto' }]} /></div>
      {vista === 'traspasos' && (<>
        {lista.length === 0 && <Vacio icono={ArrowRightLeft}>Aún no hiciste traspasos.</Vacio>}
        {lista.map((t) => (
          <div key={t.id} className="mb-2 flex items-center justify-between rounded-2xl border-2 border-slate-300 bg-white p-3">
            <div><div className="text-lg font-extrabold">{nombres[t.origen_id]} → {nombres[t.destino_id]}</div><div className="text-slate-600">{fechaCorta(t.fecha)}{t.nota ? ` · ${t.nota}` : ''}</div></div>
            <button className="btn btn-secundario" onClick={() => abrirNota(t)}><Eye size={22} />Nota</button>
          </div>
        ))}
      </>)}
      {vista === 'puesto' && (<>
        <Campo etiqueta="Elige el puesto"><select className="input" value={puestoVer} onChange={(e) => setPuestoVer(e.target.value)}><option value="">— Elegir —</option>{puestos.map((p) => <option key={p.id} value={p.id}>{p.nombre}</option>)}</select></Campo>
        {puestoVer && quedo.length === 0 && <p className="text-slate-600">Ese puesto no tiene mercadería.</p>}
        {quedo.map((x) => (
          <div key={x.variante.id} className="mb-2 flex items-center gap-3 rounded-2xl border-2 border-slate-300 bg-white p-2">
            <FotoProducto path={x.producto.foto_path} className="h-14 w-14 rounded-xl" />
            <div className="flex-1"><div className="font-extrabold">{x.producto.nombre}</div><div className="text-slate-600">{x.variante.tipo === 'talla' ? `Talla ${x.variante.etiqueta}` : x.variante.etiqueta}</div></div>
            <div className="text-xl font-extrabold">{fmtCant(x.cantidad)}{x.producto.unidad === 'metro' ? ' m' : ''}</div>
          </div>
        ))}
      </>)}
      <Hoja abierta={!!notaPdf} onCerrar={() => setNotaPdf(null)} titulo="Nota de traspaso">
        {notaPdf && (<>
          <p className="mb-2 text-lg font-bold">{notaPdf.datos.origen} → {notaPdf.datos.destino} · {fechaCorta(notaPdf.datos.fecha)}</p>
          {notaPdf.datos.items.map((i, k) => <div key={k} className="flex justify-between border-b py-2"><span>{i.producto} · {i.detalle}</span><b>{fmtCant(i.cantidad)}{i.unidad === 'metro' ? ' m' : ''}</b></div>)}
          <BotonPdf generar={(f) => pdfTraspaso(notaPdf.datos, f)} nombre={`traspaso-${notaPdf.t.fecha}`} titulo="Nota de traspaso" texto={`Traspaso a ${notaPdf.datos.destino} · ${notaPdf.t.fecha}`} />
        </>)}
      </Hoja>
    </Pantalla>
  )
}

function NuevoTraspaso({ perfil, dep, puestos, onCancelar, onListo }) {
  const [destino, setDestino] = useState(''), [q, setQ] = useState(''), [carrito, setCarrito] = useState([]), [sel, setSel] = useState(null), [nota, setNota] = useState(''), [error, setError] = useState('')
  const items = useLive(async () => {
    if (!dep) return []
    const stock = (await db.stock.where('almacen_id').equals(dep).toArray()).filter((s) => s.cantidad > 0)
    const vars = await db.variantes.bulkGet(stock.map((s) => s.variante_id))
    const por = {}
    stock.forEach((s, i) => { const v = vars[i]; if (v) (por[v.producto_id] ||= []).push({ ...v, cantidad: s.cantidad }) })
    const prods = await db.productos.bulkGet(Object.keys(por))
    return prods.filter((p) => p?.activo).map((p) => ({ ...p, vars: por[p.id].sort((a, b) => a.etiqueta.localeCompare(b.etiqueta, 'es', { numeric: true })) }))
  }, [dep], [])
  const lista = useMemo(() => items.filter((p) => p.nombre.toLowerCase().includes(q.toLowerCase())), [items, q])
  const reservado = (vid) => carrito.filter((c) => c.variante_id === vid).reduce((a, c) => a + c.cantidad, 0)

  const confirmar = async () => {
    if (!destino) return setError('Elige a qué puesto envías')
    if (!carrito.length) return setError('Agrega al menos un producto')
    const t = await crearTraspaso({ perfil, destino_id: destino, items: carrito.map(({ variante_id, cantidad }) => ({ variante_id, cantidad })), nota })
    onListo(t)
  }
  return (
    <Pantalla titulo="Nuevo traspaso" atras={false} accion={<button className="btn btn-secundario" onClick={onCancelar}>Cancelar</button>}>
      {error && <Aviso tipo="error">{error}</Aviso>}
      <Campo etiqueta="¿A qué puesto lo envías?">
        <select className="input" value={destino} onChange={(e) => setDestino(e.target.value)}><option value="">— Elegir —</option>{puestos.map((p) => <option key={p.id} value={p.id}>{p.nombre}</option>)}</select>
      </Campo>
      {puestos.length === 0 && <Aviso tipo="alerta">Primero crea un puesto en Más → Puestos y vendedores.</Aviso>}
      <div className="relative mb-3"><Search className="absolute left-3 top-3.5 text-slate-500" /><input className="input !pl-11" placeholder="Buscar en el depósito" value={q} onChange={(e) => setQ(e.target.value)} /></div>
      <div className="grid grid-cols-3 gap-2">
        {lista.map((p) => (
          <button key={p.id} className="overflow-hidden rounded-xl border-2 border-slate-300 bg-white text-left" onClick={() => setSel(p)}>
            <FotoProducto path={p.foto_path} className="h-24 w-full" /><div className="truncate p-1 text-sm font-bold">{p.nombre}</div>
          </button>
        ))}
      </div>
      {carrito.length > 0 && (<>
        <h2 className="mb-2 mt-4 text-xl font-extrabold">Vas a enviar</h2>
        {carrito.map((c, i) => (
          <div key={i} className="mb-2 flex items-center justify-between rounded-xl border-2 border-slate-300 bg-white p-2">
            <span className="font-bold">{c.nombre} · {c.etiqueta}</span><span className="flex items-center gap-2 text-lg font-extrabold">{fmtCant(c.cantidad)}{c.unidad === 'metro' ? ' m' : ''}
              <button className="btn btn-secundario !px-3" aria-label="Quitar" onClick={() => setCarrito(carrito.filter((_, j) => j !== i))}><Trash2 size={20} /></button></span>
          </div>
        ))}
        <Campo etiqueta="Nota (opcional)"><input className="input" value={nota} onChange={(e) => setNota(e.target.value)} /></Campo>
        <button className="btn btn-primario btn-grande" onClick={confirmar}>Confirmar traspaso</button>
      </>)}
      {sel && <Cantidades prod={sel} reservado={reservado} onCerrar={() => setSel(null)} onAgregar={(filas) => { setCarrito([...carrito, ...filas]); setSel(null); setError('') }} />}
    </Pantalla>
  )
}

function Cantidades({ prod, reservado, onCerrar, onAgregar }) {
  const [q, setQ] = useState({}), [error, setError] = useState('')
  const ok = () => {
    const filas = []
    for (const v of prod.vars) {
      const n = parseNum(q[v.id]); if (!n) continue
      if (n > v.cantidad - reservado(v.id) + 0.0001) return setError(`De ${v.etiqueta} solo hay ${fmtCant(v.cantidad - reservado(v.id))}`)
      filas.push({ variante_id: v.id, cantidad: n, nombre: prod.nombre, etiqueta: v.etiqueta, unidad: prod.unidad })
    }
    if (!filas.length) return setError('Escribe cuántos envías')
    onAgregar(filas)
  }
  return (
    <Hoja abierta onCerrar={onCerrar} titulo={prod.nombre}>
      {error && <Aviso tipo="error">{error}</Aviso>}
      {prod.vars.map((v) => (
        <div key={v.id} className="mb-2 flex items-center gap-3 rounded-xl border-2 border-slate-300 p-2">
          <div className="flex-1"><div className="text-lg font-extrabold">{v.tipo === 'talla' ? `Talla ${v.etiqueta}` : v.etiqueta}</div><div className="text-slate-600">Hay {fmtCant(v.cantidad - reservado(v.id))}{prod.unidad === 'metro' ? ' m' : ''}</div></div>
          <input className="input !w-28" inputMode="decimal" placeholder="0" value={q[v.id] || ''} onChange={(e) => setQ({ ...q, [v.id]: e.target.value })} />
        </div>
      ))}
      <button className="btn btn-primario btn-grande mt-2" onClick={ok}>Agregar al traspaso</button>
    </Hoja>
  )
}
