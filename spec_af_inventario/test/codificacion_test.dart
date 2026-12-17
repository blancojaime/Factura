import 'package:flutter_test/flutter_test.dart';
import 'package:spec_af_inventario/core/utils/codificacion.dart';

void main() {
  const cfg = ConfigCodificacion();

  test('config por defecto suma exactamente 15', () {
    expect(cfg.total, 15);
    expect(cfg.validar(), isNull);
  });

  test('config que excede 15 es inválida', () {
    expect(const ConfigCodificacion(lenCorr: 6).validar(), isNotNull);
    expect(const ConfigCodificacion(lenAmb: 0).validar(), isNotNull);
  });

  test('genera código de 15 dígitos con ceros a la izquierda', () {
    final c = Codificador.generar(codEdif: '105', codAmb: '2', codCta: '1', codAux: '4', correlativo: 1, cfg: cfg);
    expect(c, '105020100400001');
    expect(c.length, 15);
  });

  test('rechaza segmentos que exceden su longitud o no numéricos', () {
    expect(() => Codificador.generar(codEdif: '1050', codAmb: '1', codCta: '1', codAux: '1', correlativo: 1, cfg: cfg), throwsA(isA<CodificacionException>()));
    expect(() => Codificador.generar(codEdif: 'A1', codAmb: '1', codCta: '1', codAux: '1', correlativo: 1, cfg: cfg), throwsA(isA<CodificacionException>()));
  });

  test('rechaza correlativo fuera de rango', () {
    expect(() => Codificador.generar(codEdif: '1', codAmb: '1', codCta: '1', codAux: '1', correlativo: 100000, cfg: cfg), throwsA(isA<CodificacionException>()));
    expect(Codificador.generar(codEdif: '1', codAmb: '1', codCta: '1', codAux: '1', correlativo: 99999, cfg: cfg).length, 15);
  });
}
