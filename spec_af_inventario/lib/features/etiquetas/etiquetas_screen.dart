import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../core/db/repository.dart';
import '../../core/providers/providers.dart';
import '../../core/widgets/comunes.dart';

/// Genera la hoja de stickers (PDF) de un ambiente completo o de activos específicos.
class EtiquetasScreen extends ConsumerStatefulWidget {
  const EtiquetasScreen({super.key, this.idEdificio, this.idAmbiente, this.idsPreseleccionados});
  final int? idEdificio;
  final int? idAmbiente;
  final List<int>? idsPreseleccionados;
  @override
  ConsumerState<EtiquetasScreen> createState() => _EtiquetasScreenState();
}

class _EtiquetasScreenState extends ConsumerState<EtiquetasScreen> {
  int? _idEdif;
  int? _idAmb;
  bool _soloNoImpresas = true;
  final Set<int> _sel = {};
  bool _selInicializada = false;
  int _pos = 1;
  bool _ocupado = false;

  @override
  void initState() {
    super.initState();
    _idEdif = widget.idEdificio;
    _idAmb = widget.idAmbiente;
    if (widget.idsPreseleccionados != null) {
      _sel.addAll(widget.idsPreseleccionados!);
      _selInicializada = true;
      _soloNoImpresas = false;
    }
  }

  Future<void> _generar(List<Fila> visibles, int porHoja) async {
    final ids = visibles.where((a) => _sel.contains(a['id_activo'])).map((a) => a['id_activo'] as int).toList();
    if (ids.isEmpty) return;
    setState(() => _ocupado = true);
    try {
      final f = await ref.read(reportesServiceProvider).etiquetas(ids, posicionInicial: (_pos - 1).clamp(0, porHoja - 1));
      await compartirArchivo(f, texto: 'Etiquetas de activos fijos');
      if (!mounted) return;
      final marcar = await confirmar(context, 'Etiquetas generadas', '¿Marcar estas ${ids.length} etiquetas como impresas?', ok: 'Sí, marcar');
      if (marcar) {
        await ref.read(repositoryProvider).marcarEtiquetasImpresas(ids);
        ref.refrescar();
      }
    } catch (e) {
      if (mounted) aviso(context, mensajeError(e), error: true);
    } finally {
      if (mounted) setState(() => _ocupado = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final edificios = ref.watch(edificiosProvider).valueOrNull ?? const <Fila>[];
    final ambientes = _idEdif == null ? const <Fila>[] : (ref.watch(ambientesProvider(_idEdif!)).valueOrNull ?? const <Fila>[]);
    final ent = ref.watch(entidadProvider).valueOrNull;
    final porHoja = (ent?.etiquetaCols ?? 3) * (ent?.etiquetaFilas ?? 8);
    final activosAsync = ref.watch(activosProvider(ActivoFiltro(idEdificio: _idEdif, idAmbiente: _idAmb)));

    return Scaffold(
      appBar: AppBar(title: const Text('Etiquetas (stickers)')),
      body: Stack(children: [
        Column(children: [
          Padding(
            padding: const EdgeInsets.fromLTRB(12, 12, 12, 4),
            child: Row(children: [
              Expanded(
                child: DropdownButtonFormField<int?>(
                  key: ValueKey('e$_idEdif${edificios.length}'),
                  initialValue: edificios.any((e) => e['id_edificio'] == _idEdif) ? _idEdif : null,
                  isExpanded: true,
                  decoration: const InputDecoration(labelText: 'Edificio'),
                  items: [
                    const DropdownMenuItem<int?>(value: null, child: Text('Todos')),
                    for (final e in edificios) DropdownMenuItem<int?>(value: e['id_edificio'] as int, child: Text('${e['cod_edif']} ${e['descripcion']}', overflow: TextOverflow.ellipsis)),
                  ],
                  onChanged: (v) => setState(() {
                    _idEdif = v;
                    _idAmb = null;
                    _sel.clear();
                  }),
                ),
              ),
              const SizedBox(width: 8),
              Expanded(
                child: DropdownButtonFormField<int?>(
                  key: ValueKey('a$_idEdif$_idAmb${ambientes.length}'),
                  initialValue: ambientes.any((m) => m['id_ambiente'] == _idAmb) ? _idAmb : null,
                  isExpanded: true,
                  decoration: const InputDecoration(labelText: 'Ambiente'),
                  items: [
                    const DropdownMenuItem<int?>(value: null, child: Text('Todos')),
                    for (final m in ambientes) DropdownMenuItem<int?>(value: m['id_ambiente'] as int, child: Text('${m['cod_amb']} ${m['des_ambiente']}', overflow: TextOverflow.ellipsis)),
                  ],
                  onChanged: _idEdif == null ? null : (v) => setState(() {
                    _idAmb = v;
                    _sel.clear();
                  }),
                ),
              ),
            ]),
          ),
          activosAsync.when(
            loading: () => const Expanded(child: Center(child: CircularProgressIndicator())),
            error: (e, _) => Expanded(child: Center(child: Text('$e'))),
            data: (todos) {
              final lista = _soloNoImpresas ? todos.where((a) => a['sticker_impreso'] != 1).toList() : todos;
              if (!_selInicializada && lista.isNotEmpty) {
                _sel.addAll(lista.map((a) => a['id_activo'] as int));
                _selInicializada = true;
              }
              final n = lista.where((a) => _sel.contains(a['id_activo'])).length;
              return Expanded(
                child: Column(children: [
                  SwitchListTile(
                    dense: true,
                    title: const Text('Solo etiquetas no impresas'),
                    value: _soloNoImpresas,
                    onChanged: (v) => setState(() {
                      _soloNoImpresas = v;
                      _sel.clear();
                      _selInicializada = false;
                    }),
                  ),
                  Padding(
                    padding: const EdgeInsets.symmetric(horizontal: 12),
                    child: Row(children: [
                      Expanded(child: Text('$n de ${lista.length} seleccionados · $porHoja por hoja')),
                      TextButton(onPressed: () => setState(() => _sel.addAll(lista.map((a) => a['id_activo'] as int))), child: const Text('Todos')),
                      TextButton(onPressed: () => setState(_sel.clear), child: const Text('Ninguno')),
                    ]),
                  ),
                  Expanded(
                    child: lista.isEmpty
                        ? const Center(child: Text('No hay activos para etiquetar con este filtro.'))
                        : ListView.builder(
                            itemCount: lista.length,
                            itemBuilder: (_, i) {
                              final a = lista[i];
                              final id = a['id_activo'] as int;
                              return CheckboxListTile(
                                dense: true,
                                value: _sel.contains(id),
                                onChanged: (v) => setState(() => v == true ? _sel.add(id) : _sel.remove(id)),
                                title: Text('${a['codigo_fmt']}', style: const TextStyle(fontFamily: 'monospace', fontWeight: FontWeight.bold)),
                                subtitle: Text('${a['des_ambiente']} · ${a['des_auxiliar']}${a['sticker_impreso'] == 1 ? ' · impresa' : ''}'),
                              );
                            },
                          ),
                  ),
                  Padding(
                    padding: const EdgeInsets.fromLTRB(12, 4, 12, 12),
                    child: Row(children: [
                      SizedBox(
                        width: 120,
                        child: TextFormField(
                          initialValue: '$_pos',
                          decoration: const InputDecoration(labelText: 'Iniciar en posición'),
                          keyboardType: TextInputType.number,
                          onChanged: (v) => _pos = (int.tryParse(v) ?? 1).clamp(1, porHoja),
                        ),
                      ),
                      const SizedBox(width: 12),
                      Expanded(
                        child: FilledButton.icon(
                          onPressed: n == 0 || _ocupado ? null : () => _generar(lista, porHoja),
                          icon: const Icon(Icons.picture_as_pdf),
                          label: Text('Generar PDF ($n)'),
                        ),
                      ),
                    ]),
                  ),
                ]),
              );
            },
          ),
        ]),
        if (_ocupado) const ColoredBox(color: Color(0x66000000), child: Center(child: CircularProgressIndicator())),
      ]),
    );
  }
}
