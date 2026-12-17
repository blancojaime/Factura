import 'dart:io';
import 'dart:typed_data';

import 'package:archive/archive.dart';
import 'package:intl/intl.dart';
import 'package:path/path.dart' as p;
import 'package:path_provider/path_provider.dart';

import '../db/app_database.dart';

/// Respaldo local completo: base de datos + fotos en un único ZIP.
class BackupService {
  static const _dbEntry = 'spec_af.db';

  static Future<File> crear() async {
    final adb = AppDatabase.instance;
    final dbFile = File(await adb.dbPath());
    if (!await dbFile.exists()) throw Exception('Aún no existe base de datos para respaldar.');
    final d = await adb.db;
    await d.execute('PRAGMA wal_checkpoint(FULL)');

    final zip = Archive();
    final dbBytes = await dbFile.readAsBytes();
    zip.addFile(ArchiveFile(_dbEntry, dbBytes.length, dbBytes));

    final base = (await adb.docsDir()).path;
    final fotos = Directory(p.join(base, 'fotos'));
    if (await fotos.exists()) {
      await for (final e in fotos.list()) {
        if (e is File) {
          final b = await e.readAsBytes();
          zip.addFile(ArchiveFile('fotos/${p.basename(e.path)}', b.length, b));
        }
      }
    }
    final out = ZipEncoder().encode(zip);
    if (out == null) throw Exception('No se pudo crear el respaldo.');
    final tmp = await getTemporaryDirectory();
    final f = File(p.join(tmp.path, 'SPEC-AF_respaldo_${DateFormat('yyyyMMdd_HHmm').format(DateTime.now())}.zip'));
    return f.writeAsBytes(out, flush: true);
  }

  /// Reemplaza la base y las fotos actuales por las del respaldo. Cierra la BD antes.
  static Future<void> restaurar(Uint8List zipBytes) async {
    final zip = ZipDecoder().decodeBytes(zipBytes);
    final dbEntry = zip.findFile(_dbEntry);
    if (dbEntry == null) throw Exception('El ZIP no es un respaldo válido de SPEC-AF (falta $_dbEntry).');

    final adb = AppDatabase.instance;
    final dbPath = await adb.dbPath();
    final base = (await adb.docsDir()).path;
    await adb.cerrar();
    for (final suf in ['', '-wal', '-shm', '-journal']) {
      final f = File('$dbPath$suf');
      if (await f.exists()) await f.delete();
    }
    await File(dbPath).writeAsBytes(dbEntry.content as List<int>, flush: true);

    for (final e in zip) {
      if (!e.isFile || !e.name.startsWith('fotos/')) continue;
      final nombre = p.basename(e.name); // evita rutas con ".." (zip-slip)
      final destino = File(p.join(base, 'fotos', nombre));
      await destino.parent.create(recursive: true);
      await destino.writeAsBytes(e.content as List<int>, flush: true);
    }
  }
}
