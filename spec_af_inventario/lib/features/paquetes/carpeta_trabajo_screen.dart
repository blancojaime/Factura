import 'dart:io';

import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:share_plus/share_plus.dart';

import '../../app_theme.dart';
import '../../core/db/app_database.dart';
import '../../core/providers/providers.dart';
import '../../core/utils/backup_service.dart';
import '../../core/widgets/comunes.dart';
import '../config/config_screen.dart';
import 'paquetes_screen.dart';

class _Punto {
  const _Punto(this.ok, this.titulo, this.detalle, {this.aviso = false});
  final bool ok;
  final bool aviso; // amarillo: no bloquea pero conviene revisar
  final String titulo, detalle;
}

class _Estado {
  _Estado(this.entradas, this.salidas, this.ent);
  final List<_Punto> entradas, salidas;
  final ConfigEntidadResumen ent;
}

class ConfigEntidadResumen {
  const ConfigEntidadResumen(this.plan, this.codInv, this.nombreInv);
  final Map<String, String> plan;
  final String codInv, nombreInv;
}

/// Lista de verificación del inventariador: qué debe tener ANTES de salir a campo (carpeta de
/// trabajo que le entrega el coordinador) y qué debe revisar y entregar AL TERMINAR.
final carpetaTrabajoProvider = FutureProvider.autoDispose<_Estado>((ref) async {
  ref.watch(refreshProvider);
  final repo = ref.read(repositoryProvider);
  final ent = await repo.getEntidad();
  final cod = await repo.getConfig();
  final cuentas = await repo.cuentas();
  var nAux = 0;
  for (final c in cuentas) {
    nAux += (await repo.auxiliares(c['id_cta'] as int)).length;
  }
  final edificios = await repo.edificios();
  var nAmb = 0;
  for (final e in edificios) {
    nAmb += (await repo.ambientes(e['id_edificio'] as int)).length;
  }
  final st = await repo.estadisticas();
  final activos = await repo.activos();
  final sinFicha = activos.where((a) => a['ficha_completa'] != 1).length;
  final sinFoto = activos.where((a) => ((a['foto_1'] as String?) ?? '').isEmpty).length;
  final base = (await AppDatabase.instance.docsDir()).path;
  final logoOk = ent.logo != null && File('$base/${ent.logo}').existsSync();
  final plan = ent.plan;
  final codPlan = plan['plan_cod_inv'] ?? '';

  final entradas = <_Punto>[
    _Punto(ent.nombre.isNotEmpty, 'Datos de la entidad', ent.nombre.isNotEmpty ? ent.nombre : 'Faltan. Instale la carpeta de trabajo del coordinador (Paquetes > Importar) o complete Configuración.'),
    _Punto(logoOk, 'Logo de la entidad', logoOk ? 'Cargado' : 'No hay logo. Viene en la carpeta de trabajo (carpeta config/).', aviso: !logoOk),
    _Punto(cod.validar() == null, 'Códigos de edificio, ambiente, cuenta y auxiliar', 'Formato ${cod.lenEdif}-${cod.lenAmb}-(${cod.lenCta}+${cod.lenAux})-${cod.lenCorr} (${cod.totalImpreso} caracteres impresos). Debe ser IGUAL al del coordinador.'),
    _Punto(cuentas.isNotEmpty && nAux > 0, 'Catálogo de cuentas y auxiliares', '${cuentas.length} cuentas · $nAux auxiliares${cuentas.isEmpty ? '. Falta: instale la carpeta de trabajo.' : ''}'),
    _Punto(edificios.isNotEmpty && nAmb > 0, 'Edificios y ambientes asignados', '${edificios.length} edificios · $nAmb ambientes${edificios.isEmpty ? '. Falta: instale la carpeta de trabajo.' : ''}'),
    _Punto(ent.codInventariador.isNotEmpty && (codPlan.isEmpty || codPlan == ent.codInventariador), 'Código de inventariador', 'Este equipo usa «${ent.codInventariador}»${codPlan.isNotEmpty && codPlan != ent.codInventariador ? ' pero el plan le asigna «$codPlan». Corríjalo en Configuración, pestaña Equipo.' : ' (identifica sus activos y fotos al consolidar).'}'),
  ];
  final salidas = <_Punto>[
    _Punto(st['activos'] != 0, 'Activos registrados', '${st['activos']} activos · ${st['anulados']} anulados'),
    _Punto(sinFicha == 0, 'Fichas completas', sinFicha == 0 ? 'Todas las fichas están completas' : '$sinFicha activos con la ficha pendiente', aviso: sinFicha > 0),
    _Punto(sinFoto == 0, 'Fotografías', sinFoto == 0 ? 'Todos los activos tienen foto' : '$sinFoto activos sin foto', aviso: sinFoto > 0),
    _Punto((st['sin_sticker'] as num) == 0, 'Stickers impresos', (st['sin_sticker'] as num) == 0 ? 'Todos impresos' : '${st['sin_sticker']} pendientes de imprimir', aviso: (st['sin_sticker'] as num) > 0),
  ];
  return _Estado(entradas, salidas, ConfigEntidadResumen(plan, ent.codInventariador, ent.nombreInventariador));
});

class CarpetaTrabajoScreen extends ConsumerStatefulWidget {
  const CarpetaTrabajoScreen({super.key});
  @override
  ConsumerState<CarpetaTrabajoScreen> createState() => _CarpetaTrabajoScreenState();
}

class _CarpetaTrabajoScreenState extends ConsumerState<CarpetaTrabajoScreen> {
  bool _ocupado = false;

  Future<void> _compartir(Future<File> Function() generar, String texto) async {
    setState(() => _ocupado = true);
    try {
      final f = await generar();
      await Share.shareXFiles([XFile(f.path)], text: texto);
    } catch (e) {
      if (mounted) aviso(context, mensajeError(e), error: true);
    } finally {
      if (mounted) setState(() => _ocupado = false);
    }
  }

  Widget _lista(String titulo, IconData icono, List<_Punto> pts) => Card(
        child: Padding(
          padding: const EdgeInsets.all(14),
          child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            Row(children: [Ic(icono), const SizedBox(width: 10), Expanded(child: Text(titulo, style: Theme.of(context).textTheme.titleMedium))]),
            const SizedBox(height: 8),
            for (final p in pts)
              Padding(
                padding: const EdgeInsets.symmetric(vertical: 4),
                child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
                  Ic(p.ok ? Icons.check_circle : (p.aviso ? Icons.warning_amber : Icons.cancel), size: 16, color: p.ok ? Colors.green.shade700 : (p.aviso ? Colors.orange.shade800 : Colors.red.shade700)),
                  const SizedBox(width: 10),
                  Expanded(child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                    Text(p.titulo, style: const TextStyle(fontWeight: FontWeight.w600)),
                    Text(p.detalle, style: Theme.of(context).textTheme.bodySmall),
                  ])),
                ]),
              ),
          ]),
        ),
      );

  Widget _plan(ConfigEntidadResumen e) {
    final p = e.plan;
    if (p.isEmpty) {
      return const Card(
        color: Color(0xFFFFF8E1),
        child: Padding(
          padding: EdgeInsets.all(14),
          child: Text('Todavía no ha instalado una carpeta de trabajo del coordinador. Si trabaja solo con esta aplicación, ignore este cuadro; si su equipo usa el sistema web, pida la carpeta (ZIP) e instálela en Paquetes y consolidación > Importar.'),
        ),
      );
    }
    String f(String k) => p[k] ?? '';
    return Card(
      color: const Color(0xFFE8F5E9),
      child: Padding(
        padding: const EdgeInsets.all(14),
        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Row(children: [const Ic(Icons.assignment_ind), const SizedBox(width: 10), Expanded(child: Text('Mi plan de trabajo', style: Theme.of(context).textTheme.titleMedium))]),
          const SizedBox(height: 8),
          Text('Inventariador: ${f('plan_inventariador')} (${f('plan_cod_inv')})', style: const TextStyle(fontWeight: FontWeight.w600)),
          if (f('plan_coordinador').isNotEmpty) Text('Coordinador: ${f('plan_coordinador')}'),
          if (f('plan_fecha_ini').isNotEmpty || f('plan_fecha_fin').isNotEmpty) Text('Fechas: ${f('plan_fecha_ini')}  hasta  ${f('plan_fecha_fin')}'),
          if (f('plan_edificios').isNotEmpty) Text('Edificios / ambientes asignados: ${f('plan_edificios')}'),
          if (f('plan_instrucciones').isNotEmpty) ...[const SizedBox(height: 6), Text(f('plan_instrucciones'))],
        ]),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final est = ref.watch(carpetaTrabajoProvider);
    final svc = ref.read(paqueteServiceProvider);
    return Scaffold(
      appBar: AppBar(title: const Text('Mi carpeta de trabajo')),
      body: Stack(children: [
        est.when(
          loading: () => const Center(child: CircularProgressIndicator()),
          error: (e, _) => Center(child: Text('Error: $e')),
          data: (s) => ListView(padding: const EdgeInsets.all(16), children: espaciar([
            _plan(s.ent),
            _lista('ANTES de salir a campo', Icons.fact_check, s.entradas),
            Card(
              child: Padding(
                padding: const EdgeInsets.all(14),
                child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                  Text('¿Qué contiene la carpeta de trabajo del coordinador?', style: Theme.of(context).textTheme.titleSmall?.copyWith(color: kAzulOscuro)),
                  const SizedBox(height: 6),
                  const Text('• Datos de la entidad y de la empresa ejecutora\n• Logos (carpeta config/)\n• Formato del código (longitudes)\n• Catálogo de cuentas y auxiliares\n• Edificios y ambientes que le tocan\n• Su código de inventariador y su plan (fechas e instrucciones)\n\nSe instala en Paquetes y consolidación > «Importar paquetes».'),
                  const SizedBox(height: 8),
                  Align(alignment: Alignment.centerRight, child: OutlinedButton.icon(onPressed: () => Navigator.push(context, MaterialPageRoute<void>(builder: (_) => const PaquetesScreen())), icon: const Ic(Icons.merge_type), label: const Text('Instalar carpeta'))),
                ]),
              ),
            ),
            _lista('AL TERMINAR: revise antes de entregar', Icons.rule, s.salidas),
            Card(
              child: Padding(
                padding: const EdgeInsets.all(14),
                child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                  Row(children: [const Ic(Icons.upload_file), const SizedBox(width: 10), Expanded(child: Text('Entregar mi trabajo al coordinador', style: Theme.of(context).textTheme.titleMedium))]),
                  const SizedBox(height: 8),
                  const Text('Crea UNA carpeta comprimida (ZIP) con el Excel de todo su trabajo y las fotos. Envíela por WhatsApp, correo, Bluetooth o cable. El sistema web la reconoce y la consolida en la base de datos.'),
                  const SizedBox(height: 10),
                  FilledButton.icon(
                    onPressed: _ocupado ? null : () => _compartir(() => svc.exportarZip(prefijo: 'ENTREGA'), 'Entrega de inventariación'),
                    icon: const Ic(Icons.folder_zip),
                    label: const Text('Crear carpeta de entrega (ZIP)'),
                  ),
                  const SizedBox(height: 8),
                  OutlinedButton.icon(
                    onPressed: _ocupado ? null : () => _compartir(BackupService.crear, 'Respaldo JB-Activos'),
                    icon: const Ic(Icons.backup),
                    label: const Text('Respaldo completo (recomendado)'),
                  ),
                  const SizedBox(height: 6),
                  Text('Entregue el ZIP y conserve el respaldo hasta que el coordinador confirme la consolidación.', style: Theme.of(context).textTheme.bodySmall),
                ]),
              ),
            ),
            Align(alignment: Alignment.centerRight, child: TextButton.icon(onPressed: () => Navigator.push(context, MaterialPageRoute<void>(builder: (_) => const ConfigScreen())), icon: const Ic(Icons.settings, size: 16), label: const Text('Configuración del equipo'))),
          ])),
        ),
        if (_ocupado) const ColoredBox(color: Color(0x66000000), child: Center(child: CircularProgressIndicator())),
      ]),
    );
  }
}
