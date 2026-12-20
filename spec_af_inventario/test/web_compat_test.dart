import 'dart:io';
import 'dart:typed_data';

import 'package:flutter_test/flutter_test.dart';
import 'package:spec_af_inventario/core/db/app_database.dart';
import 'package:spec_af_inventario/core/db/fusion.dart';
import 'package:spec_af_inventario/core/db/repository.dart';
import 'package:spec_af_inventario/core/utils/paquete_service.dart';
import 'package:sqflite_common_ffi/sqflite_ffi.dart';

/// El Excel que exporta JB-Activos Web debe poder consolidarse en la app móvil.
void main() {
  sqfliteFfiInit();
  tearDown(() => AppDatabase.instance.cerrar());
  test('inventario.xlsx de la versión web se importa en la app móvil', () async {
    final db = await databaseFactoryFfi.openDatabase(inMemoryDatabasePath,
        options: OpenDatabaseOptions(singleInstance: false, version: AppDatabase.versionEsquema,
            onConfigure: (d) => d.execute('PRAGMA foreign_keys = ON'), onCreate: AppDatabase.crearEsquema));
    AppDatabase.instance.usar(db);
    final repo = Repository(AppDatabase.instance);
    final bytes = Uint8List.fromList(File('test/fixtures/inventario_web.xlsx').readAsBytesSync());
    final datos = PaqueteService.leerPaquete(bytes);
    expect(datos.activos.length, greaterThan(5));
    final res = await Fusionador(repo).fusionar(datos, aplicarConfig: true);
    expect(res.errores, isEmpty, reason: res.errores.join('\n'));
    expect(res.conflictos, isEmpty);
    expect(res.activosNuevos, datos.activos.length);
    final todos = await repo.activos(const ActivoFiltro(incluirAnulados: true));
    expect(todos.any((a) => a['codigo_fmt'] == '001-01-01.02-01'), isTrue);
    expect(todos.any((a) => a['anulado'] == 1), isTrue);
    expect(todos.any((a) => a['situacion'] == 'EN_USO'), isTrue);
    // Reimportar no duplica
    final r2 = await Fusionador(repo).fusionar(datos, aplicarConfig: false);
    expect(r2.activosNuevos, 0);
  });
}
