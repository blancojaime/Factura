// Genera las capturas de pantalla del manual renderizando las pantallas reales con datos de ejemplo.
//   CAPTURAS_OUT=/ruta/salida flutter test test/capturas/capturas_test.dart
// Sin CAPTURAS_OUT la prueba se omite.
import 'dart:io';
import 'dart:ui' as ui;

import 'package:flutter/material.dart';
import 'package:flutter/rendering.dart';
import 'package:flutter/services.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:path/path.dart' as p;
import 'package:spec_af_inventario/app_theme.dart';
import 'package:spec_af_inventario/core/db/app_database.dart';
import 'package:spec_af_inventario/core/db/repository.dart';
import 'package:spec_af_inventario/core/models/entidad.dart';
import 'package:spec_af_inventario/core/pdf/acta_visita_pdf.dart';
import 'package:spec_af_inventario/core/pdf/etiquetas_pdf.dart';
import 'package:spec_af_inventario/core/pdf/reporte_asignacion.dart';
import 'package:spec_af_inventario/core/utils/excel_service.dart';
import 'package:spec_af_inventario/features/activos/activo_detalle_screen.dart';
import 'package:spec_af_inventario/features/activos/activo_form.dart';
import 'package:spec_af_inventario/features/activos/activos_screen.dart';
import 'package:spec_af_inventario/features/activos/codificar_screen.dart';
import 'package:spec_af_inventario/features/catalogo/catalogo_screen.dart';
import 'package:spec_af_inventario/features/config/config_screen.dart';
import 'package:spec_af_inventario/features/edificios/ambientes_screen.dart';
import 'package:spec_af_inventario/features/edificios/edificio_form.dart';
import 'package:spec_af_inventario/features/edificios/edificios_screen.dart';
import 'package:spec_af_inventario/features/etiquetas/etiquetas_screen.dart';
import 'package:spec_af_inventario/features/exportar/exportar_screen.dart';
import 'package:spec_af_inventario/features/home/home_screen.dart';
import 'package:spec_af_inventario/features/paquetes/paquetes_screen.dart';
import 'package:spec_af_inventario/features/reportes/reportes_screen.dart';
import 'package:sqflite_common_ffi/sqflite_ffi.dart';

final _out = Platform.environment['CAPTURAS_OUT'];
final _clave = GlobalKey();

Future<void> _fuentes() async {
  final root = Platform.environment['FLUTTER_ROOT'] ?? '/opt/sdk/flutter';
  final dir = '$root/bin/cache/artifacts/material_fonts';
  Future<ByteData> f(String n) async => ByteData.sublistView(File('$dir/$n').readAsBytesSync());
  final roboto = FontLoader('Roboto');
  for (final n in ['Roboto-Regular.ttf', 'Roboto-Medium.ttf', 'Roboto-Bold.ttf', 'Roboto-Italic.ttf', 'Roboto-Light.ttf']) {
    roboto.addFont(f(n));
  }
  await roboto.load();
  // El entorno de prueba no trae fuente monoespaciada: se sustituye por Roboto solo para la captura.
  final mono = FontLoader('monospace')..addFont(f('Roboto-Bold.ttf'));
  await mono.load();
  final iconos = FontLoader('MaterialIcons')..addFont(f('MaterialIcons-Regular.otf'));
  await iconos.load();
}

Future<void> _reposo(WidgetTester t, {int veces = 8}) async {
  for (var i = 0; i < veces; i++) {
    await t.runAsync(() => Future<void>.delayed(const Duration(milliseconds: 120)));
    await t.pump(const Duration(milliseconds: 120));
  }
}

Future<void> _mostrar(WidgetTester t, Widget pantalla) async {
  t.view.physicalSize = const Size(1080, 2200);
  t.view.devicePixelRatio = 2.75;
  await t.pumpWidget(ProviderScope(
    child: RepaintBoundary(key: _clave, child: MaterialApp(debugShowCheckedModeBanner: false, theme: temaSpecAf(), home: pantalla)),
  ));
  await _reposo(t);
}

Future<void> _captura(WidgetTester t, String nombre) async {
  await t.pump(const Duration(milliseconds: 400));
  final b = t.renderObject<RenderRepaintBoundary>(find.byKey(_clave));
  await t.runAsync(() async {
    final img = await b.toImage(pixelRatio: 2);
    final bd = await img.toByteData(format: ui.ImageByteFormat.png);
    File('$_out/$nombre.png').writeAsBytesSync(bd!.buffer.asUint8List());
  });
}

Future<void> _elegir(WidgetTester t, int indiceDropdown, String texto) async {
  await t.tap(find.byType(DropdownButtonFormField<int>).at(indiceDropdown));
  await t.pump(const Duration(milliseconds: 400));
  await t.tap(find.textContaining(texto).last);
  await _reposo(t, veces: 3);
}

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();
  sqfliteFfiInit();
  late Directory docs;
  late Repository repo;
  late int idEdif, idAmb1, idAmb2;

  setUpAll(() async {
    if (_out == null) return;
    Directory(_out!).createSync(recursive: true);
    await _fuentes();
    docs = Directory.systemTemp.createTempSync('spec_af_docs');
    TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger
        .setMockMethodCallHandler(const MethodChannel('plugins.flutter.io/path_provider'), (c) async => docs.path);
    Directory(p.join(docs.path, 'fotos')).createSync(recursive: true);
    Directory(p.join(docs.path, 'config')).createSync(recursive: true);
    for (var i = 1; i <= 3; i++) {
      File('docs/ejemplos/foto_ejemplo_$i.jpg').copySync(p.join(docs.path, 'fotos', 'af_INV1_$i.jpg'));
    }
    File('docs/ejemplos/logo_ejemplo.png').copySync(p.join(docs.path, 'config', 'logo.png'));

    final db = await databaseFactoryFfi.openDatabase(inMemoryDatabasePath,
        options: OpenDatabaseOptions(
          singleInstance: false,
          version: AppDatabase.versionEsquema,
          onConfigure: (d) => d.execute('PRAGMA foreign_keys = ON'),
          onCreate: AppDatabase.crearEsquema,
        ));
    AppDatabase.instance.usar(db);
    repo = Repository(AppDatabase.instance);
    await repo.setEntidad(const ConfigEntidad(
      nombre: 'Gobierno Autónomo Municipal de Sorata',
      sigla: 'GAMS',
      logo: 'config/logo.png',
      logoEjecutora: 'config/logo.png',
      ejecutora: 'Consultora Ejemplo SRL',
      pieDireccion: 'La Paz, Calle Ejemplo N° 50',
      pieEmail: 'contacto@ejemplo.bo',
      pieCelular: '70000000',
      codInventariador: 'INV1',
      nombreInventariador: 'Luis Flores',
    ));
    final svc = ExcelService(repo);
    await svc.importarCuentas(File('docs/ejemplos/plan_de_cuentas_ejemplo.xlsx').readAsBytesSync());
    await svc.importarAuxiliares(File('docs/ejemplos/auxiliares_ejemplo.xlsx').readAsBytesSync());
    idEdif = await repo.guardarEdificio({
      'cod_edif': '105', 'descripcion': 'ESTABLECIMIENTO DE SALUD COCOYO', 'sector': 'SALUD',
      'ubicacion_gps': '-15.775800,-68.640200', 'direccion': 'Comunidad Cocoyo', 'responsable': 'Juana Quispe', 'cargo': 'Directora',
    });
    idAmb1 = await repo.guardarAmbiente({'id_edificio': idEdif, 'cod_amb': '1', 'des_ambiente': 'SALA DE ESPERA 1', 'responsable': 'Juana Quispe'});
    idAmb2 = await repo.guardarAmbiente({'id_edificio': idEdif, 'cod_amb': '2', 'des_ambiente': 'FARMACIA 2', 'responsable': 'Pedro Mamani'});
    await repo.guardarAmbiente({'id_edificio': idEdif, 'cod_amb': '3', 'des_ambiente': 'CONSULTORIO 3', 'responsable': 'Dra. Rosa Condori'});
    final cuentas = {for (final c in await repo.cuentas()) c['cod_cta']: c['id_cta'] as int};
    Future<int> aux(String cta, String cod) async =>
        (await repo.auxiliares(cuentas[cta]!)).firstWhere((x) => x['cod_aux'] == cod)['id_aux_cta'] as int;
    Map<String, Object?> d(int amb, String cta, int a, String desc, int n) =>
        {'id_edificio': idEdif, 'id_ambiente': amb, 'id_cta': cuentas[cta], 'id_aux_cta': a, 'descripcion': desc, 'estado': kEstadoPendiente, 'ficha_completa': 0};
    await repo.crearLote([
      (datos: d(idAmb1, '01', await aux('01', '004'), 'SILLAS', 0), copias: 4),
      (datos: d(idAmb1, '01', await aux('01', '003'), 'MESAS', 0), copias: 2),
      (datos: d(idAmb2, '01', await aux('01', '005'), 'ESTANTES', 0), copias: 2),
      (datos: d(idAmb2, '05', await aux('05', '002'), 'BALANZAS', 0), copias: 1),
    ]);
    // Completa algunas fichas (como tras la visita al ambiente)
    final todos = await repo.activos();
    var i = 0;
    for (final a in todos.take(5)) {
      await repo.actualizarActivo(a['id_activo'] as int, {
        'estado': i == 4 ? 'REGULAR' : 'BUENO', 'material': i < 4 ? 'METAL' : 'MADERA', 'color': 'GRIS', 'marca': 'SIN MARCA',
        'alto': 0.9, 'ancho': 0.5, 'largo': 0.5, 'costo_unit': 250, 'des_responsable': 'Juana Quispe', 'cargo_responsable': 'Directora',
        'foto_1': 'fotos/af_INV1_1.jpg', 'foto_2': 'fotos/af_INV1_2.jpg', 'foto_3': 'fotos/af_INV1_3.jpg', 'ficha_completa': 1, 'sticker_impreso': 0,
      });
      i++;
    }
  });

  tearDownAll(() async {
    if (_out != null) await AppDatabase.instance.cerrar();
  });

  final skip = _out == null ? 'defina CAPTURAS_OUT' : false;

  testWidgets('inicio', (t) async {
    await _mostrar(t, const HomeScreen());
    await _captura(t, '01_inicio');
  }, skip: skip != false);

  testWidgets('configuración', (t) async {
    await _mostrar(t, const ConfigScreen());
    await _captura(t, '02a_config_entidad');
    await t.tap(find.text('Codificación'));
    await _reposo(t, veces: 4);
    await _captura(t, '02b_config_codificacion');
    await t.tap(find.text('Equipo'));
    await _reposo(t, veces: 4);
    await _captura(t, '02c_config_equipo');
  }, skip: skip != false);

  testWidgets('edificios y ambientes', (t) async {
    await _mostrar(t, const EdificiosScreen());
    await _captura(t, '03a_edificios');
    await _mostrar(t, const EdificioForm());
    await _captura(t, '03b_edificio_nuevo');
    final e = (await t.runAsync(() => repo.edificios()))!.first;
    await _mostrar(t, AmbientesScreen(edificio: e));
    await _captura(t, '03c_ambientes');
  }, skip: skip != false);

  testWidgets('catálogo contable', (t) async {
    await _mostrar(t, const CatalogoScreen());
    await t.tap(find.text('MUEBLES Y ENSERES DE OFICINA'));
    await _reposo(t, veces: 4);
    await _captura(t, '04_catalogo');
  }, skip: skip != false);

  testWidgets('codificar ambiente', (t) async {
    await _mostrar(t, const CodificarScreen());
    await _captura(t, '05a_codificar_vacio');
    await _elegir(t, 0, 'ESTABLECIMIENTO DE SALUD COCOYO');
    await _elegir(t, 1, 'CONSULTORIO 3');
    await t.tap(find.text('Agregar'));
    await _reposo(t, veces: 4);
    await _captura(t, '05b_elegir_auxiliar');
    await t.tap(find.textContaining('SILLAS').first);
    await _reposo(t, veces: 3);
    await t.enterText(find.byType(TextField).last, '4');
    await t.tap(find.descendant(of: find.byType(AlertDialog), matching: find.text('Agregar')));
    await _reposo(t, veces: 3);
    await t.tap(find.text('Agregar'));
    await _reposo(t, veces: 4);
    await t.enterText(find.byType(TextField).last, 'camilla');
    await _reposo(t, veces: 3);
    await t.tap(find.textContaining('CAMILLAS').first);
    await _reposo(t, veces: 3);
    await t.enterText(find.byType(TextField).last, '2');
    await t.tap(find.descendant(of: find.byType(AlertDialog), matching: find.text('Agregar')));
    await _reposo(t, veces: 3);
    await _captura(t, '05c_codificar_lineas');
  }, skip: skip != false);

  testWidgets('etiquetas', (t) async {
    await _mostrar(t, EtiquetasScreen(idEdificio: idEdif, idAmbiente: idAmb1));
    await _captura(t, '06_etiquetas');
  }, skip: skip != false);

  testWidgets('fichas de activos', (t) async {
    await _mostrar(t, const ActivosScreen());
    await _captura(t, '07a_activos');
    final a = (await t.runAsync(() => repo.activos(const ActivoFiltro(soloPendientes: true))))!.first;
    await _mostrar(t, ActivoForm(activo: a));
    await _captura(t, '07b_ficha_pendiente');
    await t.drag(find.byType(ListView).first, const Offset(0, -900));
    await _reposo(t, veces: 3);
    await _captura(t, '07c_ficha_fotos');
    final c = (await t.runAsync(() => repo.activos()))!.first;
    await _mostrar(t, ActivoDetalleScreen(idActivo: c['id_activo'] as int));
    await _captura(t, '07d_detalle_qr');
  }, skip: skip != false);

  testWidgets('reportes, paquetes y exportar', (t) async {
    await _mostrar(t, const ReportesScreen());
    await _captura(t, '08a_reportes');
    await _mostrar(t, ActaForm(idEdificio: idEdif));
    await _captura(t, '08b_acta_form');
    await _mostrar(t, const PaquetesScreen());
    await _elegir(t, 0, 'ESTABLECIMIENTO DE SALUD COCOYO');
    await t.tap(find.text('Todos').first);
    await _reposo(t, veces: 3);
    await _captura(t, '09_paquetes');
    await _mostrar(t, const ExportarScreen());
    await _captura(t, '10_exportar');
  }, skip: skip != false);

  test('PDF de muestra (stickers, reporte, acta)', () async {
    final cfg = await repo.getEntidad();
    final logo = File('docs/ejemplos/logo_ejemplo.png').readAsBytesSync();
    final activos = await repo.activos();
    File('$_out/pdf_etiquetas.pdf').writeAsBytesSync(await EtiquetasPdf.generar(activos, cfg, logoBytes: logo));
    File('$_out/pdf_asignacion.pdf').writeAsBytesSync(await ReporteAsignacionPdf.generar(
        [(nombre: 'ESTABLECIMIENTO DE SALUD COCOYO', filas: await repo.asignacionFilas(idEdif))], cfg));
    File('$_out/pdf_acta.pdf').writeAsBytesSync(await ActaVisitaPdf.generar(
      cfg: cfg,
      edificio: 'ESTABLECIMIENTO DE SALUD COCOYO',
      sectorTipo: 'Establecimiento de Salud',
      fecha: DateTime(2026, 12, 17),
      ambientes: await repo.ambientesResumen(idEdif),
      firmantes: const [Firmante('Juana Quispe', 'Directora'), Firmante('Luis Flores', 'Inventariador')],
      logoEntidadBytes: logo,
      logoEjecutoraBytes: logo,
    ));
  }, skip: _out == null ? 'defina CAPTURAS_OUT' : false);
}
