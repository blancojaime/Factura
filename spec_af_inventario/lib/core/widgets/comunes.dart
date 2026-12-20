import 'dart:io';

import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:share_plus/share_plus.dart';
import 'package:image_picker/image_picker.dart';
import 'package:sqflite/sqflite.dart';

import '../db/repository.dart';
import '../providers/providers.dart';
import '../utils/foto_service.dart';

void aviso(BuildContext c, String msg, {bool error = false}) {
  ScaffoldMessenger.of(c)
    ..hideCurrentSnackBar()
    ..showSnackBar(SnackBar(
      content: Text(msg),
      backgroundColor: error ? Colors.red.shade700 : null,
      duration: Duration(seconds: error ? 6 : 3),
    ));
}

/// Traduce excepciones técnicas a mensajes entendibles.
String mensajeError(Object e) {
  if (e is DatabaseException) {
    final s = e.toString();
    if (s.contains('FOREIGN KEY')) {
      return 'No se puede completar: hay registros relacionados (por ejemplo, activos que usan este elemento).';
    }
    if (s.contains('UNIQUE')) return 'Ya existe un registro con ese código.';
  }
  return e.toString().replaceFirst('Exception: ', '');
}

Future<bool> confirmar(BuildContext c, String titulo, String mensaje, {String ok = 'Eliminar'}) async {
  final r = await showDialog<bool>(
    context: c,
    builder: (_) => AlertDialog(
      title: Text(titulo),
      content: Text(mensaje),
      actions: [
        TextButton(onPressed: () => Navigator.pop(c, false), child: const Text('Cancelar')),
        FilledButton(onPressed: () => Navigator.pop(c, true), child: Text(ok)),
      ],
    ),
  );
  return r ?? false;
}

String? requerido(String? v) => (v == null || v.trim().isEmpty) ? 'Campo obligatorio' : null;
String? soloDigitos(String? v) {
  if (v == null || v.trim().isEmpty) return 'Campo obligatorio';
  return RegExp(r'^\d+$').hasMatch(v.trim()) ? null : 'Solo dígitos';
}

String? nullSiVacio(String? s) => (s == null || s.trim().isEmpty) ? null : s.trim();

/// Selector de foto con miniatura: cámara, galería o quitar.
class FotoPicker extends StatelessWidget {
  const FotoPicker({super.key, required this.etiqueta, required this.ruta, required this.onChanged, this.prefijo = 'foto'});
  final String etiqueta;
  final String? ruta;
  final ValueChanged<String?> onChanged;
  final String prefijo;

  Future<void> _tomar(BuildContext c, ImageSource s) async {
    try {
      final nueva = await FotoService.capturar(s, prefijo: prefijo);
      if (nueva != null) onChanged(nueva);
    } catch (e) {
      if (c.mounted) aviso(c, 'No se pudo obtener la foto: $e', error: true);
    }
  }

  void _menu(BuildContext c) {
    showModalBottomSheet<void>(
      context: c,
      builder: (_) => SafeArea(
        child: Wrap(children: [
          ListTile(
            leading: const Icon(Icons.photo_camera),
            title: const Text('Tomar foto'),
            onTap: () {
              Navigator.pop(c);
              _tomar(c, ImageSource.camera);
            },
          ),
          ListTile(
            leading: const Icon(Icons.photo_library),
            title: const Text('Elegir de la galería'),
            onTap: () {
              Navigator.pop(c);
              _tomar(c, ImageSource.gallery);
            },
          ),
          if (ruta != null)
            ListTile(
              leading: const Icon(Icons.delete_outline),
              title: const Text('Quitar foto'),
              onTap: () {
                Navigator.pop(c);
                onChanged(null);
              },
            ),
        ]),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    return Column(mainAxisSize: MainAxisSize.min, children: [
      InkWell(
        onTap: () => _menu(context),
        child: Container(
          width: 96,
          height: 96,
          decoration: BoxDecoration(
            border: Border.all(color: Theme.of(context).colorScheme.outline),
            borderRadius: BorderRadius.circular(8),
          ),
          clipBehavior: Clip.antiAlias,
          child: ruta == null ? const Icon(Icons.add_a_photo_outlined, size: 32) : MiniaturaFoto(ruta: ruta!),
        ),
      ),
      const SizedBox(height: 4),
      Text(etiqueta, style: Theme.of(context).textTheme.labelSmall),
    ]);
  }
}

class MiniaturaFoto extends StatelessWidget {
  const MiniaturaFoto({super.key, required this.ruta, this.fit = BoxFit.cover});
  final String ruta;
  final BoxFit fit;

  @override
  Widget build(BuildContext context) {
    return FutureBuilder<File>(
      future: FotoService.resolver(ruta),
      builder: (_, s) {
        final f = s.data;
        if (f == null || !f.existsSync()) return const Center(child: Icon(Icons.broken_image_outlined));
        return Image.file(f, fit: fit, cacheWidth: 400);
      },
    );
  }
}

Future<void> compartirArchivo(File f, {String? texto}) =>
    Share.shareXFiles([XFile(f.path)], text: texto);

/// Selector con búsqueda de auxiliar contable. Al elegir un auxiliar queda determinada su cuenta.
Future<Fila?> elegirAuxiliar(BuildContext context) {
  return showModalBottomSheet<Fila>(
    context: context,
    isScrollControlled: true,
    useSafeArea: true,
    builder: (_) => const _AuxiliarSheet(),
  );
}

class _AuxiliarSheet extends ConsumerStatefulWidget {
  const _AuxiliarSheet();
  @override
  ConsumerState<_AuxiliarSheet> createState() => _AuxiliarSheetState();
}

class _AuxiliarSheetState extends ConsumerState<_AuxiliarSheet> {
  String _q = '';

  @override
  Widget build(BuildContext context) {
    final async = ref.watch(auxiliaresConCuentaProvider);
    return DraggableScrollableSheet(
      expand: false,
      initialChildSize: 0.9,
      builder: (_, ctrl) => Column(children: [
        Padding(
          padding: const EdgeInsets.fromLTRB(12, 12, 12, 4),
          child: TextField(
            autofocus: true,
            decoration: const InputDecoration(prefixIcon: Icon(Icons.search), hintText: 'Buscar auxiliar (silla, mesa, camilla…)'),
            onChanged: (v) => setState(() => _q = v.trim().toLowerCase()),
          ),
        ),
        Padding(
          padding: const EdgeInsets.symmetric(horizontal: 12),
          child: Align(
            alignment: Alignment.centerLeft,
            child: TextButton.icon(
              icon: const Icon(Icons.add_circle),
              label: const Text('¿No está en la lista? Crear auxiliar nuevo'),
              onPressed: () async {
                final nuevo = await crearAuxiliarRapido(context, ref, sugerencia: _q);
                if (nuevo != null && context.mounted) Navigator.pop(context, nuevo);
              },
            ),
          ),
        ),
        Expanded(
          child: async.when(
            loading: () => const Center(child: CircularProgressIndicator()),
            error: (e, _) => Center(child: Text('$e')),
            data: (lista) {
              final f = lista
                  .where((x) => _q.isEmpty || '${x['cod_aux']} ${x['des_auxiliar']} ${x['descripcion_cuenta']}'.toLowerCase().contains(_q))
                  .toList();
              if (lista.isEmpty) {
                return const Center(child: Padding(padding: EdgeInsets.all(24), child: Text('No hay auxiliares. Importe el catálogo contable primero.', textAlign: TextAlign.center)));
              }
              return ListView.separated(
                controller: ctrl,
                itemCount: f.length,
                separatorBuilder: (_, __) => const Divider(height: 1),
                itemBuilder: (_, i) => ListTile(
                  title: Text('${f[i]['cod_aux']} · ${f[i]['des_auxiliar']}'),
                  subtitle: Text('Cuenta ${f[i]['cod_cta']} · ${f[i]['descripcion_cuenta']}'),
                  onTap: () => Navigator.pop(context, f[i]),
                ),
              );
            },
          ),
        ),
      ]),
    );
  }
}

/// Selector de logo (galería o cámara); se guarda en `config/` como PNG.
class LogoPicker extends StatelessWidget {
  const LogoPicker({super.key, required this.etiqueta, required this.ruta, required this.onChanged});
  final String etiqueta;
  final String? ruta;
  final ValueChanged<String?> onChanged;

  @override
  Widget build(BuildContext context) {
    Future<void> tomar(ImageSource s) async {
      try {
        final r = await FotoService.capturarLogo(s);
        if (r != null) onChanged(r);
      } catch (e) {
        if (context.mounted) aviso(context, 'No se pudo obtener el logo: $e', error: true);
      }
    }

    return Row(children: [
      Container(
        width: 84,
        height: 84,
        decoration: BoxDecoration(border: Border.all(color: Theme.of(context).colorScheme.outline), borderRadius: BorderRadius.circular(8)),
        clipBehavior: Clip.antiAlias,
        child: ruta == null ? const Icon(Icons.image_outlined, size: 32) : MiniaturaFoto(ruta: ruta!, fit: BoxFit.contain),
      ),
      const SizedBox(width: 12),
      Expanded(
        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Text(etiqueta, style: Theme.of(context).textTheme.titleSmall),
          Wrap(spacing: 8, children: [
            OutlinedButton.icon(onPressed: () => tomar(ImageSource.gallery), icon: const Icon(Icons.photo_library, size: 18), label: const Text('Galería')),
            OutlinedButton.icon(onPressed: () => tomar(ImageSource.camera), icon: const Icon(Icons.photo_camera, size: 18), label: const Text('Cámara')),
            if (ruta != null) TextButton(onPressed: () => onChanged(null), child: const Text('Quitar')),
          ]),
        ]),
      ),
    ]);
  }
}


/// Atajo para crear un auxiliar contable nuevo: se elige la cuenta, se escribe la descripción
/// y el sistema asigna automáticamente el siguiente correlativo dentro de la cuenta.
/// Devuelve la fila del auxiliar (con su cuenta) lista para usarse.
Future<Fila?> crearAuxiliarRapido(BuildContext context, WidgetRef ref, {String sugerencia = '', int? idCtaInicial}) async {
  final repo = ref.read(repositoryProvider);
  final cuentas = await repo.cuentas();
  if (!context.mounted) return null;
  if (cuentas.isEmpty) {
    aviso(context, 'Primero registre o importe al menos una cuenta contable (Catálogo contable).', error: true);
    return null;
  }
  var idCta = idCtaInicial ?? (cuentas.first['id_cta'] as int);
  String? tipo;
  final desc = TextEditingController(text: sugerencia);
  String proximo = '';
  Future<void> calcular(StateSetter set) async {
    final p = await repo.siguienteCodAux(idCta);
    set(() => proximo = p);
  }

  final ok = await showDialog<bool>(
    context: context,
    builder: (c) => StatefulBuilder(builder: (c, set) {
      if (proximo.isEmpty) calcular(set);
      return AlertDialog(
        title: const Text('Nuevo auxiliar contable'),
        content: SingleChildScrollView(
          child: Column(mainAxisSize: MainAxisSize.min, children: [
            DropdownButtonFormField<int>(
              value: idCta,
              isExpanded: true,
              decoration: const InputDecoration(labelText: 'Cuenta contable'),
              items: [for (final x in cuentas) DropdownMenuItem(value: x['id_cta'] as int, child: Text('${x['cod_cta']} · ${x['descripcion_cuenta']}', overflow: TextOverflow.ellipsis))],
              onChanged: (v) {
                set(() {
                  idCta = v!;
                  proximo = '';
                  tipo = null;
                });
              },
            ),
            TextField(controller: desc, textCapitalization: TextCapitalization.sentences, decoration: const InputDecoration(labelText: 'Descripción del auxiliar')),
            const SizedBox(height: 8),
            DropdownButtonFormField<String?>(
              value: tipo,
              decoration: const InputDecoration(labelText: 'Tipo de ficha'),
              items: [
                const DropdownMenuItem<String?>(value: null, child: Text('Heredar de la cuenta')),
                for (final t in kTiposFicha) DropdownMenuItem<String?>(value: t, child: Text(nombreTipoFicha(t))),
              ],
              onChanged: (v) => set(() => tipo = v),
            ),
            const SizedBox(height: 10),
            Text(proximo.isEmpty ? 'Calculando código…' : 'Código automático: $proximo', style: const TextStyle(fontWeight: FontWeight.bold)),
          ]),
        ),
        actions: [
          TextButton(onPressed: () => Navigator.pop(c, false), child: const Text('Cancelar')),
          FilledButton(onPressed: () => Navigator.pop(c, true), child: const Text('Crear')),
        ],
      );
    }),
  );
  if (ok != true) return null;
  try {
    final id = await repo.crearAuxiliarAuto(idCta, desc.text, tipoFicha: tipo);
    ref.refrescar();
    final todos = await repo.auxiliaresConCuenta();
    return todos.firstWhere((x) => x['id_aux_cta'] == id);
  } catch (e) {
    if (context.mounted) aviso(context, mensajeError(e), error: true);
    return null;
  }
}

/// Lista desplegable de responsable: por defecto el responsable del edificio; permite elegir
/// un nombre ya registrado o "Registrar otro nombre…". [onChanged] entrega `null` cuando se
/// usa el responsable del edificio (no se guarda un nombre propio del ambiente).
class ResponsableSelector extends ConsumerStatefulWidget {
  const ResponsableSelector({super.key, required this.idEdificio, required this.valor, required this.onChanged, this.etiqueta = 'Responsable del ambiente'});
  final int idEdificio;
  final String? valor;
  final ValueChanged<String?> onChanged;
  final String etiqueta;
  @override
  ConsumerState<ResponsableSelector> createState() => _ResponsableSelectorState();
}

class _ResponsableSelectorState extends ConsumerState<ResponsableSelector> {
  static const _otro = '\u0000OTRO';
  static const _igual = '\u0000EDIF';
  late Future<List<({String nombre, String? cargo})>> _nombres;
  late String? _valor = widget.valor;
  String? _edif;

  @override
  void initState() {
    super.initState();
    _nombres = ref.read(repositoryProvider).responsablesDeEdificio(widget.idEdificio);
  }

  Future<void> _nuevo() async {
    final c = TextEditingController();
    final r = await showDialog<String>(
      context: context,
      builder: (d) => AlertDialog(
        title: const Text('Registrar otro nombre'),
        content: TextField(controller: c, autofocus: true, textCapitalization: TextCapitalization.words, decoration: const InputDecoration(labelText: 'Nombre del responsable')),
        actions: [
          TextButton(onPressed: () => Navigator.pop(d), child: const Text('Cancelar')),
          FilledButton(onPressed: () => Navigator.pop(d, c.text.trim()), child: const Text('Aceptar')),
        ],
      ),
    );
    if (r != null && r.isNotEmpty) {
      setState(() => _valor = r);
      widget.onChanged(r);
    }
  }

  @override
  Widget build(BuildContext context) {
    return FutureBuilder(
      future: _nombres,
      builder: (_, s) {
        final lista = s.data ?? const <({String nombre, String? cargo})>[];
        _edif ??= lista.isEmpty ? null : lista.first.nombre;
        final nombres = <String>{for (final n in lista) n.nombre, if (_valor != null && _valor!.isNotEmpty) _valor!}.toList();
        final sel = (_valor == null || _valor!.isEmpty) ? _igual : _valor!;
        return DropdownButtonFormField<String>(
          value: sel,
          isExpanded: true,
          decoration: InputDecoration(labelText: widget.etiqueta, prefixIcon: const Icon(Icons.person_pin)),
          items: [
            DropdownMenuItem(value: _igual, child: Text(_edif == null ? 'Mismo responsable del edificio' : 'Del edificio: $_edif', overflow: TextOverflow.ellipsis)),
            for (final n in nombres)
              if (n != _edif) DropdownMenuItem(value: n, child: Text(n, overflow: TextOverflow.ellipsis)),
            const DropdownMenuItem(value: _otro, child: Text('➕ Registrar otro nombre…')),
          ],
          onChanged: (v) {
            if (v == _otro) {
              _nuevo();
            } else if (v == _igual) {
              setState(() => _valor = null);
              widget.onChanged(null);
            } else {
              setState(() => _valor = v);
              widget.onChanged(v);
            }
          },
        );
      },
    );
  }
}
