import 'dart:io';

import 'package:flutter_test/flutter_test.dart';
import 'package:spec_af_inventario/core/db/app_database.dart';
import 'package:spec_af_inventario/core/db/repository.dart';
import 'package:spec_af_inventario/core/utils/excel_service.dart';
import 'package:sqflite_common_ffi/sqflite_ffi.dart';

void main() {
  sqfliteFfiInit();
  tearDown(() => AppDatabase.instance.cerrar());

  test('los Excel de ejemplo de docs/ejemplos se importan sin errores', () async {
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
    final svc = ExcelService(Repository(AppDatabase.instance));
    final c = await svc.importarCuentas(File('docs/ejemplos/plan_de_cuentas_ejemplo.xlsx').readAsBytesSync());
    final a = await svc.importarAuxiliares(File('docs/ejemplos/auxiliares_ejemplo.xlsx').readAsBytesSync());
    expect(c, 'Cuentas: 7 nuevos, 0 actualizados.');
    expect(a, 'Auxiliares: 20 nuevos, 0 actualizados.');
  });
}
