import { useState } from 'react'
import { supabase } from '../../lib/supabase'
import { ponerMeta } from '../../db/local'
import { crearVerificador } from '../../utils/pin'
import { Pantalla, Campo, Aviso } from '../../components/ui'

export default function Clave() {
  const [pin, setPin] = useState(''), [pin2, setPin2] = useState(''), [msg, setMsg] = useState(null)
  const guardar = async () => {
    if (!/^\d{6}$/.test(pin)) return setMsg({ t: 'error', x: 'La clave debe tener 6 números' })
    if (pin !== pin2) return setMsg({ t: 'error', x: 'Las dos claves no son iguales' })
    try {
      const v = await crearVerificador(pin)
      const { error } = await supabase.rpc('fs_guardar_verificador', { p_salt: v.salt, p_hash: v.hash, p_iter: v.iter })
      if (error) throw new Error(navigator.onLine ? error.message : 'Necesitas internet para guardar la clave')
      await ponerMeta('verificador', v)
      setPin(''); setPin2(''); setMsg({ t: 'ok', x: 'Clave guardada. Los vendedores la usarán para vender bajo el precio mínimo.' })
    } catch (e) { setMsg({ t: 'error', x: e.message }) }
  }
  return (
    <Pantalla titulo="Clave de autorización" atras="/mas">
      <p className="mb-3">Con esta clave de 6 números, tú autorizas a un vendedor a vender <b>por debajo del precio mínimo</b>. Cada vez que se use quedará anotado en el historial.</p>
      {msg && <Aviso tipo={msg.t}>{msg.x}</Aviso>}
      <Campo etiqueta="Nueva clave"><input className="input" type="password" inputMode="numeric" maxLength={6} value={pin} onChange={(e) => setPin(e.target.value)} /></Campo>
      <Campo etiqueta="Repite la clave"><input className="input" type="password" inputMode="numeric" maxLength={6} value={pin2} onChange={(e) => setPin2(e.target.value)} /></Campo>
      <button className="btn btn-primario btn-grande" onClick={guardar}>Guardar clave</button>
    </Pantalla>
  )
}
