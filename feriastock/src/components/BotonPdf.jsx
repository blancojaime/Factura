import { useState } from 'react'
import { FileDown } from 'lucide-react'
import { compartirPdf } from '../pdf/cargar'

// Botón grande "Descargar / Enviar PDF": comparte por WhatsApp si el celular puede; si no, descarga.
export default function BotonPdf({ generar, nombre, titulo, texto }) {
  const [formato, setFormato] = useState('a4')
  const [msg, setMsg] = useState('')
  const [ocupado, setOcupado] = useState(false)
  const accion = async () => {
    setOcupado(true); setMsg('')
    try {
      const r = await compartirPdf(await generar(formato), `${nombre}-${formato}.pdf`, { titulo, texto })
      setMsg(r === 'descargado' ? 'PDF descargado en tu celular' : r === 'compartido' ? 'PDF enviado' : '')
    } catch (e) { setMsg('No se pudo crear el PDF: ' + e.message) }
    setOcupado(false)
  }
  return (
    <div className="my-3">
      <div className="mb-2 grid grid-cols-2 gap-2" role="group" aria-label="Formato del PDF">
        {[['a4', 'Hoja A4'], ['ticket', 'Ticket']].map(([v, t]) => (
          <button key={v} type="button" onClick={() => setFormato(v)} className={`btn ${formato === v ? 'btn-primario' : 'btn-secundario'}`}>{t}</button>
        ))}
      </div>
      <button className="btn btn-primario btn-grande" disabled={ocupado} onClick={accion}><FileDown size={26} />Descargar / Enviar PDF</button>
      {msg && <p className="mt-2 text-center font-semibold" role="status">{msg}</p>}
    </div>
  )
}
