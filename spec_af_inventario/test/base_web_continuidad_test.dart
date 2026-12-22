import 'dart:io';
import 'dart:typed_data';

import 'package:archive/archive.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:spec_af_inventario/core/db/app_database.dart';
import 'package:spec_af_inventario/core/db/fusion.dart';
import 'package:spec_af_inventario/core/db/repository.dart';
import 'package:spec_af_inventario/core/utils/paquete_service.dart';
import 'package:sqflite_common_ffi/sqflite_ffi.dart';

/// Continuidad tras la consultoría: la base COMPLETA que exporta la web (ZIP con inventario.xlsx + fotos)
/// se carga en la app móvil y las nuevas codificaciones siguen la numeración sin repetir códigos.
void main() {
  sqfliteFfiInit();
  tearDown(() => AppDatabase.instance.cerrar());

  test('la base completa exportada por la web se carga y la numeración continúa', () async {
    final zip = ZipDecoder().decodeBytes(File('test/fixtures/base_web_completa.zip').readAsBytesSync());
    final xlsx = zip.files.firstWhere((f) => f.name == 'inventario.xlsx');
    final fotos = zip.files.where((f) => f.name.startsWith('fotos/') && f.isFile).length;
    expect(fotos, 2);
    final datos = PaqueteService.leerPaquete(Uint8List.fromList(xlsx.content as List<int>));
    expect(datos.config['len_aux'], '3'); // la web ya trabaja con auxiliar contable de 3 dígitos

    final db = await databaseFactoryFfi.openDatabase(inMemoryDatabasePath,
        options: OpenDatabaseOptions(singleInstance: false, version: AppDatabase.versionEsquema,
            onConfigure: (d) => d.execute('PRAGMA foreign_keys = ON'), onCreate: AppDatabase.crearEsquema));
    AppDatabase.instance.usar(db);
    final repo = Repository(AppDatabase.instance);
    final res = await Fusionador(repo).fusionar(datos, aplicarConfig: true);
    expect(res.errores, isEmpty, reason: res.errores.join('\n'));
    expect(res.conflictos, isEmpty);
    expect(res.activosNuevos, 3);

    final todos = await repo.activos();
    expect(todos.length, 3);
    expect(todos.where((a) => (a['foto_1'] ?? '').toString().isNotEmpty).length, 2); // conserva la referencia a las fotos
    expect(todos.map((a) => a['situacion']).toSet(), {'EN_ALMACEN', 'EN_USO', 'POR_INGRESAR'});
    for (final a in todos) {
      expect(a['codigo_fmt'], matches(RegExp(r'^001-0\d-01002-\d\d$')));
    }
    // continúa la numeración en el mismo ambiente y auxiliar
    final en01 = todos.where((a) => a['cod_amb'] == '01').map((a) => a['correlativo'] as int).reduce((a, b) => a > b ? a : b);
    final ed = (await repo.edificios()).single;
    final amb = (await repo.ambientes(ed['id_edificio'] as int)).firstWhere((m) => m['cod_amb'] == '01');
    final x = todos.first;
    final nuevos = await repo.crearActivos({
      'id_edificio': ed['id_edificio'], 'id_ambiente': amb['id_ambiente'], 'id_cta': x['id_cta'], 'id_aux_cta': x['id_aux_cta'],
      'descripcion': 'SILLA NUEVA', 'estado': 'NUEVO',
    });
    expect(nuevos.single.endsWith((en01 + 1).toString().padLeft(2, '0')), isTrue, reason: nuevos.single);
    final codigos = (await repo.activos()).map((a) => a['codigo_af']).toList();
    expect(codigos.toSet().length, codigos.length); // sin repetidos
  });
}
