import 'dart:io';
import 'dart:typed_data';

import 'package:archive/archive.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:spec_af_inventario/core/db/app_database.dart';
import 'package:spec_af_inventario/core/db/fusion.dart';
import 'package:spec_af_inventario/core/db/repository.dart';
import 'package:spec_af_inventario/core/utils/paquete_service.dart';
import 'package:sqflite_common_ffi/sqflite_ffi.dart';

/// Ciclo completo coordinador web → inventariador móvil → coordinador web.
/// La "carpeta de trabajo" la genera JB-Activos Web (fixture); aquí se instala en la app,
/// se trabaja y se produce la "carpeta de entrega" que la web debe reconocer.
///   ENTREGA_OUT=/ruta flutter test test/carpeta_web_test.dart   → además escribe los ZIP de entrega.
Future<Repository> _equipo() async {
  final db = await databaseFactoryFfi.openDatabase(inMemoryDatabasePath,
      options: OpenDatabaseOptions(singleInstance: false, version: AppDatabase.versionEsquema,
          onConfigure: (d) => d.execute('PRAGMA foreign_keys = ON'), onCreate: AppDatabase.crearEsquema));
  AppDatabase.instance.usar(db);
  return Repository(AppDatabase.instance);
}

void main() {
  sqfliteFfiInit();
  tearDown(() => AppDatabase.instance.cerrar());
  final salida = Platform.environment['ENTREGA_OUT'];

  test('la carpeta de trabajo de la web se instala, se trabaja y se entrega', () async {
    final carpeta = PaqueteService.leerPaquete(Uint8List.fromList(File('test/fixtures/carpeta_trabajo_web.xlsx').readAsBytesSync()));
    expect(carpeta.config['plan_cod_inv'], 'INV1');
    expect(carpeta.edificios.length, 1); // solo el edificio asignado
    expect(carpeta.ambientes.length, 3);
    expect(carpeta.cuentas, isNotEmpty);

    for (final inv in ['INV1', 'INV9']) {
      final repo = await _equipo();
      final res = await Fusionador(repo).fusionar(carpeta, aplicarConfig: true);
      expect(res.errores, isEmpty, reason: res.errores.join('\n'));
      expect(res.configAplicada, isTrue);
      final ent = await repo.getEntidad();
      expect(ent.plan['plan_cod_inv'], 'INV1');
      expect(ent.plan['plan_inventariador'], 'María Quispe');
      expect(ent.codInventariador, 'INV1'); // tomado del plan
      expect(ent.nombreInventariador, 'María Quispe');
      if (inv == 'INV9') await repo.setEntidad(ent.copyWith(codInventariador: 'INV9', nombreInventariador: 'Otro equipo'));

      // Continúa los correlativos de lo ya registrado en el aula 1 (2 sillas) y trabaja en el aula 2.
      final ed = (await repo.edificios()).single['id_edificio'] as int;
      final ambs = await repo.ambientes(ed);
      final a1 = ambs.firstWhere((m) => m['cod_amb'] == '01')['id_ambiente'] as int;
      final a2 = ambs.firstWhere((m) => m['cod_amb'] == '02')['id_ambiente'] as int;
      final cta = (await repo.cuentas()).firstWhere((c) => c['cod_cta'] == '01')['id_cta'] as int;
      final aux = (await repo.auxiliares(cta)).firstWhere((x) => x['cod_aux'] == '02')['id_aux_cta'] as int;
      await repo.crearActivos({'id_edificio': ed, 'id_ambiente': a1, 'id_cta': cta, 'id_aux_cta': aux, 'descripcion': 'SILLA NUEVA', 'estado': 'BUENO', 'ficha_completa': 1}, copias: 1);
      await repo.crearActivos({'id_edificio': ed, 'id_ambiente': a2, 'id_cta': cta, 'id_aux_cta': aux, 'descripcion': 'SILLA AULA 2', 'estado': 'REGULAR', 'ficha_completa': 1, 'foto_1': 'fotos/${inv}_prueba.jpg'}, copias: 2);
      final todos = await repo.activos();
      final codigos = todos.map((a) => a['codigo_fmt']).toList()..sort();
      expect(codigos, contains('001-01-01.02-03')); // continuó la numeración (ya existían 01 y 02)
      expect(codigos, contains('001-02-01.02-01'));

      final r = await PaqueteService(repo).construirLibro();
      final bytes = Uint8List.fromList(r.libro.save()!);
      final datos = PaqueteService.leerPaquete(bytes);
      expect(datos.config['cod_inventariador'], inv);
      expect(datos.config['plan_id'], isNotEmpty); // la web identifica la asignación
      expect(datos.activos.length, 5);
      if (salida != null) {
        final zip = Archive()
          ..addFile(ArchiveFile('inventario.xlsx', bytes.length, bytes))
          ..addFile(ArchiveFile('fotos/${inv}_prueba.jpg', 4, [0xFF, 0xD8, 0xFF, 0xD9]));
        File('$salida/entrega_$inv.zip').writeAsBytesSync(ZipEncoder().encode(zip)!);
      }
    }
  });
}
