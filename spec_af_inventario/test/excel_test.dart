import 'dart:typed_data';

import 'package:excel/excel.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:spec_af_inventario/core/db/app_database.dart';
import 'package:spec_af_inventario/core/db/repository.dart';
import 'package:spec_af_inventario/core/utils/excel_service.dart';
import 'package:spec_af_inventario/core/utils/paquete_service.dart';
import 'package:sqflite_common_ffi/sqflite_ffi.dart';

Uint8List _xlsx(List<List<Object>> filas) {
  final x = Excel.createExcel();
  final s = x[x.getDefaultSheet()!];
  for (final f in filas) {
    s.appendRow(f.map<CellValue>((v) => v is int ? IntCellValue(v) : TextCellValue('$v')).toList());
  }
  return Uint8List.fromList(x.save()!);
}

void main() {
  sqfliteFfiInit();
  late Repository repo;
  late ExcelService svc;

  setUp(() async {
    final db = await databaseFactoryFfi.openDatabase(
      inMemoryDatabasePath,
      options: OpenDatabaseOptions(
        singleInstance: false,
        version: AppDatabase.versionEsquema,
        onConfigure: (d) => d.execute('PRAGMA foreign_keys = ON'),
        onCreate: AppDatabase.crearEsquema,
      ),
    );
    AppDatabase.instance.usar(db);
    repo = Repository(AppDatabase.instance);
    svc = ExcelService(repo);
  });
  tearDown(() => AppDatabase.instance.cerrar());

  test('importa cuentas y auxiliares (códigos numéricos se rellenan con ceros) y exporta', () async {
    final r1 = await svc.importarCuentas(_xlsx([
      ['cod_cta', 'partida', 'descripcion_partida', 'cuenta', 'descripcion_cuenta'],
      [1, '43100', 'MUEBLES Y ENSERES', '12310', 'MUEBLES DE OFICINA'],
      ['x', '', '', '', 'CODIGO INVALIDO'],
    ]));
    expect(r1, contains('1 nuevos'));
    expect(r1, contains('1 filas con error'));

    final r2 = await svc.importarAuxiliares(_xlsx([
      ['cod_cta', 'cod_aux', 'des_auxiliar'],
      [1, 4, 'SILLAS'],
      [9, 1, 'HUERFANO'],
    ]));
    expect(r2, contains('1 nuevos'));
    expect(r2, contains('no existe'));

    final cta = (await repo.cuentas()).single;
    expect(cta['cod_cta'], '01');
    expect((await repo.auxiliares(cta['id_cta'] as int)).single['cod_aux'], '004');

    final e = await repo.guardarEdificio({'cod_edif': '1', 'descripcion': 'ALCALDIA'});
    final m = await repo.guardarAmbiente({'id_edificio': e, 'cod_amb': '1', 'des_ambiente': 'OFICINA'});
    final x = (await repo.auxiliares(cta['id_cta'] as int)).single;
    await repo.crearActivos({
      'id_edificio': e, 'id_ambiente': m, 'id_cta': cta['id_cta'], 'id_aux_cta': x['id_aux_cta'],
      'descripcion': 'SILLA', 'estado': 'BUENO', 'cantidad': 2, 'costo_unit': 150.5,
    });

    final libro = (await PaqueteService(repo).construirLibro()).libro;
    final leido = Excel.decodeBytes(libro.save()!);
    expect(leido.tables.keys, containsAll(['AUXILIAR', 'EDIFICIOS', 'AMBIENTES', 'CUENTAS', 'AUX_CTA', 'CONFIG']));
    final fila = leido.tables['AUXILIAR']!.rows[1];
    expect(fila[0]!.value.toString(), '001-01-01004-01'); // CODIGO_AF con separadores
    expect(fila[1]!.value.toString(), '001010100401'); // CODIGO_NUM (solo dígitos)
    expect(fila[0]!.value.toString().length, 15); // impreso: 15 caracteres
  });
}
