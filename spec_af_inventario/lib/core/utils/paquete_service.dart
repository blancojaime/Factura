import 'dart:io';
import 'dart:typed_data';

import 'package:archive/archive.dart';
import 'package:excel/excel.dart';
import 'package:intl/intl.dart';
import 'package:path/path.dart' as p;
import 'package:path_provider/path_provider.dart';

import '../db/app_database.dart';
import '../db/fusion.dart';
import '../db/repository.dart';
import '../utils/codificacion.dart';
import 'excel_service.dart';

/// Exporta e importa PAQUETES (ZIP = `inventario.xlsx` + `fotos/` + `config/` con logos).
///
/// * **Paquete de trabajo**: edificio + ambientes elegidos + catálogo + configuración, sin activos.
///   Lo prepara el coordinador y lo instala cada inventariador, para que todos partan con
///   los mismos códigos de edificio/ambiente/cuenta/auxiliar.
/// * **Paquete de resultados**: lo mismo más los activos con fotos. Lo entrega cada inventariador
///   y el coordinador lo consolida (importación con detección de conflictos).
class PaqueteService {
  PaqueteService(this._repo);
  final Repository _repo;

  static const hojaConfig = 'CONFIG';
  static const archivoExcel = 'inventario.xlsx';

  static const colsActivos = [
    'CODIGO_AF', 'CODIGO_NUM', 'COD_EDIF', 'EDIFICIO', 'COD_AMB', 'AMBIENTE', 'COD_CTA', 'CUENTA',
    'COD_AUX', 'AUXILIAR', 'CORRELATIVO', 'CODIGO_ANT', 'DESCRIPCION', 'CANTIDAD', 'ESTADO',
    'MATERIAL', 'COLOR', 'MARCA', 'SERIE', 'ALTO', 'ANCHO', 'LARGO', 'COSTO_UNIT', 'COSTO_TOTAL',
    'DONACION', 'RESPONSABLE', 'CARGO', 'FOTO_1', 'FOTO_2', 'FOTO_3', 'FOTO_SERIE', 'OBSERVACION',
    'FECHA_REGISTRO', 'FECHA_MODIFICACION', 'INVENTARIADOR', 'FICHA_COMPLETA', 'STICKER_IMPRESO', 'UID',
    'ANULADO', 'MOTIVO_ANULACION', 'FECHA_ANULACION', 'ANULADO_POR', 'FOTO_4', 'TIPO_FICHA', 'DATOS_TEC', 'SITUACION',
  ];

  static CellValue _v(Object? o) {
    if (o == null) return TextCellValue('');
    if (o is int) return IntCellValue(o);
    if (o is double) return DoubleCellValue(o);
    return TextCellValue(o.toString());
  }

  static void _fila(Sheet s, List<Object?> valores) => s.appendRow(valores.map(_v).toList());
  static String _sino(Object? v) => v == 1 ? 'SI' : 'NO';

  /// Construye el libro. Sin filtros exporta todo; con [idEdificio] limita edificio, ambientes y activos.
  Future<({Excel libro, Set<String> rutas})> construirLibro({
    int? idEdificio,
    Set<int>? idsAmbientes,
    bool incluirActivos = true,
  }) async {
    final libro = Excel.createExcel();
    final rutas = <String>{};
    final cfgCod = await _repo.getConfig();
    final ent = await _repo.getEntidad();

    // CONFIG
    final sCfg = libro[hojaConfig];
    _fila(sCfg, ['clave', 'valor']);
    for (final e in {...cfgCod.toMap().map((k, v) => MapEntry(k, '$v')), ...ent.toMap()}.entries) {
      _fila(sCfg, [e.key, e.value]);
    }
    for (final r in [ent.logo, ent.logoEjecutora]) {
      if (r != null && r.isNotEmpty) rutas.add(r);
    }

    var edificios = await _repo.edificios();
    if (idEdificio != null) edificios = edificios.where((e) => e['id_edificio'] == idEdificio).toList();
    final cuentas = await _repo.cuentas();

    // EDIFICIOS / AMBIENTES
    final sE = libro['EDIFICIOS'];
    _fila(sE, ['COD_EDIF', 'DESCRIPCION', 'SECTOR', 'UBICACION_GPS', 'DIRECCION', 'RESPONSABLE', 'CARGO', 'FOTO_1', 'FOTO_ACTA', 'OBSERVACION']);
    final sM = libro['AMBIENTES'];
    _fila(sM, ['COD_EDIF', 'COD_AMB', 'DES_AMBIENTE', 'RESPONSABLE', 'OBSERVACION']);
    for (final e in edificios) {
      _fila(sE, [e['cod_edif'], e['descripcion'], e['sector'], e['ubicacion_gps'], e['direccion'], e['responsable'], e['cargo'], e['foto_1'], e['foto_acta'], e['observacion']]);
      for (final k in ['foto_1', 'foto_acta']) {
        final r = e[k] as String?;
        if (r != null && r.isNotEmpty) rutas.add(r);
      }
      for (final m in await _repo.ambientes(e['id_edificio'] as int)) {
        if (idsAmbientes != null && !idsAmbientes.contains(m['id_ambiente'])) continue;
        _fila(sM, [e['cod_edif'], m['cod_amb'], m['des_ambiente'], m['responsable'], m['observacion']]);
      }
    }

    // CUENTAS / AUX_CTA
    final sC = libro['CUENTAS'];
    _fila(sC, ['COD_CTA', 'PARTIDA', 'DESCRIPCION_PARTIDA', 'CUENTA', 'DESCRIPCION_CUENTA', 'TIPO_FICHA']);
    final sX = libro['AUX_CTA'];
    _fila(sX, ['COD_CTA', 'COD_AUX', 'DES_AUXILIAR', 'TIPO_FICHA']);
    for (final c in cuentas) {
      _fila(sC, [c['cod_cta'], c['partida'], c['descripcion_partida'], c['cuenta'], c['descripcion_cuenta'], c['tipo_ficha']]);
      for (final x in await _repo.auxiliares(c['id_cta'] as int)) {
        _fila(sX, [c['cod_cta'], x['cod_aux'], x['des_auxiliar'], x['tipo_ficha']]);
      }
    }

    // AUXILIAR (activos)
    final sA = libro['AUXILIAR'];
    sA.appendRow(colsActivos.map((c) => TextCellValue(c)).toList());
    if (incluirActivos) {
      var activos = await _repo.activos(ActivoFiltro(idEdificio: idEdificio, incluirAnulados: true));
      if (idsAmbientes != null) activos = activos.where((a) => idsAmbientes.contains(a['id_ambiente'])).toList();
      for (final a in activos) {
        final cant = (a['cantidad'] as num?) ?? 1;
        final costo = (a['costo_unit'] as num?) ?? 0;
        _fila(sA, [
          a['codigo_fmt'], a['codigo_af'], a['cod_edif'], a['des_edificio'], a['cod_amb'], a['des_ambiente'],
          a['cod_cta'], a['descripcion_cuenta'], a['cod_aux'], a['des_auxiliar'], a['correlativo'],
          a['codigo_ant'], a['descripcion'], a['cantidad'], a['estado'], a['material'], a['color'], a['marca'],
          a['serie'], a['alto'], a['ancho'], a['largo'], a['costo_unit'], (cant * costo).toDouble(),
          _sino(a['donacion']), a['des_responsable'], a['cargo_responsable'],
          a['foto_1'], a['foto_2'], a['foto_3'], a['foto_serie'], a['observacion'],
          a['fecha_registro'], a['fecha_modificacion'], a['inventariador'],
          _sino(a['ficha_completa']), _sino(a['sticker_impreso']), a['uid'],
          _sino(a['anulado']), a['motivo_anulacion'], a['fecha_anulacion'], a['anulado_por'],
          a['foto_4'], a['tipo_ficha'], a['datos_tec'], a['situacion'],
        ]);
        for (final k in ['foto_1', 'foto_2', 'foto_3', 'foto_4', 'foto_serie']) {
          final r = a[k] as String?;
          if (r != null && r.isNotEmpty) rutas.add(r);
        }
      }
    }
    libro.delete('Sheet1');
    libro.setDefaultSheet('AUXILIAR');
    return (libro: libro, rutas: rutas);
  }

  Future<Directory> _salida() async {
    final base = await getTemporaryDirectory();
    final d = Directory(p.join(base.path, 'exportaciones'));
    if (!await d.exists()) await d.create(recursive: true);
    return d;
  }

  static String _sello() => DateFormat('yyyyMMdd_HHmm').format(DateTime.now());

  Future<File> exportarExcel() async {
    final r = await construirLibro();
    final bytes = r.libro.save();
    if (bytes == null) throw Exception('No se pudo generar el archivo Excel.');
    final f = File(p.join((await _salida()).path, 'JB-Activos_inventario_${_sello()}.xlsx'));
    return f.writeAsBytes(bytes, flush: true);
  }

  /// ZIP con Excel + fotos. Sin parámetros exporta todo el inventario del equipo.
  Future<File> exportarZip({
    int? idEdificio,
    Set<int>? idsAmbientes,
    bool incluirActivos = true,
    bool incluirFotos = true,
    String prefijo = 'inventario',
  }) async {
    final r = await construirLibro(idEdificio: idEdificio, idsAmbientes: idsAmbientes, incluirActivos: incluirActivos);
    final bytes = r.libro.save();
    if (bytes == null) throw Exception('No se pudo generar el archivo Excel.');
    final zip = Archive()..addFile(ArchiveFile(archivoExcel, bytes.length, bytes));
    final base = (await AppDatabase.instance.docsDir()).path;
    for (final ruta in r.rutas) {
      final esFoto = ruta.replaceAll('\\', '/').startsWith('fotos/');
      if (esFoto && !incluirFotos) continue;
      final f = File(p.join(base, ruta));
      if (await f.exists()) {
        final b = await f.readAsBytes();
        zip.addFile(ArchiveFile(ruta.replaceAll('\\', '/'), b.length, b));
      }
    }
    final out = ZipEncoder().encode(zip);
    if (out == null) throw Exception('No se pudo generar el ZIP.');
    final invCod = (await _repo.getEntidad()).codInventariador;
    var nombre = 'JB-Activos_${prefijo}_${invCod}_${_sello()}.zip';
    if (idEdificio != null) {
      final e = (await _repo.edificios()).firstWhere((x) => x['id_edificio'] == idEdificio);
      final inv = (await _repo.getEntidad()).codInventariador;
      nombre = 'JB-Activos_${prefijo}_${e['cod_edif']}_${inv}_${_sello()}.zip';
    }
    return File(p.join((await _salida()).path, nombre)).writeAsBytes(out, flush: true);
  }

  // ───────────────────────── Importación / consolidación ─────────────────────────

  static PaqueteDatos leerPaquete(Uint8List xlsx) {
    final h = ExcelService.leerTodas(xlsx);
    final cfg = <String, String>{
      for (final f in h[hojaConfig] ?? const <Map<String, String>>[])
        if ((f['clave'] ?? '').isNotEmpty) f['clave']!: f['valor'] ?? '',
    };
    return PaqueteDatos(
      config: cfg,
      edificios: h['EDIFICIOS'] ?? const [],
      ambientes: h['AMBIENTES'] ?? const [],
      cuentas: h['CUENTAS'] ?? const [],
      auxiliares: h['AUX_CTA'] ?? const [],
      activos: h['AUXILIAR'] ?? const [],
    );
  }

  /// Importa un paquete (.zip con `inventario.xlsx`, o un .xlsx suelto) y lo fusiona.
  /// [aplicarConfig] solo se aplica si la base local aún no tiene activos.
  Future<ResumenFusion> importar(Uint8List bytes, String nombre, {bool aplicarConfig = true}) async {
    Uint8List xlsx;
    Archive? zip;
    if (nombre.toLowerCase().endsWith('.zip')) {
      zip = ZipDecoder().decodeBytes(bytes);
      final entrada = zip.files.where((f) => f.isFile && f.name.toLowerCase().endsWith('.xlsx')).firstOrNull;
      if (entrada == null) throw Exception('El ZIP "$nombre" no contiene un archivo .xlsx de inventario.');
      xlsx = Uint8List.fromList(entrada.content as List<int>);
    } else {
      xlsx = bytes;
    }
    final datos = leerPaquete(xlsx);
    if (datos.edificios.isEmpty && datos.activos.isEmpty && datos.cuentas.isEmpty) {
      throw Exception('"$nombre" no parece un paquete de JB-Activos (faltan las hojas EDIFICIOS / AUXILIAR / CUENTAS).');
    }
    final res = await Fusionador(_repo).fusionar(datos, aplicarConfig: aplicarConfig);
    if (zip != null) {
      final base = (await AppDatabase.instance.docsDir()).path;
      for (final e in zip.files) {
        if (!e.isFile) continue;
        final n = e.name.replaceAll('\\', '/');
        final String? carpeta = n.startsWith('fotos/') ? 'fotos' : (n.startsWith('config/') && res.configAplicada ? 'config' : null);
        if (carpeta == null) continue;
        final destino = File(p.join(base, carpeta, p.basename(n))); // basename evita "zip-slip"
        if (await destino.exists()) continue;
        await destino.parent.create(recursive: true);
        await destino.writeAsBytes(e.content as List<int>, flush: true);
      }
    }
    return res;
  }

  /// Hay activos locales (si los hay, la configuración del paquete no se aplicará).
  Future<bool> hayActivos() async => (await _repo.estadisticas())['activos'] != 0;

  /// Códigos de ejemplo de longitudes para mensajes (no usado en lógica).
  static String descripcionCodigo(ConfigCodificacion c) =>
      '${c.lenEdif}-${c.lenAmb}-(${c.lenCta}+${c.lenAux})-${c.lenCorr} (${c.totalImpreso} caracteres impresos)';
}
