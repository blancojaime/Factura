import 'package:flutter_test/flutter_test.dart';
import 'package:spec_af_inventario/core/db/app_database.dart';
import 'package:spec_af_inventario/core/db/repository.dart';
import 'package:sqflite_common_ffi/sqflite_ffi.dart';

import 'fixtures/esquema_v1.dart';

void main() {
  sqfliteFfiInit();
  test('una base v1 con datos migra a la versión actual y se recodifica a 15 caracteres impresos', () async {
    final v1 = await databaseFactoryFfi.openDatabase(inMemoryDatabasePath,
        options: OpenDatabaseOptions(singleInstance: false, version: 1, onCreate: EsquemaV1.crear));
    await v1.insert('edificios', {'cod_edif': '001', 'descripcion': 'ESCUELA'});
    await v1.insert('ambientes', {'id_edificio': 1, 'cod_amb': '01', 'des_ambiente': 'AULA'});
    await v1.insert('cuentas', {'cod_cta': '01', 'descripcion_cuenta': 'MUEBLES'});
    await v1.insert('aux_cta', {'id_cta': 1, 'cod_aux': '004', 'des_auxiliar': 'SILLAS'});
    await v1.insert('activos_fijos', {
      'id_edificio': 1, 'id_ambiente': 1, 'id_cta': 1, 'id_aux_cta': 1, 'correlativo': 1,
      'codigo_af': '001010100400001', 'descripcion': 'SILLA', 'estado': 'BUENO', 'fecha_registro': '2026-01-01T10:00:00',
    });
    await AppDatabase.migrar(v1, 1, AppDatabase.versionEsquema);

    AppDatabase.instance.usar(v1);
    final repo = Repository(AppDatabase.instance);
    final a = (await repo.activos()).single;
    expect(a['codigo_fmt'], '001-01-01.04-01'); // recodificado: 3-2-2-2-2
    expect((a['codigo_fmt'] as String).length, 15);
    expect(a['uid'], isNotNull); // se asigna UID a los registros antiguos
    expect(a['ficha_completa'], 1); // lo ya registrado se considera completo
    expect(a['fecha_modificacion'], '2026-01-01T10:00:00');
    // y las nuevas funciones operan sobre la base migrada
    await repo.setEntidad((await repo.getEntidad()).copyWith(nombre: 'GAMS'));
    expect((await repo.getEntidad()).nombre, 'GAMS');
    final ids = await repo.crearActivos({'id_edificio': 1, 'id_ambiente': 1, 'id_cta': 1, 'id_aux_cta': 1, 'descripcion': 'SILLA 2', 'estado': 'BUENO'});
    expect(ids, ['00101010402']);
    await AppDatabase.instance.cerrar();
  });
}
