import 'dart:math';

/// Longitud máxima del código de activo fijo **tal como se imprime y se envía al VSIAF**,
/// contando los 3 guiones separadores: `025-02-35021-01` = 15 caracteres (cuenta y auxiliar contable van juntos, sin punto).
const int kMaxCodigoAf = 15;

/// Separadores del código impreso: EDIF-AMB-CTAAUX-CORR → 3 guiones (cuenta y auxiliar van unidos).
const int kSeparadoresCodigo = 3;

/// Máximo de dígitos (suma de los 5 segmentos) para no pasar de [kMaxCodigoAf] con separadores.
const int kMaxDigitosCodigo = kMaxCodigoAf - kSeparadoresCodigo; // 12

/// Configuración de longitudes de cada segmento del código (tabla `config_codificacion`).
class ConfigCodificacion {
  final int lenEdif;
  final int lenAmb;
  final int lenCta;
  final int lenAux;
  final int lenCorr;

  const ConfigCodificacion({
    this.lenEdif = 3,
    this.lenAmb = 2,
    this.lenCta = 2,
    this.lenAux = 3,
    this.lenCorr = 2,
  });

  /// Suma de dígitos de los 5 segmentos.
  int get total => lenEdif + lenAmb + lenCta + lenAux + lenCorr;

  /// Largo del código impreso (dígitos + guiones + punto). Debe ser ≤ [kMaxCodigoAf].
  int get totalImpreso => total + kSeparadoresCodigo;

  /// Devuelve un mensaje de error o `null` si la configuración es válida.
  String? validar() {
    final partes = [lenEdif, lenAmb, lenCta, lenAux, lenCorr];
    if (partes.any((e) => e < 1)) {
      return 'Cada segmento debe tener al menos 1 dígito.';
    }
    if (totalImpreso > kMaxCodigoAf) {
      return 'El código impreso tendría $totalImpreso caracteres ($total dígitos + $kSeparadoresCodigo separadores); '
          'el máximo permitido es $kMaxCodigoAf (máx. $kMaxDigitosCodigo dígitos).';
    }
    return null;
  }

  /// Máximo correlativo representable con [lenCorr] dígitos (99999 para 5).
  int get maxCorrelativo => pow(10, lenCorr).toInt() - 1;

  ConfigCodificacion copyWith({int? lenEdif, int? lenAmb, int? lenCta, int? lenAux, int? lenCorr}) =>
      ConfigCodificacion(
        lenEdif: lenEdif ?? this.lenEdif,
        lenAmb: lenAmb ?? this.lenAmb,
        lenCta: lenCta ?? this.lenCta,
        lenAux: lenAux ?? this.lenAux,
        lenCorr: lenCorr ?? this.lenCorr,
      );

  factory ConfigCodificacion.fromMap(Map<String, Object?> m) => ConfigCodificacion(
        lenEdif: (m['len_edif'] as num?)?.toInt() ?? 3,
        lenAmb: (m['len_amb'] as num?)?.toInt() ?? 2,
        lenCta: (m['len_cta'] as num?)?.toInt() ?? 2,
        lenAux: (m['len_aux'] as num?)?.toInt() ?? 3,
        lenCorr: (m['len_corr'] as num?)?.toInt() ?? 2,
      );

  Map<String, Object?> toMap() => {
        'len_edif': lenEdif,
        'len_amb': lenAmb,
        'len_cta': lenCta,
        'len_aux': lenAux,
        'len_corr': lenCorr,
      };
}

class CodificacionException implements Exception {
  final String mensaje;
  CodificacionException(this.mensaje);
  @override
  String toString() => mensaje;
}

class Codificador {
  static final RegExp _soloDigitos = RegExp(r'^\d+$');

  /// Rellena con ceros a la izquierda. Falla si [valor] no es numérico o excede [largo].
  static String pad(String valor, int largo, {String campo = 'Código'}) {
    final v = valor.trim();
    if (!_soloDigitos.hasMatch(v)) {
      throw CodificacionException('$campo "$valor" debe contener solo dígitos.');
    }
    if (v.length > largo) {
      throw CodificacionException(
          '$campo "$valor" excede los $largo dígitos configurados.');
    }
    return v.padLeft(largo, '0');
  }

  /// Presenta el código con separadores: `EDIF-AMB-CTAAUX-CORR` (p. ej. `025-02-35021-01`, 15 caracteres).
  /// Los guiones y el punto son de presentación: se guarda solo con dígitos, pero lo impreso
  /// (sticker, QR, Excel, VSIAF) lleva los guiones y nunca supera [kMaxCodigoAf] caracteres.
  static String formatear({
    required String codEdif,
    required String codAmb,
    required String codCta,
    required String codAux,
    required String codigoAf,
  }) {
    final n = codEdif.length + codAmb.length + codCta.length + codAux.length;
    if (codigoAf.length <= n) return codigoAf;
    return '$codEdif-$codAmb-$codCta$codAux-${codigoAf.substring(n)}';
  }

  /// Genera el código de AF (solo dígitos): EDIF + AMB + CTA + AUX + CORRELATIVO.
  /// Impreso con separadores no supera 15 caracteres.
  static String generar({
    required String codEdif,
    required String codAmb,
    required String codCta,
    required String codAux,
    required int correlativo,
    required ConfigCodificacion cfg,
  }) {
    final err = cfg.validar();
    if (err != null) throw CodificacionException(err);
    if (correlativo < 1 || correlativo > cfg.maxCorrelativo) {
      throw CodificacionException(
          'El correlativo $correlativo excede el máximo (${cfg.maxCorrelativo}) para ${cfg.lenCorr} dígitos.');
    }
    final codigo = pad(codEdif, cfg.lenEdif, campo: 'Código de edificio') +
        pad(codAmb, cfg.lenAmb, campo: 'Código de ambiente') +
        pad(codCta, cfg.lenCta, campo: 'Código de cuenta') +
        pad(codAux, cfg.lenAux, campo: 'Código de auxiliar') +
        correlativo.toString().padLeft(cfg.lenCorr, '0');
    if (codigo.length + kSeparadoresCodigo > kMaxCodigoAf) {
      throw CodificacionException('El código impreso de "$codigo" supera $kMaxCodigoAf caracteres.');
    }
    return codigo;
  }
}
