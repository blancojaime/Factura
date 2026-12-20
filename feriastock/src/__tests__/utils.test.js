import { describe, it, expect } from 'vitest'
import { fmt, bs, fmtCant, parseNum, hoy, telWhatsApp, r2 } from '../utils/format'

describe('formato boliviano', () => {
  it('miles con punto y decimales con coma', () => {
    expect(fmt(1250)).toBe('1.250,00')
    expect(fmt(1234567.8)).toBe('1.234.567,80')
    expect(fmt(0)).toBe('0,00')
    expect(fmt(-35.5)).toBe('-35,50')
    expect(bs(1250)).toBe('Bs. 1.250,00')
  })
  it('cantidades: pares y metros', () => {
    expect(fmtCant(12)).toBe('12')
    expect(fmtCant(2.5)).toBe('2,5')
    expect(fmtCant(12.75)).toBe('12,75')
    expect(fmtCant(1500)).toBe('1.500')
  })
  it('interpreta lo que escribe la persona', () => {
    expect(parseNum('2,5')).toBe(2.5)
    expect(parseNum('2.5')).toBe(2.5)
    expect(parseNum('1.250,50')).toBe(1250.5)
    expect(parseNum('Bs. 80')).toBe(80)
    expect(parseNum('')).toBeNaN()
    expect(parseNum('abc')).toBeNaN()
  })
  it('fecha local de Bolivia y teléfono', () => {
    expect(hoy(new Date('2026-12-21T02:00:00Z'))).toBe('2026-12-20')   // 22:00 en La Paz
    expect(telWhatsApp('7123 4567')).toBe('59171234567')
    expect(r2(0.1 + 0.2)).toBe(0.3)
  })
})
