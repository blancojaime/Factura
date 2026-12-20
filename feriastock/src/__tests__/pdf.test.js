import { describe, it, expect } from 'vitest'
import { pdfCierre, pdfTraspaso } from '../pdf/reportes'

const cierre = {
  negocio: 'Calzados Mamani', puesto: 'Puesto 3', vendedor: 'Rosa Quispe', fecha: '2026-12-20',
  ventas_efectivo: 1250, ventas_qr: 300.5, ventas_fiado: 80, abonos_efectivo: 0,
  gastos: [{ concepto: 'Almuerzo', monto: 25 }, { concepto: 'Flete', monto: 40 }], gastos_total: 65,
  efectivo_esperado: 1185, efectivo_entregado: 1100,
}
const traspaso = {
  negocio: 'Calzados Mamani', origen: 'Depósito Central', destino: 'Puesto 3', fecha: '2026-12-20', responsable: 'Juan', nota: 'Feria del domingo',
  items: [
    { producto: 'Zapatilla Nike', detalle: 'Talla 38', cantidad: 3, unidad: 'par' },
    { producto: 'Tela Oxford azul', detalle: 'Rollo 2', cantidad: 12.5, unidad: 'metro' },
  ],
}
const esPdf = (doc) => new TextDecoder().decode(doc.output('arraybuffer').slice(0, 5))

describe('PDF', () => {
  it('cierre A4 y ticket', () => {
    const a4 = pdfCierre(cierre, 'a4'), tk = pdfCierre(cierre, 'ticket')
    expect(esPdf(a4)).toBe('%PDF-'); expect(esPdf(tk)).toBe('%PDF-')
    expect(Math.round(a4.internal.pageSize.getWidth())).toBe(210)
    expect(Math.round(tk.internal.pageSize.getWidth())).toBe(80)
    expect(tk.getNumberOfPages()).toBe(1)
    expect(tk.internal.pageSize.getHeight()).toBeLessThan(250)
  })
  it('cierre con gastos vacíos y sobrante', () => {
    const doc = pdfCierre({ ...cierre, gastos: [], gastos_total: 0, efectivo_entregado: 1500 }, 'a4')
    expect(doc.getNumberOfPages()).toBe(1)
  })
  it('nota de traspaso A4 y ticket', () => {
    expect(esPdf(pdfTraspaso(traspaso, 'a4'))).toBe('%PDF-')
    expect(pdfTraspaso(traspaso, 'ticket').getNumberOfPages()).toBe(1)
  })
})
