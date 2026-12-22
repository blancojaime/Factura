import 'dart:io';

import 'package:excel/excel.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:spec_af_inventario/core/db/almacen_repository.dart';
import 'package:spec_af_inventario/core/db/app_database.dart';
import 'package:spec_af_inventario/core/db/repository.dart';
import 'package:spec_af_inventario/core/models/ficha_tecnica.dart';
import 'package:spec_af_inventario/core/seguridad/auth_service.dart';
import 'package:spec_af_inventario/core/seguridad/licencia_service.dart';
import 'package:spec_af_inventario/core/utils/codificacion.dart';
import 'package:spec_af_inventario/core/utils/excel_service.dart';
import 'package:sqflite_common_ffi/sqflite_ffi.dart';

void main() {
  sqfliteFfiInit();
  late Repository repo;
  late int e1, a1, c1, x1;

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
    e1 = await repo.guardarEdificio({'cod_edif': '25', 'descripcion': 'ALCALDIA', 'responsable': 'ANA PEREZ', 'cargo': 'ALCALDESA'});
    a1 = await repo.guardarAmbiente({'id_edificio': e1, 'cod_amb': '2', 'des_ambiente': 'OFICINA'});
    c1 = await repo.guardarCuenta({'cod_cta': '35', 'descripcion_cuenta': 'MUEBLES'});
    x1 = await repo.guardarAuxiliar({'id_cta': c1, 'cod_aux': '21', 'des_auxiliar': 'SILLAS'});
  });

  tearDown(() => AppDatabase.instance.cerrar());

  Map<String, Object?> ficha([int? aux]) => {
        'id_edificio': e1, 'id_ambiente': a1, 'id_cta': c1, 'id_aux_cta': aux ?? x1, 'descripcion': 'SILLA', 'estado': 'BUENO',
      };

  group('código impreso', () {
    test('ejemplo del enunciado: 025-02-35021-01 (15 caracteres)', () async {
      final r = await repo.crearActivos(ficha());
      expect(r.single, '025023502101');
      final a = (await repo.activos()).single;
      expect(a['codigo_fmt'], '025-02-35021-01');
      expect((a['codigo_fmt'] as String).length, 15);
    });
  });

  group('auxiliares automáticos', () {
    test('siguiente correlativo dentro de la cuenta', () async {
      expect(await repo.siguienteCodAux(c1), '022');
      final id = await repo.crearAuxiliarAuto(c1, 'MESAS');
      final lista = await repo.auxiliares(c1);
      expect(lista.firstWhere((x) => x['id_aux_cta'] == id)['cod_aux'], '022');
      expect(await repo.siguienteCodAux(c1), '023');
      expect(await repo.siguienteCodCta(), '36');
    });

    test('un auxiliar de vehículo marca la ficha técnica', () async {
      final id = await repo.crearAuxiliarAuto(c1, 'VAGONETA', tipoFicha: kFichaVehiculo);
      final r = await repo.crearActivos(ficha(id));
      expect(r.length, 1);
      final a = (await repo.activos()).single;
      expect(a['tipo_ficha'], kFichaVehiculo);
      expect(camposDe(kFichaVehiculo), isNotEmpty);
      expect(etiquetasFotos(kFichaVehiculo), ['Frente', 'Posterior', 'Lateral derecho', 'Lateral izquierdo']);
    });
  });

  group('eliminar / anular', () {
    test('eliminar antes de imprimir renumera para que queden consecutivos', () async {
      final ids = <int>[];
      for (var i = 0; i < 4; i++) {
        await repo.crearActivos(ficha());
      }
      for (final a in await repo.activos()) {
        ids.add(a['id_activo'] as int);
      }
      await repo.eliminarActivos([ids[0], ids[2]]); // quedan los correlativos 2 y 4 → deben ser 1 y 2
      final restantes = await repo.activos();
      expect(restantes.map((a) => a['codigo_af']).toList(), ['025023502101', '025023502102']);
    });

    test('un sticker impreso NO se elimina: se anula y reserva su correlativo', () async {
      await repo.crearActivos(ficha(), copias: 2);
      final lista = await repo.activos();
      final id1 = lista.first['id_activo'] as int;
      await repo.marcarEtiquetasImpresas([id1]);
      await expectLater(repo.eliminarActivos([id1]), throwsA(isA<CodificacionException>()));
      final nuevo = await repo.anularActivo(id1, 'Sticker dañado o ilegible', usuario: 'admin', reponer: true);
      expect(nuevo, '025-02-35021-03');
      final anulados = await repo.anulados();
      expect(anulados.length, 1);
      expect(anulados.first['motivo_anulacion'], 'Sticker dañado o ilegible');
      // el listado normal oculta el anulado y las estadísticas no lo cuentan
      expect((await repo.activos()).length, 2);
      expect((await repo.estadisticas())['anulados'], 1);
      // el correlativo anulado no se reutiliza
      final sig = await repo.crearActivos(ficha());
      expect(sig.single, '025023502104');
    });
  });

  group('catálogo Excel', () {
    test('plantilla oficial importa cuentas y auxiliares relacionados, con código opcional', () async {
      final bytes = ExcelService.plantillaCatalogo();
      final libro = Excel.decodeBytes(bytes);
      expect(libro.tables.keys, containsAll(['PLAN_DE_CUENTAS', 'AUXILIARES']));
      final msg = await ExcelService(repo).importarCatalogo(bytes);
      expect(msg, contains('Cuentas'));
      final cuentas = await repo.cuentas();
      expect(cuentas.length, greaterThan(1));
      final tipos = (await repo.auxiliaresConCuenta()).map((x) => x['tipo_efectivo']).toSet();
      expect(tipos, containsAll(['VEHICULO', 'INMUEBLE']));
    });
  });

  group('almacén (Unidad de Activos Fijos)', () {
    test('acta del proveedor → ingreso → salida con acta de entrega', () async {
      final alm = AlmacenRepository(repo);
      final a2 = await repo.guardarAmbiente({'id_edificio': e1, 'cod_amb': '5', 'des_ambiente': 'SECRETARIA'});
      final acta = await alm.crearActaProveedor(
        fecha: DateTime(2026, 5, 4),
        proveedor: 'PROVEEDOR SRL',
        items: [ItemRecepcion(idAuxCta: x1, descripcion: 'SILLA EJECUTIVA', cantidad: 3, costoUnit: 450)],
        usuario: 'almacen',
      );
      expect(numeroDoc((await alm.documento(acta))!), 'ACP-0001/2026');
      final ing = await alm.registrarIngreso(idActa: acta, fecha: DateTime(2026, 5, 5), idEdificio: e1, idAmbiente: a1);
      expect(ing.idsActivos.length, 3);
      expect((await alm.existencias()).length, 3);
      await expectLater(alm.registrarIngreso(idActa: acta, fecha: DateTime.now(), idEdificio: e1, idAmbiente: a1), throwsA(isA<CodificacionException>()));
      final sal = await alm.registrarSalida(
        fecha: DateTime(2026, 5, 20),
        idsActivos: ing.idsActivos.take(2).toList(),
        idEdificioDestino: e1,
        idAmbienteDestino: a2,
        unidadSolicitante: 'SECRETARÍA MUNICIPAL',
        receptorNombre: 'LUIS MAMANI',
      );
      expect((await alm.existencias()).length, 1);
      expect((await alm.documento(sal.idActa))!['tipo'], kDocActaUnidad);
      final movidos = (await repo.activos(const ActivoFiltro(idAmbiente: null))).where((a) => a['id_ambiente'] == a2).toList();
      expect(movidos.length, 2);
      expect(movidos.every((a) => a['situacion'] == 'EN_USO' && a['sticker_impreso'] == 0), isTrue);
      // el correlativo se recodifica en el destino sin repetirse
      expect(movidos.map((a) => a['codigo_fmt']).toSet().length, 2);
    });
  });

  group('usuarios y licencia', () {
    test('crear, ingresar, cambiar clave y recuperar', () async {
      final auth = AuthService(AppDatabase.instance);
      expect(await auth.hayUsuarios(), isFalse);
      await auth.crear(usuario: 'jaime', nombre: 'Jaime Blanco', rol: kRolAdmin, clave: 'Clave123');
      expect((await auth.ingresar('jaime', 'Clave123')).esAdmin, isTrue);
      await expectLater(auth.ingresar('jaime', 'mala'), throwsA(isA<AuthException>()));
      final u = await auth.ingresar('jaime', 'Clave123');
      await auth.cambiarClavePropia(u.id, 'Clave123', 'Nueva456');
      expect((await auth.ingresar('jaime', 'Nueva456')).usuario, 'jaime');
      await auth.crear(usuario: 'almacen1', nombre: 'Unidad AF', rol: kRolAlmacen, clave: 'Almacen1');
      final alm = await auth.ingresar('almacen1', 'Almacen1');
      expect(alm.veAlmacen, isTrue);
      expect(alm.veInventario, isFalse);
    });

    test('prueba de 15 días, vencimiento y reloj alterado', () async {
      var hoy = DateTime(2026, 6, 1);
      final svc = LicenciaService(AppDatabase.instance, ahora: () => hoy);
      var e = await svc.estado();
      expect(e.estado, EstadoLicencia.prueba);
      expect(e.diasRestantes, 15);
      hoy = DateTime(2026, 6, 10);
      expect((await svc.estado()).diasRestantes, 6);
      hoy = DateTime(2026, 6, 17);
      expect((await svc.estado()).permiteUsar, isFalse);
    });

    test('código de activación firmado por el generador HTML (Ed25519) se acepta solo en su equipo', () async {
      final f = File('test/fixtures/vector_licencia.txt');
      final codigo = f.readAsStringSync().trim();
      final adb = AppDatabase.instance;
      await (await adb.db).insert('sistema', {'clave': 'id_equipo', 'valor': 'A1B2C3D4E5F6'});
      final svc = LicenciaService(adb, ahora: () => DateTime(2026, 12, 20));
      // código con un carácter cambiado → rechazado
      final malo = '${codigo.substring(0, 5)}${codigo[5] == 'A' ? 'B' : 'A'}${codigo.substring(6)}';
      expect(await svc.activar(malo), isNotNull);
      expect(await svc.activar(codigo), isNull);
      final e = await svc.estado();
      expect(e.estado, EstadoLicencia.activa);
      expect(e.diasRestantes, 365);
      // otro equipo: rechazado
      await (await adb.db).delete('sistema');
      await (await adb.db).insert('sistema', {'clave': 'id_equipo', 'valor': '000000000001'});
      expect(await svc.activar(codigo), contains('otro equipo'));
    });
  });
}
