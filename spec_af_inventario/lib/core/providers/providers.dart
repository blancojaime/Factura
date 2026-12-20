import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../db/almacen_repository.dart';
import '../db/app_database.dart';
import '../seguridad/auth_service.dart';
import '../seguridad/licencia_service.dart';
import '../db/repository.dart';
import '../utils/codificacion.dart';
import '../models/entidad.dart';
import '../utils/excel_service.dart';
import '../utils/paquete_service.dart';
import '../utils/reportes_service.dart';

final repositoryProvider = Provider<Repository>((ref) => Repository(AppDatabase.instance));
final almacenRepoProvider = Provider<AlmacenRepository>((ref) => AlmacenRepository(ref.read(repositoryProvider)));
final authServiceProvider = Provider<AuthService>((ref) => AuthService(AppDatabase.instance));
final licenciaServiceProvider = Provider<LicenciaService>((ref) => LicenciaService(AppDatabase.instance));

/// Usuario con sesión iniciada (solo en memoria: al cerrar la app se vuelve a pedir la clave).
final sesionProvider = StateProvider<Usuario?>((ref) => null);

final licenciaProvider = FutureProvider.autoDispose<InfoLicencia>((ref) {
  ref.watch(refreshProvider);
  return ref.read(licenciaServiceProvider).estado();
});

final usuariosProvider = FutureProvider.autoDispose<List<Usuario>>((ref) {
  ref.watch(refreshProvider);
  return ref.read(authServiceProvider).listar();
});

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
