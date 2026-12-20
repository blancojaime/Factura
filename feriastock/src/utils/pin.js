// Verificación de la clave del dueño SIN internet (PBKDF2-SHA256). Requiere https (crypto.subtle).
const ITER = 200000
const hex = (buf) => [...new Uint8Array(buf)].map((b) => b.toString(16).padStart(2, '0')).join('')
const deHex = (h) => new Uint8Array(h.match(/../g).map((x) => parseInt(x, 16)))

async function derivar(pin, saltHex, iter) {
  if (!globalThis.crypto?.subtle) throw new Error('Este celular necesita conexión segura (https) para validar la clave')
  const base = await crypto.subtle.importKey('raw', new TextEncoder().encode(pin), 'PBKDF2', false, ['deriveBits'])
  const bits = await crypto.subtle.deriveBits({ name: 'PBKDF2', hash: 'SHA-256', salt: deHex(saltHex), iterations: iter }, base, 256)
  return hex(bits)
}

export async function crearVerificador(pin) {
  const salt = hex(crypto.getRandomValues(new Uint8Array(16)))
  return { salt, hash: await derivar(pin, salt, ITER), iter: ITER }
}

export async function verificarPin(pin, v) {
  if (!v) return false
  return (await derivar(pin, v.salt, v.iter)) === v.hash
}
