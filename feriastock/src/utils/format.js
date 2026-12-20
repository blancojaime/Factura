// Formato boliviano: 1.250,00  ·  2,5 metros
export const r2 = (n) => Math.round((Number(n) + Number.EPSILON) * 100) / 100

export function fmt(n, dec = 2) {
  const v = Number(n) || 0
  const [ent, decimales] = Math.abs(v).toFixed(dec).split('.')
  const miles = ent.replace(/\B(?=(\d{3})+(?!\d))/g, '.')
  const negativo = v < 0 && Number(Math.abs(v).toFixed(dec)) !== 0
  return (negativo ? '-' : '') + miles + (dec > 0 ? ',' + decimales : '')
}

export const bs = (n) => 'Bs. ' + fmt(n)

// Cantidades: pares enteros ("12") o metros con coma ("2,5")
export function fmtCant(n) {
  const v = Number(n) || 0
  if (Number.isInteger(v)) return fmt(v, 0)
  return fmt(v, 2).replace(/0+$/, '').replace(/,$/, '')
}

// Lo que escribe la persona ("2,5" o "1.250,50" o "2.5") -> número
export function parseNum(texto) {
  let t = String(texto ?? '').trim().replace(/\s/g, '').replace(/^Bs\.?/i, '')
  if (!t) return NaN
  if (t.includes(',')) t = t.replace(/\./g, '').replace(',', '.')
  const n = Number(t)
  return Number.isFinite(n) ? n : NaN
}

const TZ = 'America/La_Paz'
export function hoy(d = new Date()) {
  return new Intl.DateTimeFormat('en-CA', { timeZone: TZ, year: 'numeric', month: '2-digit', day: '2-digit' }).format(d)
}
export function diasAtras(n) {
  const d = new Date(); d.setDate(d.getDate() - n); return hoy(d)
}
const MESES = ['enero','febrero','marzo','abril','mayo','junio','julio','agosto','septiembre','octubre','noviembre','diciembre']
export function fechaLarga(iso) {
  const [y, m, d] = iso.split('-').map(Number)
  return `${d} de ${MESES[m - 1]} de ${y}`
}
export function fechaCorta(iso) {
  const [y, m, d] = iso.split('-')
  return `${d}/${m}/${y}`
}
export function horaLocal(isoTs) {
  return new Intl.DateTimeFormat('es-BO', { timeZone: TZ, hour: '2-digit', minute: '2-digit', hour12: false }).format(new Date(isoTs))
}
export const ahora = () => new Date().toISOString()

// Teléfono boliviano para WhatsApp: 8 dígitos -> 591XXXXXXXX
export function telWhatsApp(celular) {
  const d = String(celular || '').replace(/\D/g, '')
  return d.length === 8 ? '591' + d : d
}
