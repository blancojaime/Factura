// Compresión en el celular antes de subir: WebP, máx. 800 px de ancho, < 100 KB.
export const MAX_BYTES = 100 * 1024
export const MAX_ANCHO = 800

async function cargar(file) {
  if (typeof createImageBitmap === 'function') {
    try { return await createImageBitmap(file, { imageOrientation: 'from-image' }) } catch { /* sigue */ }
  }
  return new Promise((ok, mal) => {
    const url = URL.createObjectURL(file)
    const img = new Image()
    img.onload = () => { URL.revokeObjectURL(url); ok(img) }
    img.onerror = () => { URL.revokeObjectURL(url); mal(new Error('No se pudo leer la foto')) }
    img.src = url
  })
}

const aBlob = (canvas, tipo, calidad) => new Promise((ok) => canvas.toBlob(ok, tipo, calidad))

// Algunos iPhone no codifican WebP y devuelven PNG: en ese caso usamos JPEG.
async function codificar(canvas, calidad, tipo) {
  const b = await aBlob(canvas, tipo, calidad)
  if (b && b.type === tipo) return b
  return tipo === 'image/webp' ? codificar(canvas, calidad, 'image/jpeg') : b
}

export async function comprimirImagen(file, { maxAncho = MAX_ANCHO, maxBytes = MAX_BYTES } = {}) {
  const img = await cargar(file)
  const w0 = img.width, h0 = img.height
  let ancho = Math.min(maxAncho, w0)
  let ultimo = null
  for (let vuelta = 0; vuelta < 8; vuelta++) {
    const alto = Math.max(1, Math.round((h0 * ancho) / w0))
    const canvas = document.createElement('canvas')
    canvas.width = ancho; canvas.height = alto
    const ctx = canvas.getContext('2d')
    ctx.fillStyle = '#fff'; ctx.fillRect(0, 0, ancho, alto)
    ctx.drawImage(img, 0, 0, ancho, alto)
    for (const q of [0.82, 0.7, 0.58, 0.46, 0.36, 0.28]) {
      const blob = await codificar(canvas, q, 'image/webp')
      ultimo = blob
      if (blob && blob.size <= maxBytes) { img.close?.(); return blob }
    }
    ancho = Math.round(ancho * 0.85)   // aún pesa mucho: achicamos y reintentamos
  }
  img.close?.()
  return ultimo
}

export const extensionDe = (blob) => (blob.type === 'image/jpeg' ? 'jpg' : 'webp')
