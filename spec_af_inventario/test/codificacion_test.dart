import 'package:flutter_test/flutter_test.dart';
import 'package:spec_af_inventario/core/utils/codificacion.dart';

void main() {
  const cfg = ConfigCodificacion();

  test('config por defecto: 3-2-2-2-2 = 11 dígitos, impreso de 15 caracteres', () {
    expect(cfg.total, 11);
    expect(cfg.totalImpreso, 15);
    expect(cfg.validar(), isNull);
  });

  test('config que excede 15 caracteres impresos (11 dígitos) es inválida', () {
    expect(const ConfigCodificacion(lenCorr: 3).validar(), isNotNull);
    expect(const ConfigCodificacion(lenAmb: 0).validar(), isNotNull);
    // se puede redistribuir mientras sumen 11
    expect(const ConfigCodificacion(lenEdif: 2, lenAmb: 2, lenCta: 2, lenAux: 2, lenCorr: 3).validar(), isNull);
  });

  test('genera código con ceros a la izquierda y lo imprime con guiones y punto (≤15)', () {
    final c = Codificador.generar(codEdif: '25', codAmb: '2', codCta: '35', codAux: '21', correlativo: 1, cfg: cfg);
    expect(c, '02502352101');
    final f = Codificador.formatear(codEdif: '025', codAmb: '02', codCta: '35', codAux: '21', codigoAf: c);
    expect(f, '025-02-35.21-01');
    expect(f.length, 15);
  });

  test('rechaza segmentos que exceden su longitud o no numéricos', () {
    expect(() => Codificador.generar(codEdif: '1050', codAmb: '1', codCta: '1', codAux: '1', correlativo: 1, cfg: cfg), throwsA(isA<CodificacionException>()));
    expect(() => Codificador.generar(codEdif: 'A1', codAmb: '1', codCta: '1', codAux: '1', correlativo: 1, cfg: cfg), throwsA(isA<CodificacionException>()));
  });

  test('rechaza correlativo fuera de rango', () {
    expect(() => Codificador.generar(codEdif: '1', codAmb: '1', codCta: '1', codAux: '1', correlativo: 100, cfg: cfg), throwsA(isA<CodificacionException>()));
    expect(Codificador.generar(codEdif: '1', codAmb: '1', codCta: '1', codAux: '1', correlativo: 99, cfg: cfg).length, 11);
  });
}
