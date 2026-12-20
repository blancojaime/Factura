import { useState } from 'react'
import { Receipt, Plus } from 'lucide-react'
import { useAuth } from '../../auth/AuthContext'
import { db } from '../../db/local'
import { useLive } from '../../hooks/estado'
import { registrarGasto } from '../../db/operaciones'
import { Pantalla, Hoja, Campo, FotoInput, Chips, Aviso, Vacio } from '../../components/ui'
import { bs, hoy, parseNum, horaLocal } from '../../utils/format'

const RAPIDOS = ['Almuerzo', 'Flete', 'Bolsas', 'Cargadores', 'Otro']

export function FormGasto({ perfil, onListo }) {
  const [concepto, setConcepto] = useState('Almuerzo'), [otro, setOtro] = useState(''), [monto, setMonto] = useState('')
  const [foto, setFoto] = useState(null), [error, setError] = useState('')
  const guardar = async () => {
    const nombre = concepto === 'Otro' ? otro : concepto
    const m = parseNum(monto)
    if (!nombre.trim()) return setError('Escribe en qué se gastó')
    if (!(m > 0)) return setError('Escribe el monto')
    await registrarGasto({ perfil, concepto: nombre, monto: m, foto })
    onListo()
  }
  return (<>
    {error && <Aviso tipo="error">{error}</Aviso>}
    <div className="mb-3"><Chips valor={concepto} onChange={setConcepto} opciones={RAPIDOS.map((r) => ({ v: r, t: r }))} /></div>
    {concepto === 'Otro' && <Campo etiqueta="¿En qué gastaste?"><input className="input" value={otro} onChange={(e) => setOtro(e.target.value)} /></Campo>}
    <Campo etiqueta="Monto (Bs.)"><input className="input" inputMode="decimal" value={monto} onChange={(e) => setMonto(e.target.value)} /></Campo>
    <FotoInput etiqueta="Foto del recibo (opcional)" onBlob={setFoto} />
    <button className="btn btn-primario btn-grande" onClick={guardar}>Guardar gasto</button>
  </>)
}

export default function Gastos() {
  const { perfil } = useAuth()
  const [abierta, setAbierta] = useState(false)
  const lista = useLive(async () => (await db.gastos.where('fecha').equals(hoy()).toArray()).filter((g) => g.vendedor_id === perfil.id).reverse(), [], [])
  const total = lista.reduce((a, g) => a + g.monto, 0)
  return (
    <Pantalla titulo="Gastos de hoy">
      <div className="mb-3 rounded-2xl bg-red-100 p-4 text-center"><div className="font-bold">Total gastado hoy</div><div className="text-3xl font-extrabold text-peligro">{bs(total)}</div></div>
      <button className="btn btn-primario btn-grande mb-4" onClick={() => setAbierta(true)}><Plus />Anotar un gasto</button>
      {lista.length === 0 && <Vacio icono={Receipt}>Aún no anotaste gastos hoy.</Vacio>}
      {lista.map((g) => (
        <div key={g.id} className="mb-2 flex items-center justify-between rounded-2xl border-2 border-slate-300 bg-white p-3">
          <div><div className="text-lg font-extrabold">{g.concepto}</div><div className="text-slate-600">{horaLocal(g.creado_en)}{g.foto_path ? ' · con recibo' : ''}</div></div>
          <div className="text-xl font-extrabold text-peligro">{bs(g.monto)}</div>
        </div>
      ))}
      <Hoja abierta={abierta} onCerrar={() => setAbierta(false)} titulo="Nuevo gasto">
        <FormGasto perfil={perfil} onListo={() => setAbierta(false)} />
      </Hoja>
    </Pantalla>
  )
}
