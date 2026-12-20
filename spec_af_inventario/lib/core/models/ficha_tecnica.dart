import 'dart:convert';

import '../db/repository.dart';

enum TipoCampo { texto, numero, opcion, largo }

/// Un campo de la ficha técnica ampliada (vehículo o inmueble). Se guardan en `datos_tec` (JSON).
class CampoTec {
  final String clave;
  final String etiqueta;
  final TipoCampo tipo;
  final List<String> opciones;
  final String seccion;
  final String? unidad;
  const CampoTec(this.clave, this.etiqueta, this.seccion,
      {this.tipo = TipoCampo.texto, this.opciones = const [], this.unidad});
}

const _bme = ['BUENO', 'REGULAR', 'MALO'];

const camposVehiculo = <CampoTec>[
  CampoTec('placa', 'Placa', 'Identificación del vehículo'),
  CampoTec('clase', 'Clase / tipo', 'Identificación del vehículo', tipo: TipoCampo.opcion, opciones: [
    'VOLQUETA', 'CAMIÓN', 'RETROEXCAVADORA', 'EXCAVADORA', 'MOTONIVELADORA', 'TRACTOR', 'RODILLO COMPACTADOR',
    'CARGADOR FRONTAL', 'CAMIONETA', 'VAGONETA', 'MINIBÚS', 'BUS', 'AUTOMÓVIL', 'MOTOCICLETA', 'OTRO',
  ]),
  CampoTec('categoria', 'Categoría', 'Identificación del vehículo', tipo: TipoCampo.opcion, opciones: ['PESADO', 'LIVIANO']),
  CampoTec('modelo', 'Modelo', 'Identificación del vehículo'),
  CampoTec('anio', 'Año de fabricación', 'Identificación del vehículo', tipo: TipoCampo.numero),
  CampoTec('chasis', 'N.º de chasis / VIN', 'Identificación del vehículo'),
  CampoTec('motor', 'N.º de motor', 'Identificación del vehículo'),
  CampoTec('registro', 'N.º registro RUAT / título', 'Identificación del vehículo'),
  CampoTec('combustible', 'Combustible', 'Características técnicas',
      tipo: TipoCampo.opcion, opciones: ['GASOLINA', 'DIÉSEL', 'GNV', 'ELÉCTRICO', 'OTRO']),
  CampoTec('cilindrada', 'Cilindrada / potencia', 'Características técnicas'),
  CampoTec('transmision', 'Transmisión', 'Características técnicas', tipo: TipoCampo.opcion, opciones: ['MANUAL', 'AUTOMÁTICA']),
  CampoTec('traccion', 'Tracción', 'Características técnicas', tipo: TipoCampo.opcion, opciones: ['4x2', '4x4', '6x4', '6x6', 'OTRA']),
  CampoTec('ejes', 'N.º de ejes', 'Características técnicas', tipo: TipoCampo.numero),
  CampoTec('capacidad_carga', 'Capacidad de carga', 'Características técnicas', tipo: TipoCampo.numero, unidad: 't'),
  CampoTec('pasajeros', 'Capacidad de pasajeros', 'Características técnicas', tipo: TipoCampo.numero),
  CampoTec('kilometraje', 'Kilometraje / horas de uso', 'Estado de uso', tipo: TipoCampo.numero),
  CampoTec('unidad_uso', 'Medido en', 'Estado de uso', tipo: TipoCampo.opcion, opciones: ['KILÓMETROS', 'HORAS']),
  CampoTec('est_motor', 'Estado del motor', 'Estado de uso', tipo: TipoCampo.opcion, opciones: _bme),
  CampoTec('est_carroceria', 'Estado de carrocería / pintura', 'Estado de uso', tipo: TipoCampo.opcion, opciones: _bme),
  CampoTec('est_neumaticos', 'Estado de neumáticos / orugas', 'Estado de uso', tipo: TipoCampo.opcion, opciones: _bme),
  CampoTec('est_electrico', 'Sistema eléctrico / luces', 'Estado de uso', tipo: TipoCampo.opcion, opciones: _bme),
  CampoTec('est_cabina', 'Cabina / tapizado', 'Estado de uso', tipo: TipoCampo.opcion, opciones: _bme),
  CampoTec('funciona', 'Funcionamiento', 'Estado de uso',
      tipo: TipoCampo.opcion, opciones: ['OPERATIVO', 'OPERATIVO CON FALLAS', 'INOPERATIVO']),
  CampoTec('fecha_adq', 'Fecha de adquisición', 'Datos para el revalúo técnico'),
  CampoTec('valor_adq', 'Valor de adquisición', 'Datos para el revalúo técnico', tipo: TipoCampo.numero, unidad: 'Bs'),
  CampoTec('vida_util', 'Vida útil total', 'Datos para el revalúo técnico', tipo: TipoCampo.numero, unidad: 'años'),
  CampoTec('vida_restante', 'Vida útil restante estimada', 'Datos para el revalúo técnico', tipo: TipoCampo.numero, unidad: 'años'),
  CampoTec('valor_mercado', 'Valor de mercado referencial', 'Datos para el revalúo técnico', tipo: TipoCampo.numero, unidad: 'Bs'),
  CampoTec('valor_residual', 'Valor residual estimado', 'Datos para el revalúo técnico', tipo: TipoCampo.numero, unidad: 'Bs'),
  CampoTec('equipamiento', 'Accesorios y equipamiento', 'Observaciones del evaluador', tipo: TipoCampo.largo),
  CampoTec('obs_eval', 'Observaciones técnicas', 'Observaciones del evaluador', tipo: TipoCampo.largo),
];

const camposInmueble = <CampoTec>[
  CampoTec('tipo_inmueble', 'Tipo de inmueble', 'Identificación del inmueble', tipo: TipoCampo.opcion, opciones: [
    'EDIFICIO', 'CASA', 'UNIDAD EDUCATIVA', 'ESTABLECIMIENTO DE SALUD', 'MÓDULO POLICIAL', 'TERRENO', 'OTRO',
  ]),
  CampoTec('folio_real', 'Folio real / matrícula', 'Identificación del inmueble'),
  CampoTec('cod_catastral', 'Código catastral', 'Identificación del inmueble'),
  CampoTec('uso_actual', 'Uso actual', 'Identificación del inmueble'),
  CampoTec('colindancias', 'Colindancias', 'Identificación del inmueble', tipo: TipoCampo.largo),
  CampoTec('sup_terreno', 'Superficie del terreno', 'Superficies y construcción', tipo: TipoCampo.numero, unidad: 'm²'),
  CampoTec('sup_construida', 'Superficie construida', 'Superficies y construcción', tipo: TipoCampo.numero, unidad: 'm²'),
  CampoTec('pisos', 'N.º de pisos', 'Superficies y construcción', tipo: TipoCampo.numero),
  CampoTec('anio_construccion', 'Año de construcción', 'Superficies y construcción', tipo: TipoCampo.numero),
  CampoTec('estructura', 'Estructura', 'Superficies y construcción',
      tipo: TipoCampo.opcion, opciones: ['HORMIGÓN ARMADO', 'LADRILLO', 'ADOBE', 'MADERA', 'METÁLICA', 'MIXTA', 'OTRA']),
  CampoTec('muros', 'Muros', 'Superficies y construcción'),
  CampoTec('cubierta', 'Cubierta / techo', 'Superficies y construcción',
      tipo: TipoCampo.opcion, opciones: ['CALAMINA', 'TEJA', 'LOSA', 'PAJA', 'OTRA']),
  CampoTec('pisos_mat', 'Material de pisos', 'Superficies y construcción'),
  CampoTec('carpinteria', 'Carpintería (puertas y ventanas)', 'Superficies y construcción'),
  CampoTec('agua', 'Agua potable', 'Servicios básicos', tipo: TipoCampo.opcion, opciones: ['SI', 'NO']),
  CampoTec('luz', 'Energía eléctrica', 'Servicios básicos', tipo: TipoCampo.opcion, opciones: ['SI', 'NO']),
  CampoTec('alcantarillado', 'Alcantarillado / pozo séptico', 'Servicios básicos', tipo: TipoCampo.opcion, opciones: ['SI', 'NO']),
  CampoTec('gas', 'Gas', 'Servicios básicos', tipo: TipoCampo.opcion, opciones: ['SI', 'NO']),
  CampoTec('internet', 'Internet / telefonía', 'Servicios básicos', tipo: TipoCampo.opcion, opciones: ['SI', 'NO']),
  CampoTec('est_conserv', 'Estado de conservación', 'Estado de conservación',
      tipo: TipoCampo.opcion, opciones: ['BUENO', 'REGULAR', 'MALO', 'RUINOSO']),
  CampoTec('patologias', 'Patologías observadas (humedad, fisuras…)', 'Estado de conservación', tipo: TipoCampo.largo),
  CampoTec('fecha_adq', 'Fecha de adquisición / construcción', 'Datos para el avalúo técnico'),
  CampoTec('valor_adq', 'Valor de adquisición', 'Datos para el avalúo técnico', tipo: TipoCampo.numero, unidad: 'Bs'),
  CampoTec('valor_catastral', 'Valor catastral', 'Datos para el avalúo técnico', tipo: TipoCampo.numero, unidad: 'Bs'),
  CampoTec('valor_mercado', 'Valor de mercado referencial', 'Datos para el avalúo técnico', tipo: TipoCampo.numero, unidad: 'Bs'),
  CampoTec('vida_restante', 'Vida útil restante estimada', 'Datos para el avalúo técnico', tipo: TipoCampo.numero, unidad: 'años'),
  CampoTec('obs_eval', 'Observaciones técnicas', 'Observaciones del evaluador', tipo: TipoCampo.largo),
];

List<CampoTec> camposDe(String? tipoFicha) => switch (tipoFicha) {
      kFichaVehiculo => camposVehiculo,
      kFichaInmueble => camposInmueble,
      _ => const [],
    };

/// Etiquetas de las fotografías según el tipo de ficha (vehículo: 4 vistas obligatorias).
List<String> etiquetasFotos(String? tipoFicha) => switch (tipoFicha) {
      kFichaVehiculo => const ['Frente', 'Posterior', 'Lateral derecho', 'Lateral izquierdo'],
      kFichaInmueble => const ['Fachada principal', 'Lateral / interior', 'Cubierta', 'Detalle / servicios'],
      _ => const ['Foto 1', 'Foto 2', 'Foto 3'],
    };

Map<String, String> decodificarDatosTec(String? json) {
  if (json == null || json.trim().isEmpty) return {};
  try {
    final m = jsonDecode(json) as Map<String, dynamic>;
    return {for (final e in m.entries) e.key: '${e.value}'};
  } catch (_) {
    return {};
  }
}

String? codificarDatosTec(Map<String, String> m) {
  final limpio = {for (final e in m.entries) if (e.value.trim().isNotEmpty) e.key: e.value.trim()};
  return limpio.isEmpty ? null : jsonEncode(limpio);
}
