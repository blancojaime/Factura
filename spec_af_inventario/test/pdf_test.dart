import 'dart:io';

import 'package:flutter_test/flutter_test.dart';
import 'package:spec_af_inventario/core/db/repository.dart';
import 'package:spec_af_inventario/core/models/entidad.dart';
import 'package:spec_af_inventario/core/pdf/acta_visita_pdf.dart';
import 'package:spec_af_inventario/core/pdf/etiquetas_pdf.dart';
import 'package:spec_af_inventario/core/pdf/reporte_asignacion.dart';

Fila _a(int i, String amb, String aux) => {
      'codigo_fmt': '105-0$i-03.0${i + 4}-0000$i',
      'des_edificio': 'ESTABLECIMIENTO DE SALUD SATELITE COCOYO',
      'des_ambiente': amb,
      'des_auxiliar': aux,
    };

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();
  final logo = File('docs/ejemplos/logo_ejemplo.png').readAsBytesSync();
  const cfg = ConfigEntidad(
    nombre: 'Gobierno Autónomo Municipal de Sorata',
    sigla: 'GAMS',
    ejecutora: 'Consultora Ejemplo SRL',
    pieDireccion: 'La Paz, Calle Ejemplo N° 50',
    pieEmail: 'contacto@ejemplo.bo',
    pieCelular: '70000000',
  );
  final out = Platform.environment['PDF_OUT'];

  test('etiquetas: 30 stickers → 2 páginas, con posición inicial', () async {
    final activos = [for (var i = 1; i <= 30; i++) _a(i % 9 + 1, i % 2 == 0 ? 'SALA DE ESPERA 1' : 'CONSULTORIO 3', i % 3 == 0 ? 'EQUIPO DE CURACION' : 'SILLA')];
    final b = await EtiquetasPdf.generar(activos, cfg, logoBytes: logo);
    expect(String.fromCharCodes(b.take(4)), '%PDF');
    final b2 = await EtiquetasPdf.generar(activos.take(5).toList(), cfg, logoBytes: logo, posicionInicial: 10);
    if (out != null) {
      File('$out/etiquetas.pdf').writeAsBytesSync(b);
      File('$out/etiquetas_pos10.pdf').writeAsBytesSync(b2);
    }
  });

  test('reporte de asignación: pivot y PDF', () async {
    final rows = <Fila>[
      {'ambiente': 'CONSULTORIO 3', 'auxiliar': 'SILLA', 'estado': 'REGULAR', 'n': 2},
      {'ambiente': 'CONSULTORIO 3', 'auxiliar': 'EQUIPO DE PARTO', 'estado': 'DE BAJA', 'n': 2},
      {'ambiente': 'CONSULTORIO 3', 'auxiliar': 'EQUIPO DE RETIRO DE PUNTOS', 'estado': 'DE BAJA', 'n': 1},
      {'ambiente': 'CONSULTORIO 3', 'auxiliar': 'EQUIPO DE RETIRO DE PUNTOS', 'estado': 'REGULAR', 'n': 1},
      {'ambiente': 'DORMITORIO 6', 'auxiliar': 'VELADOR', 'estado': 'BUENO', 'n': 1},
      {'ambiente': 'DORMITORIO 6', 'auxiliar': 'GAVETERO', 'estado': 'REGULAR', 'n': 1},
    ];
    final r = ReporteAsignacion.construir(rows);
    expect(r.estados, ['BUENO', 'DE BAJA', 'REGULAR']);
    final tot = r.filas.last;
    expect(tot.general, isTrue);
    expect(tot.total, 8);
    expect(tot.porEstado, {'BUENO': 1, 'DE BAJA': 3, 'REGULAR': 4});
    final sub = r.filas.firstWhere((f) => f.ambiente == 'Total CONSULTORIO 3');
    expect(sub.total, 6);
    final b = await ReporteAsignacionPdf.generar([(nombre: 'Establecimiento de Salud Itulaya', filas: rows)], cfg);
    expect(String.fromCharCodes(b.take(4)), '%PDF');
    if (out != null) File('$out/asignacion.pdf').writeAsBytesSync(b);
  });

  test('acta de visita', () async {
    final b = await ActaVisitaPdf.generar(
      cfg: cfg,
      edificio: 'ESTABLECIMIENTO DE SALUD COCOYO',
      sectorTipo: 'Establecimiento de Salud',
      fecha: DateTime(2026, 12, 17),
      ambientes: [
        {'cod_amb': '01', 'des_ambiente': 'SALA DE ESPERA', 'cantidad': 8, 'responsable': 'Juana Quispe'},
        {'cod_amb': '02', 'des_ambiente': 'FARMACIA', 'cantidad': 5, 'responsable': 'Pedro Mamani'},
      ],
      firmantes: const [Firmante('Juana Quispe', 'Directora'), Firmante('Luis Flores', 'Inventariador')],
      logoEntidadBytes: logo,
      logoEjecutoraBytes: logo,
    );
    expect(String.fromCharCodes(b.take(4)), '%PDF');
    if (out != null) File('$out/acta.pdf').writeAsBytesSync(b);
  });
}
