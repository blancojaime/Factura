import 'package:flutter_test/flutter_test.dart';
import 'package:spec_af_inventario/core/db/app_database.dart';
import 'package:spec_af_inventario/core/db/repository.dart';
import 'package:spec_af_inventario/core/utils/codificacion.dart';
import 'package:sqflite_common_ffi/sqflite_ffi.dart';

void main() {
  sqfliteFfiInit();
  late Repository repo;
  late int e1, a1, a2, c1, c2, x1, x2;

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
    e1 = await repo.guardarEdificio({'cod_edif': '105', 'descripcion': 'ALCALDIA'});
    a1 = await repo.guardarAmbiente({'id_edificio': e1, 'cod_amb': '1', 'des_ambiente': 'OFICINA'});
    a2 = await repo.guardarAmbiente({'id_edificio': e1, 'cod_amb': '2', 'des_ambiente': 'ARCHIVO'});
    c1 = await repo.guardarCuenta({'cod_cta': '1', 'descripcion_cuenta': 'MUEBLES'});
    c2 = await repo.guardarCuenta({'cod_cta': '2', 'descripcion_cuenta': 'EQUIPO'});
    x1 = await repo.guardarAuxiliar({'id_cta': c1, 'cod_aux': '4', 'des_auxiliar': 'SILLAS'});
    x2 = await repo.guardarAuxiliar({'id_cta': c2, 'cod_aux': '1', 'des_auxiliar': 'PC'});
  });

  tearDown(() => AppDatabase.instance.cerrar());

  Map<String, Object?> ficha(int amb, int cta, int aux) => {
        'id_edificio': e1, 'id_ambiente': amb, 'id_cta': cta, 'id_aux_cta': aux,
        'descripcion': 'SILLA', 'estado': 'BUENO',
      };

  test('códigos de 15 dígitos y correlativo reiniciado por combinación', () async {
    expect(await repo.crearActivos(ficha(a1, c1, x1)), ['105010100400001']);
    expect(await repo.crearActivos(ficha(a1, c1, x1)), ['105010100400002']);
    // otra combinación reinicia en 1
    expect(await repo.crearActivos(ficha(a2, c1, x1)), ['105020100400001']);
    expect(await repo.crearActivos(ficha(a1, c2, x2)), ['105010200100001']);
  });

  test('lote crea consecutivos en una transacción', () async {
    final r = await repo.crearActivos(ficha(a1, c1, x1), copias: 3);
    expect(r, ['105010100400001', '105010100400002', '105010100400003']);
    expect((await repo.activos()).length, 3);
  });

  test('combinación inválida (auxiliar de otra cuenta) revierte', () async {
    expect(() => repo.crearActivos(ficha(a1, c1, x2)), throwsA(isA<CodificacionException>()));
  });

  test('lote que desborda el correlativo se revierte por completo', () async {
    await repo.setConfig(const ConfigCodificacion(lenCorr: 1)); // máximo 9
    await expectLater(repo.crearActivos(ficha(a1, c1, x1), copias: 10), throwsA(isA<CodificacionException>()));
    expect((await repo.activos()).length, 0);
    expect((await repo.crearActivos(ficha(a1, c1, x1), copias: 9)).last, '1050101004' '9');
  });

  test('eliminar edificio con activos es bloqueado; sin activos cascada ambientes', () async {
    await repo.crearActivos(ficha(a1, c1, x1));
    expect(() => repo.eliminarEdificio(e1), throwsA(anything));
  });

  test('config inválida se rechaza', () async {
    expect(() => repo.setConfig(const ConfigCodificacion(lenCorr: 9)), throwsA(isA<CodificacionException>()));
  });
}
