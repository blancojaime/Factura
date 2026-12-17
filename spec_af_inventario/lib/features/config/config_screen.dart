import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../core/models/entidad.dart';
import '../../core/providers/providers.dart';
import '../../core/utils/codificacion.dart';
import '../../core/widgets/comunes.dart';

/// Configuración y mantenimiento: entidad y logos, codificación, equipo y etiquetas.
class ConfigScreen extends StatelessWidget {
  const ConfigScreen({super.key});

  @override
  Widget build(BuildContext context) {
    return DefaultTabController(
      length: 3,
      child: Scaffold(
        appBar: AppBar(
          title: const Text('Configuración'),
          bottom: const TabBar(tabs: [
            Tab(text: 'Entidad'),
            Tab(text: 'Codificación'),
            Tab(text: 'Equipo'),
          ]),
        ),
        body: const TabBarView(children: [_TabEntidad(), _TabCodificacion(), _TabEquipo()]),
      ),
    );
  }
}

// ───────────────────────── Entidad ─────────────────────────
class _TabEntidad extends ConsumerStatefulWidget {
  const _TabEntidad();
  @override
  ConsumerState<_TabEntidad> createState() => _TabEntidadState();
}

class _TabEntidadState extends ConsumerState<_TabEntidad> {
  final _c = {for (final k in ['nombre', 'sigla', 'ejecutora', 'titulo', 'dir', 'email', 'cel']) k: TextEditingController()};
  String? _logo;
  String? _logoEj;
  bool _cargado = false;

  void _cargar(ConfigEntidad e) {
    if (_cargado) return;
    _cargado = true;
    _c['nombre']!.text = e.nombre;
    _c['sigla']!.text = e.sigla;
    _c['ejecutora']!.text = e.ejecutora;
    _c['titulo']!.text = e.tituloServicio;
    _c['dir']!.text = e.pieDireccion;
    _c['email']!.text = e.pieEmail;
    _c['cel']!.text = e.pieCelular;
    _logo = e.logo;
    _logoEj = e.logoEjecutora;
  }

  @override
  void dispose() {
    for (final c in _c.values) {
      c.dispose();
    }
    super.dispose();
  }

  Future<void> _guardar(ConfigEntidad base) async {
    final nueva = base.copyWith(
      nombre: _c['nombre']!.text.trim(),
      sigla: _c['sigla']!.text.trim(),
      logo: _logo,
      ejecutora: _c['ejecutora']!.text.trim(),
      logoEjecutora: _logoEj,
      tituloServicio: _c['titulo']!.text.trim().isEmpty ? null : _c['titulo']!.text.trim(),
      pieDireccion: _c['dir']!.text.trim(),
      pieEmail: _c['email']!.text.trim(),
      pieCelular: _c['cel']!.text.trim(),
    );
    try {
      await ref.read(repositoryProvider).setEntidad(nueva);
      ref.refrescar();
      if (mounted) aviso(context, 'Datos de la entidad guardados');
    } catch (e) {
      if (mounted) aviso(context, mensajeError(e), error: true);
    }
  }

  @override
  Widget build(BuildContext context) {
    final async = ref.watch(entidadProvider);
    return async.when(
      loading: () => const Center(child: CircularProgressIndicator()),
      error: (e, _) => Center(child: Text('$e')),
      data: (ent) {
        _cargar(ent);
        const sep = SizedBox(height: 12);
        return ListView(padding: const EdgeInsets.all(16), children: [
          Text('Entidad contratante', style: Theme.of(context).textTheme.titleMedium),
          sep,
          TextField(controller: _c['nombre'], decoration: const InputDecoration(labelText: 'Nombre de la entidad *', hintText: 'Gobierno Autónomo Municipal de Sorata')),
          sep,
          TextField(controller: _c['sigla'], decoration: const InputDecoration(labelText: 'Sigla (se imprime vertical en el sticker)', hintText: 'GAMS'), maxLength: 6, textCapitalization: TextCapitalization.characters),
          LogoPicker(etiqueta: 'Logo de la entidad', ruta: _logo, onChanged: (v) => setState(() => _logo = v)),
          const Divider(height: 32),
          Text('Empresa ejecutora (acta de visita)', style: Theme.of(context).textTheme.titleMedium),
          sep,
          TextField(controller: _c['ejecutora'], decoration: const InputDecoration(labelText: 'Nombre de la empresa ejecutora')),
          sep,
          TextField(controller: _c['titulo'], decoration: const InputDecoration(labelText: 'Título del servicio (encabezado del acta)'), maxLines: 2),
          sep,
          LogoPicker(etiqueta: 'Logo de la ejecutora', ruta: _logoEj, onChanged: (v) => setState(() => _logoEj = v)),
          sep,
          TextField(controller: _c['dir'], decoration: const InputDecoration(labelText: 'Pie de página: dirección')),
          sep,
          TextField(controller: _c['email'], decoration: const InputDecoration(labelText: 'Pie de página: correo'), keyboardType: TextInputType.emailAddress),
          sep,
          TextField(controller: _c['cel'], decoration: const InputDecoration(labelText: 'Pie de página: celular'), keyboardType: TextInputType.phone),
          const SizedBox(height: 16),
          FilledButton.icon(onPressed: () => _guardar(ent), icon: const Icon(Icons.save), label: const Text('Guardar entidad')),
        ]);
      },
    );
  }
}

// ───────────────────────── Codificación ─────────────────────────
class _TabCodificacion extends ConsumerStatefulWidget {
  const _TabCodificacion();
  @override
  ConsumerState<_TabCodificacion> createState() => _TabCodificacionState();
}

class _TabCodificacionState extends ConsumerState<_TabCodificacion> {
  ConfigCodificacion? _cfg;

  @override
  Widget build(BuildContext context) {
    final async = ref.watch(configProvider);
    return async.when(
      loading: () => const Center(child: CircularProgressIndicator()),
      error: (e, _) => Center(child: Text('$e')),
      data: (guardada) {
        final c = _cfg ?? guardada;
        final err = c.validar();
        return ListView(padding: const EdgeInsets.all(16), children: [
          Text('Estructura: EDIFICIO-AMBIENTE-CUENTA.AUXILIAR-CORRELATIVO', style: Theme.of(context).textTheme.titleSmall),
          const SizedBox(height: 4),
          const Text('Los guiones y el punto solo separan al imprimir; el código completo tiene como máximo 15 dígitos.'),
          const SizedBox(height: 12),
          _fila('Edificio', c.lenEdif, (v) => setState(() => _cfg = c.copyWith(lenEdif: v))),
          _fila('Ambiente', c.lenAmb, (v) => setState(() => _cfg = c.copyWith(lenAmb: v))),
          _fila('Cuenta', c.lenCta, (v) => setState(() => _cfg = c.copyWith(lenCta: v))),
          _fila('Auxiliar', c.lenAux, (v) => setState(() => _cfg = c.copyWith(lenAux: v))),
          _fila('Correlativo', c.lenCorr, (v) => setState(() => _cfg = c.copyWith(lenCorr: v))),
          const Divider(),
          Text('Total: ${c.total} / $kMaxCodigoAf dígitos',
              style: Theme.of(context).textTheme.titleMedium?.copyWith(color: err == null ? null : Theme.of(context).colorScheme.error)),
          if (err != null) Text(err, style: TextStyle(color: Theme.of(context).colorScheme.error)),
          const SizedBox(height: 8),
          Text('Ejemplo: ${_ejemplo(c)}', style: const TextStyle(fontFamily: 'monospace', fontSize: 16)),
          const SizedBox(height: 8),
          const Text(
            'Aviso: cambiar las longitudes no modifica los códigos ya generados ni los stickers ya pegados. '
            'Defínalas antes de iniciar el inventario y use la misma configuración en todos los equipos.',
          ),
          const SizedBox(height: 16),
          FilledButton.icon(
            onPressed: err != null
                ? null
                : () async {
                    try {
                      await ref.read(repositoryProvider).setConfig(c);
                      ref.refrescar();
                      if (context.mounted) aviso(context, 'Configuración guardada');
                    } catch (e) {
                      if (context.mounted) aviso(context, mensajeError(e), error: true);
                    }
                  },
            icon: const Icon(Icons.save),
            label: const Text('Guardar codificación'),
          ),
        ]);
      },
    );
  }

  String _ejemplo(ConfigCodificacion c) {
    if (c.validar() != null) return '—';
    String p(int n, int l) => n.toString().padLeft(l, '0');
    return '${p(25, c.lenEdif)}-${p(2, c.lenAmb)}-${p(35, c.lenCta)}.${p(21, c.lenAux)}-${p(1, c.lenCorr)}';
  }

  Widget _fila(String t, int v, ValueChanged<int> onChanged) => Row(children: [
        Expanded(child: Text(t)),
        IconButton(onPressed: v > 1 ? () => onChanged(v - 1) : null, icon: const Icon(Icons.remove_circle_outline)),
        SizedBox(width: 28, child: Text('$v', textAlign: TextAlign.center)),
        IconButton(onPressed: v < 9 ? () => onChanged(v + 1) : null, icon: const Icon(Icons.add_circle_outline)),
      ]);
}

// ───────────────────────── Equipo y etiquetas ─────────────────────────
class _TabEquipo extends ConsumerStatefulWidget {
  const _TabEquipo();
  @override
  ConsumerState<_TabEquipo> createState() => _TabEquipoState();
}

class _TabEquipoState extends ConsumerState<_TabEquipo> {
  final _cod = TextEditingController();
  final _nom = TextEditingController();
  int _cols = 3;
  int _filas = 8;
  bool _cargado = false;

  @override
  void dispose() {
    _cod.dispose();
    _nom.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final async = ref.watch(entidadProvider);
    return async.when(
      loading: () => const Center(child: CircularProgressIndicator()),
      error: (e, _) => Center(child: Text('$e')),
      data: (ent) {
        if (!_cargado) {
          _cargado = true;
          _cod.text = ent.codInventariador;
          _nom.text = ent.nombreInventariador;
          _cols = ent.etiquetaCols;
          _filas = ent.etiquetaFilas;
        }
        return ListView(padding: const EdgeInsets.all(16), children: [
          Text('Este equipo (inventariador)', style: Theme.of(context).textTheme.titleMedium),
          const SizedBox(height: 4),
          const Text('El código identifica a quien registró cada activo y forma parte del nombre de las fotos y paquetes. '
              'Use un código distinto en cada teléfono (INV1, INV2, INV3…).'),
          const SizedBox(height: 12),
          TextField(controller: _cod, decoration: const InputDecoration(labelText: 'Código del inventariador *'), textCapitalization: TextCapitalization.characters, maxLength: 8),
          const SizedBox(height: 4),
          TextField(controller: _nom, decoration: const InputDecoration(labelText: 'Nombre del inventariador')),
          const Divider(height: 32),
          Text('Hoja de etiquetas', style: Theme.of(context).textTheme.titleMedium),
          const SizedBox(height: 8),
          Row(children: [
            const Expanded(child: Text('Columnas por hoja')),
            IconButton(onPressed: _cols > 1 ? () => setState(() => _cols--) : null, icon: const Icon(Icons.remove_circle_outline)),
            Text('$_cols'),
            IconButton(onPressed: _cols < 5 ? () => setState(() => _cols++) : null, icon: const Icon(Icons.add_circle_outline)),
          ]),
          Row(children: [
            const Expanded(child: Text('Filas por hoja')),
            IconButton(onPressed: _filas > 1 ? () => setState(() => _filas--) : null, icon: const Icon(Icons.remove_circle_outline)),
            Text('$_filas'),
            IconButton(onPressed: _filas < 14 ? () => setState(() => _filas++) : null, icon: const Icon(Icons.add_circle_outline)),
          ]),
          Text('${_cols * _filas} etiquetas por hoja A4 (por defecto 3 × 8 = 24).'),
          const SizedBox(height: 16),
          FilledButton.icon(
            onPressed: () async {
              final cod = _cod.text.trim().toUpperCase().replaceAll(RegExp(r'[^A-Z0-9]'), '');
              if (cod.isEmpty) {
                aviso(context, 'Escriba un código de inventariador (letras y números).', error: true);
                return;
              }
              try {
                await ref.read(repositoryProvider).setEntidad(ent.copyWith(
                    codInventariador: cod, nombreInventariador: _nom.text.trim(), etiquetaCols: _cols, etiquetaFilas: _filas));
                ref.refrescar();
                if (context.mounted) aviso(context, 'Guardado');
              } catch (e) {
                if (context.mounted) aviso(context, mensajeError(e), error: true);
              }
            },
            icon: const Icon(Icons.save),
            label: const Text('Guardar'),
          ),
        ]);
      },
    );
  }
}
