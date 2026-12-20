import { useEffect, useState } from 'react'
import { supabase } from '../../lib/supabase'
import { db } from '../../db/local'
import { Pantalla, Aviso } from '../../components/ui'
import { bs } from '../../utils/format'

const TABLAS = { productos: 'un producto', productos_costos: 'el costo de un producto', variantes: 'una talla/rollo', almacenes: 'un puesto', usuarios: 'un usuario', ventas: 'una venta', gastos: 'un gasto', cierres: 'un cierre', solicitudes_anulacion: 'una anulación', detalle_ventas: 'una venta' }
function frase(a, nombre) {
  if (a.accion === 'venta_bajo_minimo') return `${nombre} vendió a ${bs(a.despues?.precio_vendido)} (mínimo ${bs(a.despues?.precio_minimo)})${a.despues?.autorizado_pin ? ' con tu clave' : ' SIN clave'}`
  if (a.tabla === 'solicitudes_anulacion' && a.accion === 'INSERT') return `${nombre} pidió anular una venta: “${a.despues?.motivo}”`
  if (a.tabla === 'solicitudes_anulacion') return `Se ${a.despues?.estado === 'aprobada' ? 'aprobó' : 'rechazó'} una anulación`
  const v = { INSERT: 'creó', UPDATE: 'editó', DELETE: 'borró' }[a.accion]
  return `${nombre} ${v} ${TABLAS[a.tabla] || a.tabla}`
}

export default function Auditoria() {
  const [filas, setFilas] = useState(null), [error, setError] = useState(''), [nombres, setNombres] = useState({})
  useEffect(() => {
    (async () => {
      setNombres(Object.fromEntries((await db.usuarios.toArray()).map((u) => [u.id, u.nombre])))
      const { data, error: e } = await supabase.from('auditoria').select('*').order('creado_en', { ascending: false }).limit(100)
      if (e) setError('Necesitas internet para ver el historial.'); else setFilas(data)
    })()
  }, [])
  return (
    <Pantalla titulo="Historial de cambios" atras="/mas">
      {error && <Aviso tipo="alerta">{error}</Aviso>}
      {filas?.length === 0 && <p>Todavía no hay cambios registrados.</p>}
      {filas?.map((a) => (
        <div key={a.id} className={`mb-2 rounded-xl border-2 bg-white p-3 ${a.accion === 'venta_bajo_minimo' ? 'border-orange-700' : 'border-slate-300'}`}>
          <div className="font-bold">{frase(a, nombres[a.usuario_id] || 'Alguien')}</div>
          <div className="text-sm text-slate-600">{new Date(a.creado_en).toLocaleString('es-BO', { timeZone: 'America/La_Paz' })}</div>
        </div>
      ))}
    </Pantalla>
  )
}
