import 'package:file_picker/file_picker.dart';
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../core/db/repository.dart';
import '../../core/providers/providers.dart';
import '../../core/widgets/comunes.dart';

class CatalogoScreen extends ConsumerWidget {
  const CatalogoScreen({super.key});

  Future<void> _importar(BuildContext context, WidgetRef ref, {required bool cuentas}) async {
    try {
      final r = await FilePicker.platform.pickFiles(type: FileType.custom, allowedExtensions: ['xlsx'], withData: true);
      final bytes = r?.files.single.bytes;
      if (bytes == null) return;
      final svc = ref.read(excelServiceProvider);
      final msg = cuentas ? await svc.importarCuentas(bytes) : await svc.importarAuxiliares(bytes);
      ref.refrescar();
      if (!context.mounted) return;
      await showDialog<void>(
        context: context,
        builder: (d) => AlertDialog(
          title: const Text('Importación'),
          content: SingleChildScrollView(child: Text(msg)),
          actions: [TextButton(onPressed: () => Navigator.pop(d), child: const Text('Cerrar'))],
        ),
      );
    } catch (e) {
      if (context.mounted) aviso(context, 'No se pudo importar: ${mensajeError(e)}', error: true);
    }
  }

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final async = ref.watch(cuentasProvider);
    return Scaffold(
      appBar: AppBar(
        title: const Text('Catálogo contable'),
        actions: [
          PopupMenuButton<String>(
            icon: const Icon(Icons.upload_file),
            tooltip: 'Importar Excel',
            onSelected: (v) => _importar(context, ref, cuentas: v == 'cta'),
            itemBuilder: (_) => const [
              PopupMenuItem(value: 'cta', child: Text('Importar Plan de Cuentas (.xlsx)')),
              PopupMenuItem(value: 'aux', child: Text('Importar Auxiliares (.xlsx)')),
            ],
          ),
        ],
      ),
      floatingActionButton: FloatingActionButton.extended(
        onPressed: () => _dialogoCuenta(context, ref),
        icon: const Icon(Icons.add),
        label: const Text('Cuenta'),
      ),
      body: async.when(
        loading: () => const Center(child: CircularProgressIndicator()),
        error: (e, _) => Center(child: Text('$e')),
        data: (lista) => lista.isEmpty
            ? const Padding(
                padding: EdgeInsets.all(24),
                child: Center(
                  child: Text(
                    'Sin cuentas. Importe el Plan de Cuentas desde Excel (menú ⬆) con columnas:\n'
                    'cod_cta, partida, descripcion_partida, cuenta, descripcion_cuenta.\n\n'
                    'Auxiliares: cod_cta, cod_aux, des_auxiliar.',
                    textAlign: TextAlign.center,
                  ),
                ),
              )
            : ListView.builder(
                padding: const EdgeInsets.only(bottom: 88),
                itemCount: lista.length,
                itemBuilder: (_, i) => _CuentaTile(cuenta: lista[i]),
              ),
      ),
    );
  }
}

Future<void> _dialogoCuenta(BuildContext context, WidgetRef ref, [Fila? c]) async {
  final cod = TextEditingController(text: c?['cod_cta']?.toString() ?? '');
  final desc = TextEditingController(text: c?['descripcion_cuenta']?.toString() ?? '');
  final partida = TextEditingController(text: c?['partida']?.toString() ?? '');
  final dPartida = TextEditingController(text: c?['descripcion_partida']?.toString() ?? '');
  final cuenta = TextEditingController(text: c?['cuenta']?.toString() ?? '');
  final form = GlobalKey<FormState>();
  final ok = await showDialog<bool>(
    context: context,
    builder: (d) => AlertDialog(
      title: Text(c == null ? 'Nueva cuenta' : 'Editar cuenta'),
      content: Form(
        key: form,
        child: SingleChildScrollView(
          child: Column(mainAxisSize: MainAxisSize.min, children: [
            TextFormField(controller: cod, decoration: const InputDecoration(labelText: 'Código corto (ej. 01)'), keyboardType: TextInputType.number, validator: soloDigitos),
            const SizedBox(height: 10),
            TextFormField(controller: desc, decoration: const InputDecoration(labelText: 'Descripción cuenta *'), validator: requerido),
            const SizedBox(height: 10),
            TextFormField(controller: cuenta, decoration: const InputDecoration(labelText: 'Cuenta (nº contable)')),
            const SizedBox(height: 10),
            TextFormField(controller: partida, decoration: const InputDecoration(labelText: 'Partida')),
            const SizedBox(height: 10),
            TextFormField(controller: dPartida, decoration: const InputDecoration(labelText: 'Descripción partida')),
          ]),
        ),
      ),
      actions: [
        TextButton(onPressed: () => Navigator.pop(d, false), child: const Text('Cancelar')),
        FilledButton(onPressed: () { if (form.currentState!.validate()) Navigator.pop(d, true); }, child: const Text('Guardar')),
      ],
    ),
  );
  if (ok != true) return;
  try {
    await ref.read(repositoryProvider).guardarCuenta({
      'id_cta': c?['id_cta'],
      'cod_cta': cod.text.trim(),
      'descripcion_cuenta': desc.text.trim(),
      'cuenta': nullSiVacio(cuenta.text),
      'partida': nullSiVacio(partida.text),
      'descripcion_partida': nullSiVacio(dPartida.text),
    });
    ref.refrescar();
  } catch (e) {
    if (context.mounted) aviso(context, mensajeError(e), error: true);
  }
}

Future<void> _dialogoAux(BuildContext context, WidgetRef ref, int idCta, [Fila? x]) async {
  final cod = TextEditingController(text: x?['cod_aux']?.toString() ?? '');
  final des = TextEditingController(text: x?['des_auxiliar']?.toString() ?? '');
  final form = GlobalKey<FormState>();
  final ok = await showDialog<bool>(
    context: context,
    builder: (d) => AlertDialog(
      title: Text(x == null ? 'Nuevo auxiliar' : 'Editar auxiliar'),
      content: Form(
        key: form,
        child: Column(mainAxisSize: MainAxisSize.min, children: [
          TextFormField(controller: cod, decoration: const InputDecoration(labelText: 'Código corto (ej. 004)'), keyboardType: TextInputType.number, validator: soloDigitos),
          const SizedBox(height: 10),
          TextFormField(controller: des, decoration: const InputDecoration(labelText: 'Descripción *'), validator: requerido),
        ]),
      ),
      actions: [
        TextButton(onPressed: () => Navigator.pop(d, false), child: const Text('Cancelar')),
        FilledButton(onPressed: () { if (form.currentState!.validate()) Navigator.pop(d, true); }, child: const Text('Guardar')),
      ],
    ),
  );
  if (ok != true) return;
  try {
    await ref.read(repositoryProvider).guardarAuxiliar({
      'id_aux_cta': x?['id_aux_cta'],
      'id_cta': idCta,
      'cod_aux': cod.text.trim(),
      'des_auxiliar': des.text.trim(),
    });
    ref.refrescar();
  } catch (e) {
    if (context.mounted) aviso(context, mensajeError(e), error: true);
  }
}

class _CuentaTile extends ConsumerWidget {
  const _CuentaTile({required this.cuenta});
  final Fila cuenta;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final idCta = cuenta['id_cta'] as int;
    final aux = ref.watch(auxiliaresProvider(idCta));
    return ExpansionTile(
      leading: CircleAvatar(child: Text(cuenta['cod_cta'].toString())),
      title: Text(cuenta['descripcion_cuenta'].toString()),
      subtitle: Text('Cuenta ${cuenta['cuenta'] ?? '—'} · Partida ${cuenta['partida'] ?? '—'}'),
      children: [
        ...aux.maybeWhen(
          data: (l) => l.map((x) => ListTile(
                dense: true,
                contentPadding: const EdgeInsets.only(left: 72, right: 8),
                title: Text('${x['cod_aux']} · ${x['des_auxiliar']}'),
                onTap: () => _dialogoAux(context, ref, idCta, x),
                trailing: IconButton(
                  icon: const Icon(Icons.delete_outline, size: 20),
                  onPressed: () async {
                    if (!await confirmar(context, 'Eliminar auxiliar', '¿Eliminar "${x['des_auxiliar']}"?')) return;
                    try {
                      await ref.read(repositoryProvider).eliminarAuxiliar(x['id_aux_cta'] as int);
                      ref.refrescar();
                    } catch (e) {
                      if (context.mounted) aviso(context, mensajeError(e), error: true);
                    }
                  },
                ),
              )),
          orElse: () => const <Widget>[],
        ),
        OverflowBar(children: [
          TextButton.icon(onPressed: () => _dialogoAux(context, ref, idCta), icon: const Icon(Icons.add), label: const Text('Auxiliar')),
          TextButton.icon(onPressed: () => _dialogoCuenta(context, ref, cuenta), icon: const Icon(Icons.edit), label: const Text('Editar cuenta')),
          TextButton.icon(
            onPressed: () async {
              if (!await confirmar(context, 'Eliminar cuenta', 'Se eliminarán también sus auxiliares. ¿Continuar?')) return;
              try {
                await ref.read(repositoryProvider).eliminarCuenta(idCta);
                ref.refrescar();
              } catch (e) {
                if (context.mounted) aviso(context, mensajeError(e), error: true);
              }
            },
            icon: const Icon(Icons.delete_outline),
            label: const Text('Eliminar'),
          ),
        ]),
      ],
    );
  }
}
