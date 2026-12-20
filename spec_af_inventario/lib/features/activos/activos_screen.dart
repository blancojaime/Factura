import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../core/utils/foto_service.dart';

import '../../core/db/repository.dart';
import '../../core/providers/providers.dart';
import '../../core/widgets/comunes.dart';
import 'activo_detalle_screen.dart';
import 'activo_form.dart';

class ActivosScreen extends ConsumerStatefulWidget {
  const ActivosScreen({super.key});
  @override
  ConsumerState<ActivosScreen> createState() => _ActivosScreenState();
}

class _ActivosScreenState extends ConsumerState<ActivosScreen> {
  String _texto = '';
  int? _idEdif;
  int? _idAmb;
  bool _soloPendientes = false;
  bool _soloAnulados = false;
  final _sel = <int>{};

  Future<void> _eliminarSel() async {
    if (!await confirmar(context, 'Eliminar ${_sel.length} activo(s)', 'Se eliminarán y los correlativos restantes se renumerarán para quedar consecutivos. Solo es posible si NO tienen sticker impreso.')) return;
    try {
      final huerfanas = await ref.read(repositoryProvider).eliminarActivos(_sel.toList());
      for (final r in huerfanas) {
        await FotoService.borrar(r);
      }
      ref.refrescar();
      if (mounted) {
        aviso(context, 'Eliminados ${_sel.length}. Correlativos actualizados.');
        setState(_sel.clear);
      }
    } catch (e) {
      if (mounted) aviso(context, mensajeError(e), error: true);
    }
  }

  @override
  Widget build(BuildContext context) {
    final filtro = ActivoFiltro(texto: _texto, idEdificio: _idEdif, idAmbiente: _idAmb, soloPendientes: _soloPendientes, soloAnulados: _soloAnulados);
    final activos = ref.watch(activosProvider(filtro));
    final edificios = ref.watch(edificiosProvider).valueOrNull ?? const [];
    final ambientes = _idEdif == null ? const <Fila>[] : (ref.watch(ambientesProvider(_idEdif!)).valueOrNull ?? const []);

    return Scaffold(
      appBar: AppBar(
        title: Text(_sel.isEmpty ? (_soloAnulados ? 'Códigos ANULADOS' : 'Activos fijos') : '${_sel.length} seleccionado(s)'),
        leading: _sel.isEmpty ? null : IconButton(icon: const Icon(Icons.close), onPressed: () => setState(_sel.clear)),
        actions: [if (_sel.isNotEmpty) IconButton(icon: const Icon(Icons.delete_sweep), tooltip: 'Eliminar seleccionados', onPressed: _eliminarSel)],
      ),
      floatingActionButton: _soloAnulados ? null : FloatingActionButton.extended(
        onPressed: () => Navigator.push(context, MaterialPageRoute<void>(builder: (_) => ActivoForm(idEdificio: _idEdif, idAmbiente: _idAmb))),
        icon: const Icon(Icons.add),
        label: const Text('Activo'),
      ),
      body: Column(children: [
        Padding(
          padding: const EdgeInsets.fromLTRB(12, 12, 12, 4),
          child: TextField(
            decoration: const InputDecoration(prefixIcon: Icon(Icons.search), hintText: 'Buscar código, descripción, serie, marca…'),
            onChanged: (v) => setState(() => _texto = v),
          ),
        ),
        Padding(
          padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 4),
          child: Row(children: [
            Expanded(
              child: DropdownButtonFormField<int?>(
                key: ValueKey('e$_idEdif'),
                initialValue: _idEdif,
                isExpanded: true,
                decoration: const InputDecoration(labelText: 'Edificio'),
                items: [
                  const DropdownMenuItem<int?>(value: null, child: Text('Todos')),
                  ...edificios.map((e) => DropdownMenuItem<int?>(value: e['id_edificio'] as int, child: Text('${e['cod_edif']} ${e['descripcion']}', overflow: TextOverflow.ellipsis))),
                ],
                onChanged: (v) => setState(() {
                  _idEdif = v;
                  _idAmb = null;
                }),
              ),
            ),
            const SizedBox(width: 8),
            Expanded(
              child: DropdownButtonFormField<int?>(
                key: ValueKey('a$_idEdif$_idAmb'),
                initialValue: _idAmb,
                isExpanded: true,
                decoration: const InputDecoration(labelText: 'Ambiente'),
                items: [
                  const DropdownMenuItem<int?>(value: null, child: Text('Todos')),
                  ...ambientes.map((m) => DropdownMenuItem<int?>(value: m['id_ambiente'] as int, child: Text('${m['cod_amb']} ${m['des_ambiente']}', overflow: TextOverflow.ellipsis))),
                ],
                onChanged: _idEdif == null ? null : (v) => setState(() => _idAmb = v),
              ),
            ),
          ]),
        ),
        Padding(
          padding: const EdgeInsets.symmetric(horizontal: 12),
          child: Align(
            alignment: Alignment.centerLeft,
            child: Wrap(spacing: 8, children: [
              FilterChip(
                label: const Text('Fichas pendientes'),
                selected: _soloPendientes,
                onSelected: (v) => setState(() => _soloPendientes = v),
              ),
              FilterChip(
                avatar: const Icon(Icons.block, size: 16),
                label: const Text('Anulados'),
                selected: _soloAnulados,
                onSelected: (v) => setState(() {
                  _soloAnulados = v;
                  _sel.clear();
                }),
              ),
            ]),
          ),
        ),
        Expanded(
          child: activos.when(
            loading: () => const Center(child: CircularProgressIndicator()),
            error: (e, _) => Center(child: Text('$e')),
            data: (lista) => lista.isEmpty
                ? const Center(child: Text('Sin activos. Toque "Activo" para registrar el primero.'))
                : ListView.separated(
                    padding: const EdgeInsets.only(bottom: 88),
                    itemCount: lista.length,
                    separatorBuilder: (_, __) => const Divider(height: 1),
                    itemBuilder: (_, i) {
                      final a = lista[i];
                      final foto = a['foto_1'] as String?;
                      final id = a['id_activo'] as int;
                      final anulado = a['anulado'] == 1;
                      final tf = (a['tipo_ficha'] as String?) ?? 'GENERAL';
                      return ListTile(
                        selected: _sel.contains(id),
                        selectedTileColor: Theme.of(context).colorScheme.primaryContainer,
                        onLongPress: anulado ? null : () => setState(() => _sel.add(id)),
                        leading: SizedBox(
                          width: 52,
                          height: 52,
                          child: ClipRRect(
                            borderRadius: BorderRadius.circular(6),
                            child: foto == null ? const Icon(Icons.inventory_2_outlined) : MiniaturaFoto(ruta: foto),
                          ),
                        ),
                        title: Text(a['descripcion'].toString(), maxLines: 1, overflow: TextOverflow.ellipsis, style: anulado ? const TextStyle(decoration: TextDecoration.lineThrough) : null),
                        trailing: anulado
                            ? const Chip(label: Text('ANULADO'), backgroundColor: Color(0xFFFFCDD2), visualDensity: VisualDensity.compact)
                            : Row(mainAxisSize: MainAxisSize.min, children: [
                                if (tf == 'VEHICULO') const Icon(Icons.local_shipping, color: Color(0xFF6A1B9A), size: 20),
                                if (tf == 'INMUEBLE') const Icon(Icons.home_work, color: Color(0xFF00897B), size: 20),
                                const SizedBox(width: 4),
                                a['ficha_completa'] == 1 ? const Icon(Icons.check_circle, color: Colors.green) : const Icon(Icons.pending_actions, color: Colors.orange),
                              ]),
                        subtitle: Text('${a['codigo_fmt']} · ${a['estado']}\n${a['des_edificio']} / ${a['des_ambiente']}', maxLines: 2, overflow: TextOverflow.ellipsis),
                        isThreeLine: true,
                        onTap: () {
                          if (_sel.isNotEmpty && !anulado) {
                            setState(() => _sel.contains(id) ? _sel.remove(id) : _sel.add(id));
                          } else {
                            Navigator.push(context, MaterialPageRoute<void>(builder: (_) => ActivoDetalleScreen(idActivo: id)));
                          }
                        },
                      );
                    },
                  ),
          ),
        ),
      ]),
    );
  }
}
