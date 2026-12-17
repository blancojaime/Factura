import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../db/app_database.dart';
import '../db/repository.dart';
import '../utils/codificacion.dart';
import '../models/entidad.dart';
import '../utils/excel_service.dart';
import '../utils/paquete_service.dart';
import '../utils/reportes_service.dart';

final repositoryProvider = Provider<Repository>((ref) => Repository(AppDatabase.instance));
final paqueteServiceProvider = Provider<PaqueteService>((ref) => PaqueteService(ref.read(repositoryProvider)));
final reportesServiceProvider = Provider<ReportesService>((ref) => ReportesService(ref.read(repositoryProvider)));
final excelServiceProvider = Provider<ExcelService>((ref) => ExcelService(ref.read(repositoryProvider)));

/// Se incrementa tras cada escritura para refrescar todas las listas.
final refreshProvider = StateProvider<int>((ref) => 0);

extension RefrescarRef on WidgetRef {
  void refrescar() => read(refreshProvider.notifier).state++;
}

final configProvider = FutureProvider.autoDispose<ConfigCodificacion>((ref) {
  ref.watch(refreshProvider);
  return ref.read(repositoryProvider).getConfig();
});

final statsProvider = FutureProvider.autoDispose<Fila>((ref) {
  ref.watch(refreshProvider);
  return ref.read(repositoryProvider).estadisticas();
});

final edificiosProvider = FutureProvider.autoDispose<List<Fila>>((ref) {
  ref.watch(refreshProvider);
  return ref.read(repositoryProvider).edificios();
});

final ambientesProvider = FutureProvider.autoDispose.family<List<Fila>, int>((ref, idEdificio) {
  ref.watch(refreshProvider);
  return ref.read(repositoryProvider).ambientes(idEdificio);
});

final cuentasProvider = FutureProvider.autoDispose<List<Fila>>((ref) {
  ref.watch(refreshProvider);
  return ref.read(repositoryProvider).cuentas();
});

final auxiliaresProvider = FutureProvider.autoDispose.family<List<Fila>, int>((ref, idCta) {
  ref.watch(refreshProvider);
  return ref.read(repositoryProvider).auxiliares(idCta);
});

final activosProvider = FutureProvider.autoDispose.family<List<Fila>, ActivoFiltro>((ref, filtro) {
  ref.watch(refreshProvider);
  return ref.read(repositoryProvider).activos(filtro);
});

final activoProvider = FutureProvider.autoDispose.family<Fila?, int>((ref, id) {
  ref.watch(refreshProvider);
  return ref.read(repositoryProvider).activo(id);
});

final entidadProvider = FutureProvider.autoDispose<ConfigEntidad>((ref) {
  ref.watch(refreshProvider);
  return ref.read(repositoryProvider).getEntidad();
});

final auxiliaresConCuentaProvider = FutureProvider.autoDispose<List<Fila>>((ref) {
  ref.watch(refreshProvider);
  return ref.read(repositoryProvider).auxiliaresConCuenta();
});
