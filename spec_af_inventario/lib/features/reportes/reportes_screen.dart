import 'dart:io';

import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../core/db/repository.dart';
import '../../core/pdf/acta_visita_pdf.dart';
import '../../core/providers/providers.dart';
import '../../core/widgets/comunes.dart';

class ReportesScreen extends ConsumerStatefulWidget {
  const ReportesScreen({super.key});
  @override
  ConsumerState<ReportesScreen> createState() => _ReportesScreenState();
}

class _ReportesScreenState extends ConsumerState<ReportesScreen> {
  int? _idEdif; // null = todos (solo reporte de asignación)
  bool _ocupado = false;

  Future<void> _ejecutar(Future<File> Function() f, String texto) async {
    setState(() => _ocupado = true);
    try {
      final file = await f();
      await compartirArchivo(file, texto: texto);
    } catch (e) {
      if (mounted) aviso(context, mensajeError(e), error: true);
    } finally {
      if (mounted) setState(() => _ocupado = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final edificios = ref.watch(edificiosProvider).valueOrNull ?? const <Fila>[];
    final svc = ref.read(reportesServiceProvider);
    final ids = _idEdif != null ? [_idEdif!] : [for (final e in edificios) e['id_edificio'] as int];
    return Scaffold(
      appBar: AppBar(title: const Text('Reportes y actas')),
      body: Stack(children: [
        ListView(padding: const EdgeInsets.all(16), children: [
          DropdownButtonFormField<int?>(
            key: ValueKey('e$_idEdif'),
            initialValue: _idEdif,
            isExpanded: true,
            decoration: const InputDecoration(labelText: 'Edificio'),
            items: [
              const DropdownMenuItem<int?>(value: null, child: Text('Todos los edificios')),
              for (final e in edificios) DropdownMenuItem<int?>(value: e['id_edificio'] as int, child: Text('${e['cod_edif']} · ${e['descripcion']}', overflow: TextOverflow.ellipsis)),
            ],
            onChanged: (v) => setState(() => _idEdif = v),
          ),
          const SizedBox(height: 12),
          Card(
            child: Padding(
              padding: const EdgeInsets.all(16),
              child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                Text('Reporte de Asignación de Activos Fijos', style: Theme.of(context).textTheme.titleMedium),
                const SizedBox(height: 6),
                const Text('Por ambiente y auxiliar, con cantidades por estado, subtotales por ambiente y total general. Se obtiene al concluir la inventariación, codificación y fotografías.'),
                const SizedBox(height: 12),
                Wrap(spacing: 8, children: [
                  FilledButton.icon(onPressed: _ocupado || ids.isEmpty ? null : () => _ejecutar(() => svc.asignacionPdf(ids), 'Reporte de asignación de activos fijos'), icon: const Icon(Icons.picture_as_pdf), label: const Text('PDF')),
                  OutlinedButton.icon(onPressed: _ocupado || ids.isEmpty ? null : () => _ejecutar(() => svc.asignacionExcel(ids), 'Reporte de asignación de activos fijos'), icon: const Icon(Icons.table_view), label: const Text('Excel')),
                ]),
              ]),
            ),
          ),
          Card(
            child: Padding(
              padding: const EdgeInsets.all(16),
              child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                Text('Acta de visita', style: Theme.of(context).textTheme.titleMedium),
                const SizedBox(height: 6),
                const Text('Constancia de la visita al edificio (unidad educativa, establecimiento de salud u otros), con ambientes, cantidades, responsables y cuadro de firmas.'),
                const SizedBox(height: 12),
                FilledButton.icon(
                  onPressed: _ocupado || _idEdif == null
                      ? null
                      : () => Navigator.push(context, MaterialPageRoute<void>(builder: (_) => ActaForm(idEdificio: _idEdif!))),
                  icon: const Icon(Icons.assignment_turned_in),
                  label: Text(_idEdif == null ? 'Elija un edificio' : 'Preparar acta'),
                ),
              ]),
            ),
          ),
          Card(
            color: const Color(0xFFFFF3F3),
            child: Padding(
              padding: const EdgeInsets.all(16),
              child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                Row(children: [const Icon(Icons.block, color: Colors.red), const SizedBox(width: 8), Text('Reporte de códigos ANULADOS', style: Theme.of(context).textTheme.titleMedium)]),
                const SizedBox(height: 6),
                const Text('Códigos cuyo sticker ya estaba impreso y fueron anulados (por error, daño, duplicado o baja), agrupados por edificio y ambiente, con motivo, fecha y responsable. Respeta el edificio elegido arriba.'),
                const SizedBox(height: 12),
                Wrap(spacing: 8, children: [
                  FilledButton.icon(onPressed: _ocupado ? null : () => _ejecutar(() => svc.anuladosPdf(idEdificio: _idEdif), 'Reporte de códigos anulados'), icon: const Icon(Icons.picture_as_pdf), label: const Text('PDF')),
                  OutlinedButton.icon(onPressed: _ocupado ? null : () => _ejecutar(() => svc.anuladosExcel(idEdificio: _idEdif), 'Reporte de códigos anulados'), icon: const Icon(Icons.table_view), label: const Text('Excel')),
                ]),
              ]),
            ),
          ),
        ]),
        if (_ocupado) const ColoredBox(color: Color(0x66000000), child: Center(child: CircularProgressIndicator())),
      ]),
    );
  }
}

class ActaForm extends ConsumerStatefulWidget {
  const ActaForm({super.key, required this.idEdificio});
  final int idEdificio;
  @override
  ConsumerState<ActaForm> createState() => _ActaFormState();
}

class _ActaFormState extends ConsumerState<ActaForm> {
  DateTime? _fecha = DateTime.now();
  final List<TextEditingController> _nom = List.generate(6, (_) => TextEditingController());
  final List<TextEditingController> _car = List.generate(6, (_) => TextEditingController());
  bool _ocupado = false;

  @override
  void initState() {
    super.initState();
    ref.read(reportesServiceProvider).firmantesIniciales(widget.idEdificio).then((l) {
      if (!mounted) return;
      for (var i = 0; i < l.length && i < 6; i++) {
        _nom[i].text = l[i].nombre;
        _car[i].text = l[i].cargo;
      }
      setState(() {});
    });
  }

  @override
  void dispose() {
    for (final c in [..._nom, ..._car]) {
      c.dispose();
    }
    super.dispose();
  }

  Future<void> _generar() async {
    setState(() => _ocupado = true);
    try {
      final f = await ref.read(reportesServiceProvider).actaPdf(
            widget.idEdificio,
            fecha: _fecha,
            firmantes: [for (var i = 0; i < 6; i++) Firmante(_nom[i].text.trim(), _car[i].text.trim())],
          );
      await compartirArchivo(f, texto: 'Acta de visita');
    } catch (e) {
      if (mounted) aviso(context, mensajeError(e), error: true);
    } finally {
      if (mounted) setState(() => _ocupado = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final f = _fecha;
    return Scaffold(
      appBar: AppBar(title: const Text('Acta de visita')),
      body: ListView(padding: const EdgeInsets.all(16), children: [
        ListTile(
          contentPadding: EdgeInsets.zero,
          leading: const Icon(Icons.event),
          title: Text(f == null ? 'Fecha en blanco (se completa a mano)' : '${f.day.toString().padLeft(2, '0')}/${f.month.toString().padLeft(2, '0')}/${f.year}'),
          trailing: Wrap(children: [
            IconButton(
              icon: const Icon(Icons.edit_calendar),
              onPressed: () async {
                final r = await showDatePicker(context: context, initialDate: f ?? DateTime.now(), firstDate: DateTime(2020), lastDate: DateTime(2100));
                if (r != null) setState(() => _fecha = r);
              },
            ),
            IconButton(icon: const Icon(Icons.clear), tooltip: 'Dejar en blanco', onPressed: () => setState(() => _fecha = null)),
          ]),
        ),
        const Divider(),
        Text('Firmantes (hasta 6; los vacíos quedan en blanco para firmar a mano)', style: Theme.of(context).textTheme.titleSmall),
        const SizedBox(height: 8),
        for (var i = 0; i < 6; i++)
          Padding(
            padding: const EdgeInsets.only(bottom: 8),
            child: Row(children: [
              Expanded(child: TextField(controller: _nom[i], decoration: InputDecoration(labelText: 'Nombre ${i + 1}'))),
              const SizedBox(width: 8),
              Expanded(child: TextField(controller: _car[i], decoration: const InputDecoration(labelText: 'Cargo'))),
            ]),
          ),
        const SizedBox(height: 12),
        FilledButton.icon(onPressed: _ocupado ? null : _generar, icon: const Icon(Icons.picture_as_pdf), label: const Text('Generar acta (PDF)')),
      ]),
    );
  }
}
