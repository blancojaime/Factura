// Reportes PDF 100% en el celular (sin internet): jsPDF + jspdf-autotable.
import { jsPDF } from 'jspdf'
import { autoTable } from 'jspdf-autotable'
import { bs, fmt, fmtCant, fechaLarga, fechaCorta } from '../utils/format'

const VERDE = [21, 128, 61], ROJO = [185, 28, 28], GRIS = [71, 85, 105], NEGRO = [15, 23, 42]

// Dibuja con un "pincel" común para A4 (210 mm) y ticket (80 mm). Devuelve la altura usada.
function dibujar(doc, ticket, contenido) {
  const W = doc.internal.pageSize.getWidth()
  const m = ticket ? 4 : 15
  const f = ticket ? { t: 12, n: 8.5, s: 7.5 } : { t: 18, n: 11, s: 9 }
  let y = m + (ticket ? 2 : 4)
  const ctx = {
    W, m, f,
    get y() { return y }, set y(v) { y = v },
    texto(t, o = {}) {
      doc.setFont('helvetica', o.bold ? 'bold' : 'normal'); doc.setFontSize(o.size || f.n)
      doc.setTextColor(...(o.color || NEGRO))
      const x = o.center ? W / 2 : o.right ? W - m : m
      const lineas = doc.splitTextToSize(String(t), W - 2 * m)
      doc.text(lineas, x, y, { align: o.center ? 'center' : o.right ? 'right' : 'left' })
      y += lineas.length * (o.size || f.n) * 0.42 + (o.gap ?? 1.5)
    },
    fila(a, b, o = {}) {
      doc.setFont('helvetica', o.bold ? 'bold' : 'normal'); doc.setFontSize(o.size || f.n)
      doc.setTextColor(...(o.color || NEGRO))
      doc.text(String(a), m, y); doc.text(String(b), W - m, y, { align: 'right' })
      y += (o.size || f.n) * 0.45 + 1.8
    },
    linea() { y += 1; doc.setDrawColor(150); doc.setLineWidth(0.2); doc.line(m, y, W - m, y); y += 5 },
    tabla(cabecera, filas, o = {}) {
      autoTable(doc, {
        startY: y, head: [cabecera], body: filas, theme: 'grid', margin: { left: m, right: m },
        styles: { fontSize: f.s, cellPadding: ticket ? 1 : 2, textColor: NEGRO },
        headStyles: { fillColor: VERDE, textColor: 255 },
        columnStyles: o.columnas || {},
        didParseCell: (h) => {
          const ult = cabecera.length - 1
          if (o.derecha !== false && h.column.index === ult) h.cell.styles.halign = 'right'
          if (o.totalFinal && h.section === 'body' && h.row.index === filas.length - 1) {
            h.cell.styles.fontStyle = 'bold'; h.cell.styles.fillColor = [226, 232, 240]
          }
        },
      })
      y = doc.lastAutoTable.finalY + 7
    },
    salto(n = 3) { y += n },
    firmas(a, b) {
      const mid = W / 2
      doc.setDrawColor(100); doc.setLineWidth(0.3)
      doc.line(m, y, mid - 3, y); doc.line(mid + 3, y, W - m, y)
      y += 4
      doc.setFont('helvetica', 'normal'); doc.setFontSize(f.s); doc.setTextColor(...GRIS)
      doc.text(a, (m + mid - 3) / 2, y, { align: 'center' }); doc.text(b, (mid + 3 + W - m) / 2, y, { align: 'center' })
      y += 4
    },
  }
  contenido(ctx)
  return y
}

// Crea el documento: en ticket se mide primero el contenido para ajustar el largo del papel.
function crear(ticket, contenido) {
  if (!ticket) {
    const doc = new jsPDF({ unit: 'mm', format: 'a4' })
    dibujar(doc, false, contenido)
    return doc
  }
  const prueba = new jsPDF({ unit: 'mm', format: [80, 1000] })
  const alto = dibujar(prueba, true, contenido)
  const doc = new jsPDF({ unit: 'mm', format: [80, Math.max(alto + 8, 60)] })
  dibujar(doc, true, contenido)
  return doc
}

// ------------------------------------------------------------------
// CIERRE DEL DÍA
// d = { negocio, puesto, vendedor, fecha, ventas_efectivo, ventas_qr, ventas_fiado, abonos_efectivo,
//       gastos:[{concepto,monto}], gastos_total, efectivo_esperado, efectivo_entregado }
// ------------------------------------------------------------------
export function pdfCierre(d, formato = 'a4') {
  const ticket = formato === 'ticket'
  const diferencia = Math.round((d.efectivo_entregado - d.efectivo_esperado) * 100) / 100
  const total = d.ventas_efectivo + d.ventas_qr + d.ventas_fiado
  return crear(ticket, (c) => {
    c.texto('CIERRE DEL DÍA', { bold: true, size: c.f.t, center: true, color: VERDE })
    c.texto(d.negocio, { center: true, bold: true })
    c.salto(1)
    c.fila('Puesto:', d.puesto, { bold: true })
    c.fila('Fecha:', ticket ? fechaCorta(d.fecha) : fechaLarga(d.fecha))
    c.fila('Vendedor:', d.vendedor)
    c.linea()

    c.texto('RESUMEN DE VENTAS', { bold: true })
    c.tabla(['Forma de pago', 'Monto'], [
      ['Efectivo', bs(d.ventas_efectivo)],
      ['QR', bs(d.ventas_qr)],
      ['Fiados (por cobrar)', bs(d.ventas_fiado)],
      ['TOTAL VENDIDO', bs(total)],
    ], { totalFinal: true })

    c.texto('GASTOS DEL DÍA', { bold: true })
    if (d.gastos.length) {
      c.tabla(['Concepto', 'Monto'], [
        ...d.gastos.map((g) => [g.concepto, bs(g.monto)]),
        ['TOTAL GASTOS', bs(d.gastos_total)],
      ], { totalFinal: true })
    } else {
      c.texto('Sin gastos registrados.', { color: GRIS })
    }

    c.texto('EFECTIVO', { bold: true })
    c.fila('Ventas en efectivo', bs(d.ventas_efectivo))
    if (d.abonos_efectivo > 0) c.fila('+ Cobros de fiados en efectivo', bs(d.abonos_efectivo))
    c.fila('- Gastos del día', bs(d.gastos_total))
    c.linea()
    c.fila('Efectivo esperado', bs(d.efectivo_esperado), { bold: true })
    c.fila('Efectivo entregado', bs(d.efectivo_entregado), { bold: true })
    c.salto(1)
    const etiqueta = diferencia === 0 ? 'CUADRA EXACTO' : diferencia < 0 ? 'FALTANTE' : 'SOBRANTE'
    c.fila(etiqueta, diferencia === 0 ? bs(0) : bs(Math.abs(diferencia)),
      { bold: true, size: c.f.n + 3, color: diferencia === 0 ? VERDE : diferencia < 0 ? ROJO : [180, 83, 9] })
    c.salto(ticket ? 12 : 22)
    c.firmas('Firma vendedor', 'Firma dueño')
  })
}

// ------------------------------------------------------------------
// NOTA DE TRASPASO
// t = { negocio, origen, destino, fecha, responsable, nota, items:[{producto, detalle, cantidad, unidad}] }
// ------------------------------------------------------------------
export function pdfTraspaso(t, formato = 'a4') {
  const ticket = formato === 'ticket'
  const pares = t.items.filter((i) => i.unidad === 'par').reduce((a, i) => a + i.cantidad, 0)
  const metros = t.items.filter((i) => i.unidad === 'metro').reduce((a, i) => a + i.cantidad, 0)
  return crear(ticket, (c) => {
    c.texto('NOTA DE TRASPASO', { bold: true, size: c.f.t, center: true, color: VERDE })
    c.texto(t.negocio, { center: true, bold: true })
    c.salto(1)
    c.fila('De:', t.origen, { bold: true })
    c.fila('Para:', t.destino, { bold: true })
    c.fila('Fecha:', ticket ? fechaCorta(t.fecha) : fechaLarga(t.fecha))
    c.fila('Preparó:', t.responsable)
    if (t.nota) c.texto('Nota: ' + t.nota, { color: GRIS })
    c.linea()
    c.tabla(['Producto', 'Talla / Rollo', 'Cantidad'],
      t.items.map((i) => [i.producto, i.detalle, `${fmtCant(i.cantidad)} ${i.unidad === 'metro' ? 'm' : i.cantidad === 1 ? 'par' : 'pares'}`]),
      { columnas: { 2: { halign: 'right' } } })
    if (pares) c.fila('Total pares', fmt(pares, 0), { bold: true })
    if (metros) c.fila('Total metros', fmtCant(metros) + ' m', { bold: true })
    c.fila('Renglones', String(t.items.length))
    c.salto(ticket ? 12 : 22)
    c.firmas('Entregó', 'Recibió')
  })
}

// ------------------------------------------------------------------
// Entregar el PDF: compartir (WhatsApp) o descargar
// ------------------------------------------------------------------
export function descargarBlob(blob, nombre) {
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url; a.download = nombre
  document.body.appendChild(a); a.click(); a.remove()
  setTimeout(() => URL.revokeObjectURL(url), 4000)
}

export async function compartirPdf(doc, nombre, { titulo = nombre, texto = '' } = {}) {
  const blob = doc.output('blob')
  const archivo = new File([blob], nombre, { type: 'application/pdf' })
  if (typeof navigator !== 'undefined' && navigator.canShare?.({ files: [archivo] })) {
    try {
      await navigator.share({ files: [archivo], title: titulo, text: texto })
      return 'compartido'
    } catch (e) {
      if (e?.name === 'AbortError') return 'cancelado'   // la persona cerró el menú
      // cualquier otro error: caemos a la descarga normal
    }
  }
  descargarBlob(blob, nombre)
  return 'descargado'
}
