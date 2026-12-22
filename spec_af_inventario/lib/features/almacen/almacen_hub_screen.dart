import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:intl/intl.dart';

import '../../app_theme.dart';
import '../../core/db/almacen_repository.dart';
import '../../core/db/repository.dart';
import '../../core/providers/providers.dart';
import '../../core/widgets/comunes.dart';
import 'acta_proveedor_form.dart';
import 'kardex_tab.dart';
import 'recepcion_form.dart';
import 'salida_form.dart';
import 'ubicacion_picker.dart';

final almacenDocsProvider = FutureProvider.autoDispose<List<Fila>>((ref) {
  ref.watch(refreshProvider);
  return ref.read(almacenRepoProvider).documentos();
});

final porRecepcionarProvider = FutureProvider.autoDispose<List<Fila>>((ref) {
  ref.watch(refreshProvider);
  return ref.read(almacenRepoProvider).porRecepcionar();
});

final existenciasProvider = FutureProvider.autoDispose<List<Fila>>((ref) {
  ref.watch(refreshProvider);
  return ref.read(almacenRepoProvider).existencias();
});

/// Módulo de la Unidad de Activos Fijos: recepción → ingreso a almacén → salida y entrega.
class AlmacenHubScreen extends ConsumerWidget {
  const AlmacenHubScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    return DefaultTabController(
      length: 4,
      child: Scaffold(
        appBar: AppBar(
          title: const Text('Unidad de Activos Fijos'),
          bottom: const TabBar(labelStyle: TextStyle(fontSize: 12, fontWeight: FontWeight.w600), unselectedLabelStyle: TextStyle(fontSize: 12), tabs: [
            Tab(icon: Ic(Icons.local_shipping), text: 'Recepción'),
            Tab(icon: Ic(Icons.warehouse), text: 'Almacén'),
            Tab(icon: Ic(Icons.table_chart), text: 'Kardex'),
            Tab(icon: Ic(Icons.folder_copy), text: 'Documentos'),
          ]),
        ),
        body: const TabBarView(children: [_TabRecepcion(), _TabAlmacen(), TabKardex(), _TabDocumentos()]),
      ),
    );
  }
}

Future<void> _verPdf(BuildContext context, WidgetRef ref, Fila doc) async {
  try {
    final repo = ref.read(almacenRepoProvider);
    final f = await ref.read(reportesServiceProvider).almacenPdf(doc, await repo.items(doc['id_doc'] as int));
    await compartirArchivo(f, texto: nombreDoc(doc['tipo'] as String));
  } catch (e) {
    if (context.mounted) aviso(context, mensajeError(e), error: true);
  }
}

class _TabRecepcion extends ConsumerStatefulWidget {
  const _TabRecepcion();
  @override
  ConsumerState<_TabRecepcion> createState() => _TabRecepcionState();
}

class _TabRecepcionState extends ConsumerState<_TabRecepcion> {
  final _sel = <int>{};

  @override
  Widget build(BuildContext context) {
    final docs = ref.watch(almacenDocsProvider);
    final nuevos = ref.watch(porRecepcionarProvider);
    final user = ref.read(sesionProvider);
    return Scaffold(
      floatingActionButton: _sel.isEmpty
          ? null
          : FloatingActionButton.extended(
              onPressed: () async {
                final lista = (nuevos.value ?? []).where((a) => _sel.contains(a['id_activo'])).toList();
                final ok = await Navigator.push<bool>(context, MaterialPageRoute<bool>(builder: (_) => RecepcionForm(activos: lista)));
                if (ok == true) setState(_sel.clear);
              },
              icon: const Ic(Icons.fact_check),
              label: Text('Recepcionar (${_sel.length})'),
            ),
      body: ListView(padding: const EdgeInsets.only(bottom: 90), children: [
        const Card(
          margin: EdgeInsets.fromLTRB(12, 10, 12, 0),
          color: Color(0xFFE8F5E9),
          child: Padding(
            padding: EdgeInsets.all(12),
            child: Text('Activos nuevos de la consultoría y de adquisiciones posteriores: primero se inventarían, codifican y se completa su ficha '
                'técnica con fotos (marque su situación como "Nueva adquisición"). Cuando están listos aparecen aquí: seleccione, '
                'y se genera el Acta de Conformidad y el Formulario de Ingreso a Almacén, con su registro en el Kardex.'),
          ),
        ),
        Padding(
          padding: const EdgeInsets.fromLTRB(16, 12, 16, 4),
          child: Text('Por recepcionar', style: Theme.of(context).textTheme.titleMedium),
        ),
        nuevos.when(
          loading: () => const Padding(padding: EdgeInsets.all(16), child: Center(child: CircularProgressIndicator())),
          error: (e, _) => Padding(padding: const EdgeInsets.all(16), child: Text('$e')),
          data: (lista) => lista.isEmpty
              ? const Padding(padding: EdgeInsets.fromLTRB(16, 4, 16, 8), child: Text('No hay activos nuevos pendientes. En la ficha del activo elija la situación "Nueva adquisición (por ingresar a almacén)".'))
              : Column(children: [
                  for (final a in lista)
                    CheckboxListTile(
                      value: _sel.contains(a['id_activo']),
                      onChanged: AlmacenRepository.listoParaRecepcion(a)
                          ? (v) => setState(() => v == true ? _sel.add(a['id_activo'] as int) : _sel.remove(a['id_activo']))
                          : null,
                      title: Text('${a['codigo_fmt']}', style: const TextStyle(fontWeight: FontWeight.bold)),
                      subtitle: Text('${a['descripcion'] ?? a['des_auxiliar']}\n${AlmacenRepository.faltante(a) ?? 'Ficha y fotos completas: listo para conformidad'}'),
                      isThreeLine: true,
                      secondary: Ic(AlmacenRepository.listoParaRecepcion(a) ? Icons.check_circle : Icons.pending, color: AlmacenRepository.listoParaRecepcion(a) ? Colors.green : const Color(0xFFEF6C00)),
                    ),
                ]),
        ),
        Padding(
          padding: const EdgeInsets.fromLTRB(16, 8, 16, 0),
          child: OutlinedButton.icon(
            onPressed: () => Navigator.push(context, MaterialPageRoute<void>(builder: (_) => const ActaProveedorForm())),
            icon: const Ic(Icons.add),
            label: const Text('Acta directa (activos aún sin codificar)'),
          ),
        ),
        Padding(
          padding: const EdgeInsets.fromLTRB(16, 16, 16, 0),
          child: Text('Actas registradas', style: Theme.of(context).textTheme.titleMedium),
        ),
        docs.when(
          loading: () => const Padding(padding: EdgeInsets.all(16), child: Center(child: CircularProgressIndicator())),
          error: (e, _) => Padding(padding: const EdgeInsets.all(16), child: Text('$e')),
          data: (todos) {
            final actas = todos.where((d) => d['tipo'] == kDocActaProv).toList();
            if (actas.isEmpty) return const Padding(padding: EdgeInsets.all(16), child: Text('Aún no hay actas.'));
            return Column(children: [
              for (final a in actas)
                Builder(builder: (_) {
                  final d = AlmacenRepository.datosDe(a);
                  final ingresada = a['estado'] == 'INGRESADO';
                  return Card(
                    margin: const EdgeInsets.fromLTRB(12, 8, 12, 0),
                    child: ListTile(
                      leading: CircleAvatar(backgroundColor: ingresada ? Colors.green : const Color(0xFFEF6C00), child: Icon(ingresada ? Icons.check : Icons.hourglass_top, color: Colors.white)),
                      title: Text('${numeroDoc(a)} · ${d['proveedor'] ?? ''}'),
                      subtitle: Text('${DateFormat('dd/MM/yyyy').format(DateTime.parse(a['fecha'] as String))} · ${ingresada ? 'Ingresada a almacén' : 'Pendiente de ingreso a almacén'}'),
                      trailing: PopupMenuButton<String>(
                        onSelected: (v) async {
                          if (v == 'pdf') await _verPdf(context, ref, a);
                          if (v == 'ingreso' && context.mounted) await _registrarIngreso(context, ref, a, user?.usuario ?? '');
                          if (v == 'borrar') {
                            if (!context.mounted) return;
                            if (!await confirmar(context, 'Eliminar acta', 'Se eliminará el acta ${numeroDoc(a)} (aún no tiene ingreso).')) return;
                            if (!context.mounted) return;
                            try {
                              await ref.read(almacenRepoProvider).eliminarActaSinIngreso(a['id_doc'] as int);
                              ref.refrescar();
                            } catch (e) {
                              if (context.mounted) aviso(context, mensajeError(e), error: true);
                            }
                          }
                        },
                        itemBuilder: (_) => [
                          const PopupMenuItem(value: 'pdf', child: Text('PDF del acta')),
                          if (!ingresada) const PopupMenuItem(value: 'ingreso', child: Text('Registrar ingreso a almacén')),
                          if (!ingresada) const PopupMenuItem(value: 'borrar', child: Text('Eliminar acta')),
                        ],
                      ),
                      onTap: ingresada ? () => _verPdf(context, ref, a) : () => _registrarIngreso(context, ref, a, user?.usuario ?? ''),
                    ),
                  );
                }),
            ]);
          },
        ),
      ]),
    );
  }
}

Future<void> _registrarIngreso(BuildContext context, WidgetRef ref, Fila acta, String usuario) async {
  final ent = await ref.read(repositoryProvider).getEntidad();
  int? e, a;
  if (!context.mounted) return;
  final ok = await showDialog<bool>(
    context: context,
    builder: (c) => AlertDialog(
      title: Text('Ingreso a almacén · ${numeroDoc(acta)}'),
      content: SingleChildScrollView(
        child: Column(mainAxisSize: MainAxisSize.min, children: [
          const Text('Elija el edificio y ambiente donde quedan codificados los activos nuevos mientras estén en almacén.'),
          const SizedBox(height: 10),
          UbicacionPicker(codEdifInicial: ent.almacenCodEdif, codAmbInicial: ent.almacenCodAmb, onChanged: (x, y) {
            e = x;
            a = y;
          }),
        ]),
      ),
      actions: [
        TextButton(onPressed: () => Navigator.pop(c, false), child: const Text('Cancelar')),
        FilledButton(onPressed: () => Navigator.pop(c, true), child: const Text('Registrar ingreso')),
      ],
    ),
  );
  if (ok != true || !context.mounted) return;
  if (e == null || a == null) {
    aviso(context, 'Seleccione edificio y ambiente del almacén.', error: true);
    return;
  }
  try {
    final r = await ref.read(almacenRepoProvider).registrarIngreso(idActa: acta['id_doc'] as int, fecha: DateTime.now(), idEdificio: e!, idAmbiente: a!, usuario: usuario);
    ref.refrescar();
    if (!context.mounted) return;
    aviso(context, 'Ingreso registrado: ${r.idsActivos.length} activo(s) codificado(s). Imprima sus stickers desde "Etiquetas".');
    final doc = await ref.read(almacenRepoProvider).documento(r.idDoc);
    if (doc != null && context.mounted) await _verPdf(context, ref, doc);
  } catch (e) {
    if (context.mounted) aviso(context, mensajeError(e), error: true);
  }
}

class _TabAlmacen extends ConsumerStatefulWidget {
  const _TabAlmacen();
  @override
  ConsumerState<_TabAlmacen> createState() => _TabAlmacenState();
}

class _TabAlmacenState extends ConsumerState<_TabAlmacen> {
  final _sel = <int>{};

  @override
  Widget build(BuildContext context) {
    final ex = ref.watch(existenciasProvider);
    return Scaffold(
      floatingActionButton: _sel.isEmpty
          ? null
          : FloatingActionButton.extended(
              onPressed: () async {
                final ok = await Navigator.push<bool>(context, MaterialPageRoute<bool>(builder: (_) => SalidaForm(ids: _sel.toList())));
                if (ok == true) setState(_sel.clear);
              },
              icon: const Ic(Icons.outbox),
              label: Text('Entregar (${_sel.length})'),
            ),
      body: ex.when(
        loading: () => const Center(child: CircularProgressIndicator()),
        error: (e, _) => Center(child: Text('$e')),
        data: (lista) {
          if (lista.isEmpty) {
            return const Center(child: Padding(padding: EdgeInsets.all(24), child: Text('No hay activos en almacén. Registre una Acta de Conformidad y su ingreso.', textAlign: TextAlign.center)));
          }
          return ListView.builder(
            padding: const EdgeInsets.only(bottom: 90),
            itemCount: lista.length,
            itemBuilder: (_, i) {
              final a = lista[i];
              final id = a['id_activo'] as int;
              return CheckboxListTile(
                value: _sel.contains(id),
                onChanged: (v) => setState(() => v == true ? _sel.add(id) : _sel.remove(id)),
                title: Text('${a['codigo_fmt']}', style: const TextStyle(fontWeight: FontWeight.bold)),
                subtitle: Text('${a['descripcion'] ?? a['des_auxiliar']} · ${a['des_ambiente']}'),
                secondary: const Ic(Icons.inventory_2, color: kAzul),
              );
            },
          );
        },
      ),
    );
  }
}

class _TabDocumentos extends ConsumerWidget {
  const _TabDocumentos();
  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final docs = ref.watch(almacenDocsProvider);
    return docs.when(
      loading: () => const Center(child: CircularProgressIndicator()),
      error: (e, _) => Center(child: Text('$e')),
      data: (lista) => lista.isEmpty
          ? const Center(child: Text('Aún no hay documentos.'))
          : ListView.separated(
              itemCount: lista.length,
              separatorBuilder: (_, __) => const Divider(height: 1),
              itemBuilder: (_, i) {
                final d = lista[i];
                return ListTile(
                  leading: const Ic(Icons.picture_as_pdf, color: Color(0xFFC62828)),
                  title: Text('${numeroDoc(d)} · ${nombreDoc(d['tipo'] as String)}'),
                  subtitle: Text(DateFormat('dd/MM/yyyy HH:mm').format(DateTime.parse(d['fecha'] as String))),
                  onTap: () => _verPdf(context, ref, d),
                );
              },
            ),
    );
  }
}
