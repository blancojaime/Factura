/// Datos de la entidad, de la empresa ejecutora, del equipo y de la Unidad de Activos Fijos (tabla clave/valor `config_app`).
class ConfigEntidad {
  final String nombre; // Ej.: Gobierno Autónomo Municipal de Sorata
  final String sigla; // Ej.: GAMS
  final String? logo; // ruta relativa
  final String ejecutora; // Ej.: Grupo Multidisciplinario de Consultores GMC SRL
  final String? logoEjecutora;
  final String tituloServicio; // encabezado del acta
  final String pieDireccion;
  final String pieEmail;
  final String pieCelular;
  final String codInventariador; // identifica al equipo/teléfono (prefijo de fotos y UID)
  final String nombreInventariador;
  final int etiquetaCols;
  final int etiquetaFilas;

  // Unidad de Activos Fijos de la entidad (módulo de recepción y almacén).
  final bool moduloAlmacen;
  final String unidadAf; // Ej.: Unidad de Activos Fijos
  final String jefeUnidadAf;
  final String cargoJefeUnidadAf;
  final String almacenCodEdif; // edificio donde está el almacén de activos fijos
  final String almacenCodAmb; // ambiente (depósito) del almacén

  /// Plan de trabajo recibido del sistema web (claves `plan_*`): inventariador, fechas, edificios, instrucciones.
  final Map<String, String> plan;

  const ConfigEntidad({
    this.nombre = '',
    this.sigla = '',
    this.logo,
    this.ejecutora = '',
    this.logoEjecutora,
    this.tituloServicio = 'INVENTARIACIÓN, CODIFICACIÓN, AVALÚO Y REVALUÓ TÉCNICO DE LOS ACTIVOS FIJOS DEL',
    this.pieDireccion = '',
    this.pieEmail = '',
    this.pieCelular = '',
    this.codInventariador = 'INV1',
    this.nombreInventariador = '',
    this.etiquetaCols = 3,
    this.etiquetaFilas = 8,
    this.moduloAlmacen = false,
    this.unidadAf = 'Unidad de Activos Fijos',
    this.jefeUnidadAf = '',
    this.cargoJefeUnidadAf = 'Responsable de Activos Fijos',
    this.almacenCodEdif = '',
    this.almacenCodAmb = '',
    this.plan = const {},
  });

  /// Claves propias de cada equipo o de la Unidad de AF: no se copian al instalar un paquete.
  static const locales = {
    'cod_inventariador', 'nombre_inventariador', 'modulo_almacen', 'unidad_af', 'jefe_unidad_af',
    'cargo_jefe_unidad_af', 'almacen_cod_edif', 'almacen_cod_amb',
  };

  static const claves = [
    'nombre', 'sigla', 'logo', 'ejecutora', 'logo_ejecutora', 'titulo_servicio', 'pie_direccion',
    'pie_email', 'pie_celular', 'cod_inventariador', 'nombre_inventariador', 'etiqueta_cols', 'etiqueta_filas',
    'modulo_almacen', 'unidad_af', 'jefe_unidad_af', 'cargo_jefe_unidad_af', 'almacen_cod_edif', 'almacen_cod_amb',
  ];

  factory ConfigEntidad.fromMap(Map<String, String> m) {
    const d = ConfigEntidad();
    String? n(String k) => (m[k] == null || m[k]!.isEmpty) ? null : m[k];
    return ConfigEntidad(
      nombre: m['nombre'] ?? d.nombre,
      sigla: m['sigla'] ?? d.sigla,
      logo: n('logo'),
      ejecutora: m['ejecutora'] ?? d.ejecutora,
      logoEjecutora: n('logo_ejecutora'),
      tituloServicio: n('titulo_servicio') ?? d.tituloServicio,
      pieDireccion: m['pie_direccion'] ?? '',
      pieEmail: m['pie_email'] ?? '',
      pieCelular: m['pie_celular'] ?? '',
      codInventariador: n('cod_inventariador') ?? d.codInventariador,
      nombreInventariador: m['nombre_inventariador'] ?? '',
      etiquetaCols: (int.tryParse(m['etiqueta_cols'] ?? '') ?? d.etiquetaCols).clamp(1, 5),
      etiquetaFilas: (int.tryParse(m['etiqueta_filas'] ?? '') ?? d.etiquetaFilas).clamp(1, 14),
      moduloAlmacen: m['modulo_almacen'] == '1',
      unidadAf: n('unidad_af') ?? d.unidadAf,
      jefeUnidadAf: m['jefe_unidad_af'] ?? '',
      cargoJefeUnidadAf: n('cargo_jefe_unidad_af') ?? d.cargoJefeUnidadAf,
      almacenCodEdif: m['almacen_cod_edif'] ?? '',
      almacenCodAmb: m['almacen_cod_amb'] ?? '',
      plan: {for (final e in m.entries) if (e.key.startsWith('plan_') && e.value.isNotEmpty) e.key: e.value},
    );
  }

  Map<String, String> toMap() => {
        'nombre': nombre,
        'sigla': sigla,
        'logo': logo ?? '',
        'ejecutora': ejecutora,
        'logo_ejecutora': logoEjecutora ?? '',
        'titulo_servicio': tituloServicio,
        'pie_direccion': pieDireccion,
        'pie_email': pieEmail,
        'pie_celular': pieCelular,
        'cod_inventariador': codInventariador,
        'nombre_inventariador': nombreInventariador,
        'etiqueta_cols': '$etiquetaCols',
        'etiqueta_filas': '$etiquetaFilas',
        'modulo_almacen': moduloAlmacen ? '1' : '0',
        'unidad_af': unidadAf,
        'jefe_unidad_af': jefeUnidadAf,
        'cargo_jefe_unidad_af': cargoJefeUnidadAf,
        'almacen_cod_edif': almacenCodEdif,
        'almacen_cod_amb': almacenCodAmb,
        ...plan,
      };

  ConfigEntidad copyWith({
    String? nombre, String? sigla, Object? logo = _s, String? ejecutora, Object? logoEjecutora = _s,
    String? tituloServicio, String? pieDireccion, String? pieEmail, String? pieCelular,
    String? codInventariador, String? nombreInventariador, int? etiquetaCols, int? etiquetaFilas,
    bool? moduloAlmacen, String? unidadAf, String? jefeUnidadAf, String? cargoJefeUnidadAf,
    String? almacenCodEdif, String? almacenCodAmb, Map<String, String>? plan,
  }) =>
      ConfigEntidad(
        nombre: nombre ?? this.nombre,
        sigla: sigla ?? this.sigla,
        logo: identical(logo, _s) ? this.logo : logo as String?,
        ejecutora: ejecutora ?? this.ejecutora,
        logoEjecutora: identical(logoEjecutora, _s) ? this.logoEjecutora : logoEjecutora as String?,
        tituloServicio: tituloServicio ?? this.tituloServicio,
        pieDireccion: pieDireccion ?? this.pieDireccion,
        pieEmail: pieEmail ?? this.pieEmail,
        pieCelular: pieCelular ?? this.pieCelular,
        codInventariador: codInventariador ?? this.codInventariador,
        nombreInventariador: nombreInventariador ?? this.nombreInventariador,
        etiquetaCols: etiquetaCols ?? this.etiquetaCols,
        etiquetaFilas: etiquetaFilas ?? this.etiquetaFilas,
        moduloAlmacen: moduloAlmacen ?? this.moduloAlmacen,
        unidadAf: unidadAf ?? this.unidadAf,
        jefeUnidadAf: jefeUnidadAf ?? this.jefeUnidadAf,
        cargoJefeUnidadAf: cargoJefeUnidadAf ?? this.cargoJefeUnidadAf,
        almacenCodEdif: almacenCodEdif ?? this.almacenCodEdif,
        almacenCodAmb: almacenCodAmb ?? this.almacenCodAmb,
        plan: plan ?? this.plan,
      );
  static const _s = Object();
}
