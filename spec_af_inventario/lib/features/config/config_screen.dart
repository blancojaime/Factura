import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../core/models/entidad.dart';
import '../../core/seguridad/auth_service.dart';
import '../inicio/activacion_screen.dart';
import '../../core/providers/providers.dart';
import '../../core/utils/codificacion.dart';
import '../../core/widgets/comunes.dart';

/// Configuración y mantenimiento: entidad y logos, codificación, equipo y etiquetas.
class ConfigScreen extends StatelessWidget {
  const ConfigScreen({super.key});

  @override
  Widget build(BuildContext context) {
    return DefaultTabController(
      length: 5,
      child: Scaffold(
        appBar: AppBar(
          title: const Text('Configuración'),
          bottom: const TabBar(isScrollable: true, tabs: [
            Tab(icon: Ic(Icons.business), text: 'Entidad'),
            Tab(icon: Ic(Icons.pin), text: 'Codificación'),
            Tab(icon: Ic(Icons.phone_android), text: 'Equipo'),
            Tab(icon: Ic(Icons.people), text: 'Usuarios'),
            Tab(icon: Ic(Icons.warehouse), text: 'Unidad AF'),
          ]),
        ),
        body: const TabBarView(children: [_TabEntidad(), _TabCodificacion(), _TabEquipo(), _TabUsuarios(), _TabUnidadAf()]),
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
        return ListView(padding: const EdgeInsets.all(16), children: espaciar([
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
          FilledButton.icon(onPressed: () => _guardar(ent), icon: const Ic(Icons.save), label: const Text('Guardar entidad')),
        ]));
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
        return ListView(padding: const EdgeInsets.all(16), children: espaciar([
          Text('Estructura impresa: EDIFICIO-AMBIENTE-AUXILIAR CONTABLE (cuenta+auxiliar, sin punto)-CORRELATIVO', style: Theme.of(context).textTheme.titleSmall),
          const SizedBox(height: 4),
          const Text('El código impreso (sticker, QR, Excel, VSIAF) lleva 3 guiones (la cuenta y el auxiliar contable van unidos, sin punto) y no puede superar $kMaxCodigoAf caracteres en total: los 5 segmentos suman como máximo $kMaxDigitosCodigo dígitos. Por defecto: 3-2-2-3-2 → 025-02-35021-01.'),
          const SizedBox(height: 12),
          _fila('Edificio', c.lenEdif, (v) => setState(() => _cfg = c.copyWith(lenEdif: v))),
          _fila('Ambiente', c.lenAmb, (v) => setState(() => _cfg = c.copyWith(lenAmb: v))),
          _fila('Cuenta (parte del auxiliar contable)', c.lenCta, (v) => setState(() => _cfg = c.copyWith(lenCta: v))),
          _fila('Auxiliar (parte del auxiliar contable)', c.lenAux, (v) => setState(() => _cfg = c.copyWith(lenAux: v))),
          _fila('Correlativo', c.lenCorr, (v) => setState(() => _cfg = c.copyWith(lenCorr: v))),
          const Divider(),
          Text('Total impreso: ${c.totalImpreso} / $kMaxCodigoAf caracteres (${c.total} dígitos + $kSeparadoresCodigo separadores)',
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
            icon: const Ic(Icons.save),
            label: const Text('Guardar codificación'),
          ),
        ]));
      },
    );
  }

  String _ejemplo(ConfigCodificacion c) {
    if (c.validar() != null) return '—';
    String p(int n, int l) => n.toString().padLeft(l, '0');
    final x = '${p(25, c.lenEdif)}-${p(2, c.lenAmb)}-${p(35, c.lenCta)}${p(21, c.lenAux)}-${p(1, c.lenCorr)}';
    return '$x  (${x.length} caracteres)';
  }

  Widget _fila(String t, int v, ValueChanged<int> onChanged) => Row(children: [
        Expanded(child: Text(t)),
        IconButton(onPressed: v > 1 ? () => onChanged(v - 1) : null, icon: const Ic(Icons.remove_circle_outline)),
        SizedBox(width: 28, child: Text('$v', textAlign: TextAlign.center)),
        IconButton(onPressed: v < 9 ? () => onChanged(v + 1) : null, icon: const Ic(Icons.add_circle_outline)),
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
        return ListView(padding: const EdgeInsets.all(16), children: espaciar([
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
            IconButton(onPressed: _cols > 1 ? () => setState(() => _cols--) : null, icon: const Ic(Icons.remove_circle_outline)),
            Text('$_cols'),
            IconButton(onPressed: _cols < 5 ? () => setState(() => _cols++) : null, icon: const Ic(Icons.add_circle_outline)),
          ]),
          Row(children: [
            const Expanded(child: Text('Filas por hoja')),
            IconButton(onPressed: _filas > 1 ? () => setState(() => _filas--) : null, icon: const Ic(Icons.remove_circle_outline)),
            Text('$_filas'),
            IconButton(onPressed: _filas < 14 ? () => setState(() => _filas++) : null, icon: const Ic(Icons.add_circle_outline)),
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
            icon: const Ic(Icons.save),
            label: const Text('Guardar'),
          ),
        ]));
      },
    );
  }
}


// ───────────────────────── Usuarios ─────────────────────────
class _TabUsuarios extends ConsumerWidget {
  const _TabUsuarios();

  Future<void> _editar(BuildContext context, WidgetRef ref, Usuario? u) async {
    final usr = TextEditingController(text: u?.usuario ?? ''), nom = TextEditingController(text: u?.nombre ?? '');
    final cargo = TextEditingController(text: u?.cargo ?? ''), clave = TextEditingController();
    var rol = u?.rol ?? kRolInventariador;
    var activo = u?.activo ?? true;
    final ok = await showDialog<bool>(
      context: context,
      builder: (c) => StatefulBuilder(
        builder: (c, set) => AlertDialog(
          title: Text(u == null ? 'Nuevo usuario' : 'Editar usuario'),
          content: SingleChildScrollView(
            child: Column(mainAxisSize: MainAxisSize.min, children: [
              TextField(controller: usr, enabled: u == null, decoration: const InputDecoration(labelText: 'Usuario (sin espacios)')),
              TextField(controller: nom, decoration: const InputDecoration(labelText: 'Nombre completo')),
              TextField(controller: cargo, decoration: const InputDecoration(labelText: 'Cargo')),
              DropdownButtonFormField<String>(
                value: rol,
                decoration: const InputDecoration(labelText: 'Rol'),
                items: [for (final r in kRoles) DropdownMenuItem(value: r, child: Text(nombreRol(r)))],
                onChanged: (v) => set(() => rol = v!),
              ),
              TextField(controller: clave, obscureText: true, decoration: InputDecoration(labelText: u == null ? 'Contraseña (mín. 6)' : 'Nueva contraseña (vacío = no cambiar)')),
              if (u != null) SwitchListTile(contentPadding: EdgeInsets.zero, title: const Text('Usuario activo'), value: activo, onChanged: (v) => set(() => activo = v)),
            ]),
          ),
          actions: [
            TextButton(onPressed: () => Navigator.pop(c, false), child: const Text('Cancelar')),
            FilledButton(onPressed: () => Navigator.pop(c, true), child: const Text('Guardar')),
          ],
        ),
      ),
    );
    if (ok != true) return;
    try {
      final auth = ref.read(authServiceProvider);
      if (u == null) {
        await auth.crear(usuario: usr.text, nombre: nom.text, cargo: cargo.text, rol: rol, clave: clave.text);
      } else {
        await auth.actualizar(u.id, nombre: nom.text, cargo: cargo.text, rol: rol, activo: activo);
        if (clave.text.isNotEmpty) await auth.cambiarClave(u.id, clave.text);
      }
      ref.refrescar();
    } catch (e) {
      if (context.mounted) aviso(context, mensajeError(e), error: true);
    }
  }

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final async = ref.watch(usuariosProvider);
    final yo = ref.watch(sesionProvider);
    final lic = ref.watch(licenciaProvider).valueOrNull;
    return Scaffold(
      floatingActionButton: FloatingActionButton.extended(onPressed: () => _editar(context, ref, null), icon: const Ic(Icons.person_add), label: const Text('Nuevo usuario')),
      body: async.when(
        loading: () => const Center(child: CircularProgressIndicator()),
        error: (e, _) => Center(child: Text('$e')),
        data: (lista) => ListView(padding: const EdgeInsets.only(bottom: 90), children: [
          if (lic != null)
            Card(
              margin: const EdgeInsets.all(12),
              child: ListTile(
                leading: const Ic(Icons.verified_user),
                title: Text(lic.resumen),
                subtitle: Text('ID de equipo: ${lic.idEquipo}'),
                trailing: const Ic(Icons.chevron_right),
                onTap: () => Navigator.push(context, MaterialPageRoute<void>(builder: (_) => ActivacionScreen(info: lic))),
              ),
            ),
          for (final u in lista)
            ListTile(
              leading: CircleAvatar(child: Icon(u.esAdmin ? Icons.admin_panel_settings : Icons.person)),
              title: Text('${u.nombre}${u.id == yo?.id ? ' (usted)' : ''}'),
              subtitle: Text('${u.usuario} · ${nombreRol(u.rol)}${u.activo ? '' : ' · INACTIVO'}'),
              onTap: () => _editar(context, ref, u),
            ),
          const Padding(
            padding: EdgeInsets.all(16),
            child: Text('Administrador: todo. Inventariador: inventario y codificación. Unidad de Activos Fijos: recepción, almacén y entregas.'),
          ),
        ]),
      ),
    );
  }
}

// ───────────────────────── Unidad de Activos Fijos ─────────────────────────
class _TabUnidadAf extends ConsumerStatefulWidget {
  const _TabUnidadAf();
  @override
  ConsumerState<_TabUnidadAf> createState() => _TabUnidadAfState();
}

class _TabUnidadAfState extends ConsumerState<_TabUnidadAf> {
  final _unidad = TextEditingController(), _jefe = TextEditingController(), _cargo = TextEditingController();
  final _ce = TextEditingController(), _ca = TextEditingController();
  bool _modulo = false, _cargado = false;

  @override
  Widget build(BuildContext context) {
    final async = ref.watch(entidadProvider);
    return async.when(
      loading: () => const Center(child: CircularProgressIndicator()),
      error: (e, _) => Center(child: Text('$e')),
      data: (ent) {
        if (!_cargado) {
          _cargado = true;
          _modulo = ent.moduloAlmacen;
          _unidad.text = ent.unidadAf;
          _jefe.text = ent.jefeUnidadAf;
          _cargo.text = ent.cargoJefeUnidadAf;
          _ce.text = ent.almacenCodEdif;
          _ca.text = ent.almacenCodAmb;
        }
        return ListView(padding: const EdgeInsets.all(16), children: espaciar([
          Text('Unidad de Activos Fijos', style: Theme.of(context).textTheme.titleMedium),
          const SizedBox(height: 4),
          const Text('Módulo para activos NUEVOS: Acta de Conformidad del proveedor → Ingreso a almacén → Salida y Acta de entrega a la unidad solicitante. '
              'Es independiente del inventario de la empresa contratada: la Unidad continúa la metodología y la codificación una vez concluido el inventario.'),
          SwitchListTile(contentPadding: EdgeInsets.zero, title: const Text('Habilitar módulo de almacén'), value: _modulo, onChanged: (v) => setState(() => _modulo = v)),
          TextField(controller: _unidad, decoration: const InputDecoration(labelText: 'Nombre de la unidad')),
          TextField(controller: _jefe, decoration: const InputDecoration(labelText: 'Responsable de la unidad (firma de entrega)')),
          TextField(controller: _cargo, decoration: const InputDecoration(labelText: 'Cargo del responsable')),
          const SizedBox(height: 12),
          const Text('Ubicación del almacén (códigos de edificio y ambiente ya registrados; opcional, se propone al registrar ingresos):'),
          Row(children: [
            Expanded(child: TextField(controller: _ce, decoration: const InputDecoration(labelText: 'Cód. edificio'))),
            const SizedBox(width: 8),
            Expanded(child: TextField(controller: _ca, decoration: const InputDecoration(labelText: 'Cód. ambiente'))),
          ]),
          const SizedBox(height: 16),
          FilledButton.icon(
            onPressed: () async {
              try {
                await ref.read(repositoryProvider).setEntidad(ent.copyWith(
                    moduloAlmacen: _modulo, unidadAf: _unidad.text.trim(), jefeUnidadAf: _jefe.text.trim(), cargoJefeUnidadAf: _cargo.text.trim(),
                    almacenCodEdif: _ce.text.trim(), almacenCodAmb: _ca.text.trim()));
                ref.refrescar();
                if (context.mounted) aviso(context, 'Unidad de Activos Fijos guardada');
              } catch (e) {
                if (context.mounted) aviso(context, mensajeError(e), error: true);
              }
            },
            icon: const Ic(Icons.save),
            label: const Text('Guardar'),
          ),
        ]));
      },
    );
  }
}
