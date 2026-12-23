<?php
// Prueba de flujo de negocio. Uso: php tests/flujo.php  (usa BD "corr_test"; la RECREA)
declare(strict_types=1);
require dirname(__DIR__) . '/app/bootstrap.php';

use App\Core\{Config, DB};
use App\Services\Correspondencia as C;

$db = ['host' => getenv('DB_HOST') ?: '127.0.0.1', 'port' => 3306, 'name' => 'corr_test', 'user' => getenv('DB_USER') ?: 'root', 'pass' => getenv('DB_PASS') ?: ''];
$root = new PDO("mysql:host={$db['host']}", $db['user'], $db['pass']);
$root->exec('DROP DATABASE IF EXISTS corr_test; CREATE DATABASE corr_test CHARACTER SET utf8mb4');
App\Installer::instalar($db, 'Municipio de Prueba', 'GAMP', ['login' => 'admin', 'nombre' => 'Admin', 'password' => 'admin12345'], false);

$fallos = 0;
function ok(bool $c, string $m): void { global $fallos; echo ($c ? "  OK   " : "  FALLA") . " $m\n"; if (!$c) $fallos++; }
function falla(callable $f, string $m): void { try { $f(); ok(false, "$m (no lanzó excepción)"); } catch (RuntimeException $e) { ok(true, "$m → «{$e->getMessage()}»"); } }

$of1 = DB::insert('oficinas', ['nombre' => 'Alcaldía', 'sigla' => 'ALC']);
$of2 = DB::insert('oficinas', ['nombre' => 'Finanzas', 'sigla' => 'FIN']);
$of3 = DB::insert('oficinas', ['nombre' => 'Obras', 'sigla' => 'OBR']);
$mk = fn($l, $of, $rol = 'usuario') => DB::one('SELECT * FROM usuarios WHERE id=?', [DB::insert('usuarios', ['login' => $l, 'nombre' => strtoupper($l), 'cargo' => "Cargo $l", 'mosca' => substr($l, 0, 2), 'oficina_id' => $of, 'rol' => $rol, 'password_hash' => password_hash('x', PASSWORD_DEFAULT)])]);
$alc = $mk('alcalde', $of1, 'jefe'); $fin = $mk('finanzas', $of2, 'jefe'); $obr = $mk('obras', $of3); $obr2 = $mk('obras2', $of3);
$tipoInf = (int)DB::val("SELECT id FROM tipos_documento WHERE prefijo='INF'");

echo "== Documentos, NUR y CITE\n";
[$d1, $h1] = C::crearDocumento($alc, $tipoInf, ['destinatario_nombre' => 'FINANZAS', 'referencia' => 'Presupuesto', 'contenido' => '<p>Hola<script>alert(1)</script><b onclick="x()">negrita</b></p>']);
[$d2, $h2] = C::crearDocumento($alc, $tipoInf, ['destinatario_nombre' => 'FINANZAS', 'referencia' => 'Otro']);
$nur1 = DB::val('SELECT nur FROM hojas_ruta WHERE id=?', [$h1]); $nur2 = DB::val('SELECT nur FROM hojas_ruta WHERE id=?', [$h2]);
ok($nur1 === 'GAMP/' . gestion() . '-00001' && $nur2 === 'GAMP/' . gestion() . '-00002', "NUR correlativo: $nur1, $nur2");
ok(DB::val('SELECT cite FROM documentos WHERE id=?', [$d2]) === 'INF/GAMP/ALC Nº 0002/' . gestion(), 'CITE correlativo por tipo/oficina: ' . DB::val('SELECT cite FROM documentos WHERE id=?', [$d2]));
$html = DB::val('SELECT contenido FROM documentos WHERE id=?', [$d1]);
ok(!str_contains($html, 'script') && !str_contains($html, 'onclick') && str_contains($html, '<b>negrita</b>'), "HTML saneado: $html");
[$d3] = C::crearDocumento($alc, $tipoInf, ['destinatario_nombre' => 'X', 'referencia' => 'Respuesta mismo NUR'], $h1);
ok((int)DB::val('SELECT hoja_id FROM documentos WHERE id=?', [$d3]) === $h1, 'Asignar NUR existente propio');
falla(fn() => C::crearDocumento($fin, $tipoInf, ['destinatario_nombre' => 'X', 'referencia' => 'Intruso'], $h1), 'No se puede usar NUR ajeno');
falla(fn() => C::crearDocumento($alc, $tipoInf, ['destinatario_nombre' => 'X', 'referencia' => ''], null), 'Referencia obligatoria');
DB::insert('tipos_documento_oficina', ['tipo_id' => $tipoInf, 'oficina_id' => $of2]);
falla(fn() => C::crearDocumento($alc, $tipoInf, ['destinatario_nombre' => 'X', 'referencia' => 'x']), 'Tipo restringido a otra oficina');
DB::exec('DELETE FROM tipos_documento_oficina');

echo "== Derivación y recepción\n";
$der = C::derivar($alc, $h1, (int)$fin['id'], 'oficial', 'Acción Necesaria', 'Remito para su atención', true);
falla(fn() => C::derivar($alc, $h1, (int)$obr['id'], 'oficial', '', 'otra oficial', false), 'Oficial solo una vez');
$cop = C::derivar($alc, $h1, (int)$obr['id'], 'copia', '', 'Para su conocimiento', false);
ok(count(C::entrada((int)$fin['id'])) === 1 && count(C::enviados((int)$alc['id'])) === 2, 'Entrada del destino y Enviados del origen');
falla(fn() => C::derivar($obr2, $h1, (int)$fin['id'], 'copia', '', 'sin tenencia', false), 'No deriva quien no tiene la hoja');
C::cancelar($alc, $cop);
ok(count(C::enviados((int)$alc['id'])) === 1, 'Cancelar derivación de copia');
ok(C::recibir($obr, [$cop]) === 0, 'Derivación cancelada no se puede recibir');
ok(C::recibir($fin, [$der]) === 1 && count(C::pendientes((int)$fin['id'])) === 1, 'Recepción → Pendientes');
falla(fn() => C::cancelar($alc, $der), 'No se cancela una derivación ya recibida');
ok(C::tenencia((int)$fin['id'], $h1) !== null, 'Tenencia del receptor');

echo "== Reenvío, respuesta, archivo\n";
[$dr] = C::crearDocumento($fin, $tipoInf, ['destinatario_nombre' => 'ALCALDE', 'referencia' => 'Respuesta'], $h1);
ok((int)DB::val('SELECT hoja_id FROM documentos WHERE id=?', [$dr]) === $h1, 'Generar respuesta con mismo NUR (por tenencia)');
$der2 = C::derivar($fin, $h1, (int)$obr['id'], 'oficial', 'Revisar', 'Remito', false);
ok(DB::val('SELECT estado FROM derivaciones WHERE id=?', [$der]) === 'derivado', 'Origen pasa a "derivado"');
C::cancelar($fin, $der2);
ok(DB::val('SELECT estado FROM derivaciones WHERE id=?', [$der]) === 'pendiente', 'Cancelar devuelve a Pendientes');
C::archivar($fin, [$der], 0, 'Correspondencia 2026', 'ok');
ok(DB::val('SELECT estado FROM derivaciones WHERE id=?', [$der]) === 'archivado' && (int)DB::val('SELECT COUNT(*) FROM archivados') === 1, 'Archivar en carpeta nueva');
C::desarchivar($fin, $der);
ok(DB::val('SELECT estado FROM derivaciones WHERE id=?', [$der]) === 'pendiente', 'Desarchivar');

echo "== Agrupar\n";
$der3 = C::derivar($alc, $h2, (int)$fin['id'], 'oficial', '', 'segunda', false);
C::recibir($fin, [$der3]);
falla(fn() => C::agrupar($fin, [$der], $der), 'Agrupar requiere 2+');
$g = C::agrupar($fin, [$der, $der3], $der);
ok(count(C::pendientes((int)$fin['id'])) === 1, 'Solo la principal queda en Pendientes');
$dd = C::derivar($fin, $h1, (int)$obr['id'], 'oficial', '', 'agrupadas', false);
ok((int)DB::val("SELECT COUNT(*) FROM derivaciones WHERE a_usuario_id=? AND estado='no_recibido'", [$obr['id']]) === 2, 'Derivar principal arrastra la agrupada');
C::cancelar($fin, $dd);
ok(count(C::pendientes((int)$fin['id'])) === 1 && DB::val('SELECT estado FROM derivaciones WHERE id=?', [$der3]) === 'agrupado', 'Cancelar restituye la agrupación');

echo "== Acceso y seguimiento\n";
ok(C::puedeVer($fin, $h1) && !C::puedeVer($obr2, $h2), 'Control de acceso por participación/oficina');
ok(count(C::seguimiento($h1)) === 1, 'Seguimiento omite canceladas');

echo "== Concurrencia de correlativos\n";
$pids = [];
for ($i = 0; $i < 4; $i++) {
    $pid = pcntl_fork();
    if ($pid === 0) { DB::reset(); for ($j = 0; $j < 10; $j++) App\Services\Numerador::siguiente('TEST'); exit(0); }
    $pids[] = $pid;
}
foreach ($pids as $p) pcntl_waitpid($p, $st);
DB::reset();
ok((int)DB::val("SELECT ultimo FROM correlativos WHERE clave='TEST'") === 40, 'Sin duplicados ni saltos con 4 procesos × 10');

echo "== Importador de cargos (Excel real)\n";
use App\Services\ImportadorCargos as IC;
$plan = IC::planificar(IC::leer(ROOT . '/database/Cargos_y_Oficinas_GAM.xlsx', 'x.xlsx'));
ok(count($plan['usuarios']) === 46, 'Plan: 46 cargos → ' . count($plan['usuarios']));
ok(count($plan['oficinas']) === 4, 'Plan: 4 oficinas (unidad truncada unida) → ' . implode(' | ', array_map(fn($o) => $o['sigla'] . ':' . $o['nombre'], $plan['oficinas'])));
ok(count($plan['avisos']) >= 2, 'Avisos de nombres cortados: ' . implode(' / ', $plan['avisos']));
$cred = IC::aplicar($plan);
ok(count($cred) === 46 && strlen($cred[0]['clave']) === 8, 'Aplicar crea 46 usuarios con clave temporal');
ok(count(IC::aplicar(IC::planificar(IC::leer(ROOT . '/database/Cargos_y_Oficinas_GAM.xlsx', 'x.xlsx')))) === 0, 'Idempotente: segunda importación no crea nada');
ok(DB::val("SELECT rol FROM usuarios WHERE login='u401'") === 'jefe' && DB::val("SELECT jefe_id FROM usuarios WHERE login='u401'") === null, 'Alcalde: rol jefe sin jefe superior');
ok(DB::val("SELECT j.login FROM usuarios u JOIN usuarios j ON j.id=u.jefe_id WHERE u.login='u410'") === 'u402', 'Jefe de Contrataciones depende del Secretario Administrativo (u402)');
ok(DB::val("SELECT rol FROM usuarios WHERE login='u435'") === 'ventanilla', 'Responsable de Archivo → ventanilla');
ok((int)DB::val("SELECT COUNT(*) FROM usuarios u JOIN oficinas o ON o.id=u.oficina_id WHERE o.sigla LIKE 'SMOP%'") === 6, 'Fila 151 unida a Obras Públicas (6 cargos)');
ok((int)DB::val("SELECT COUNT(*) FROM usuarios WHERE cambiar_clave=1") === 46 && password_verify($cred[0]['clave'], DB::val("SELECT password_hash FROM usuarios WHERE login=?", [$cred[0]['login']])), 'Clave temporal válida y cambio obligatorio');

echo "== Textos QR y ajustes\n";
$hojaT = DB::one('SELECT * FROM hojas_ruta WHERE id=?', [$h1]);
$docT = DB::one('SELECT d.*, t.nombre AS tipo, o.nombre AS oficina FROM documentos d JOIN tipos_documento t ON t.id=d.tipo_id JOIN oficinas o ON o.id=d.oficina_id WHERE d.hoja_id=? ORDER BY d.id LIMIT 1', [$h1]);
$qr = App\Services\TextoQr::hojaRuta($hojaT, $docT);
ok(str_contains($qr, "HOJA DE RUTA: $nur1") && str_contains($qr, 'CITE ORIGINAL: INF/GAMP/ALC No 0001/') && !preg_match('/[^\x20-\x7E\n]/', $qr), 'QR de hoja de ruta: campos y solo ASCII');
DB::update('hojas_ruta', $h1, ['origen' => 'externo', 'ext_remitente' => 'Comunidad Ñandú', 'ext_documento' => 'Carta', 'ext_fojas' => '3', 'ext_anexos' => '1 folder', 'ext_celular' => '70000000']);
$qr2 = App\Services\TextoQr::recepcion(DB::one('SELECT * FROM hojas_ruta WHERE id=?', [$h1]));
$cod1 = (string)DB::val('SELECT codigo_consulta FROM hojas_ruta WHERE id=?', [$h1]);
ok(strlen($cod1) === 6 && str_contains($qr2, "NUR: $nur1") && str_contains($qr2, "CODIGO DE CONTROL: $cod1"), "QR de recepción incluye el NUR y el código de control de 6 caracteres ($cod1)");
ok( str_contains($qr2, 'REMITENTE: Comunidad Nandu') && str_contains($qr2, 'ANEXOS: 1 folder') && str_contains($qr2, 'CELULAR CONTACTO: 70000000'), 'QR de recepción: código, remitente, anexos y celular');
App\Services\Ajustes::set('entidad_nombre', 'Municipio X');
ok(App\Services\Ajustes::entidad() === 'Municipio X' && App\Services\Ajustes::logoUrl() === null, 'Ajustes: nombre de entidad y sin logo');

echo "== v1.2: estilos, código de control y trazabilidad pública\n";
$e1 = tipo_estilo('INF'); $e2 = tipo_estilo('CAR');
ok(preg_match('/^#[0-9a-f]{6}$/i', $e1['color']) && $e1['color'] !== $e2['color'], 'tipo_estilo: color propio por tipo de documento');
$hh = DB::one('SELECT * FROM hojas_ruta WHERE id=?', [$h1]);
ok(str_contains(App\Services\TextoQr::hojaRuta($hh, null), 'CODIGO DE CONTROL: ' . $hh['codigo_consulta']), 'QR de hoja de ruta incluye el código de control');
$tz = App\Services\Trazabilidad::de($hh, false);
ok(!empty($tz['actual']) || $tz['estado'] !== 'En trámite', 'Consulta: indica dónde está el documento (o que concluyó)');
$json = json_encode($tz, JSON_UNESCAPED_UNICODE);
$nombres = DB::all('SELECT nombre FROM usuarios WHERE nombre<>"" LIMIT 50'); $fuga = false;
foreach ($nombres as $n) if (mb_strlen($n['nombre']) > 6 && str_contains($json, $n['nombre'])) $fuga = true;
ok(!$fuga, 'Consulta pública no revela nombres de personas');

echo "== Numeración por gestión\n";
$a1 = App\Services\Numerador::nur(2031); $a2 = App\Services\Numerador::nur(2031); $b1 = App\Services\Numerador::nur(2032);
ok(str_ends_with($a1, '2031-00001') && str_ends_with($a2, '2031-00002') && str_ends_with($b1, '2032-00001'), "NUR reinicia en 1 en cada gestión: $a1, $a2, $b1");
$t = DB::one('SELECT * FROM tipos_documento LIMIT 1'); $o = DB::one('SELECT * FROM oficinas LIMIT 1');
$c1 = App\Services\Numerador::cite($t, $o, 2031); $c2 = App\Services\Numerador::cite($t, $o, 2032);
ok(str_contains($c1, 'Nº 0001/2031') && str_contains($c2, 'Nº 0001/2032'), "CITE reinicia en 1 en cada gestión: $c1, $c2");

echo "== v1.4: conclusión, papel, URL pública e importaciones\n";
$tzp = App\Services\Trazabilidad::de($hh, false); $tzi = App\Services\Trazabilidad::de($hh, true);
ok(str_contains($tzp['conclusion'], $hh['nur']) && $tzp['conclusion'] !== '', 'Trazabilidad: conclusión indica dónde está el trámite: ' . $tzp['conclusion']);
$jp = json_encode($tzp, JSON_UNESCAPED_UNICODE); ok(!str_contains($jp, 'proveido') && !str_contains($jp, 'a_nombre') && !str_contains($jp, 'de_nombre'), 'versión pública: sin proveído ni nombres de personas');
ok(!$tzi['ders'] || (array_key_exists('proveido', $tzi['ders'][0]) && array_key_exists('dias', $tzi['ders'][0]) && array_key_exists('a_nombre', $tzi['ders'][0])), 'versión interna: con proveído, días y nombres');
ok(papel_actual() === 'carta' && str_contains(papel_css(), 'size:letter portrait'), 'papel por defecto: Carta');
App\Services\Ajustes::set('papel', 'a4'); ok(papel_actual() === 'a4' && str_contains(papel_css(), 'size:A4 portrait'), 'papel configurable (A4)'); $_GET['papel'] = 'oficio'; ok(papel_actual() === 'oficio', '?papel= prevalece sobre el ajuste'); unset($_GET['papel']); App\Services\Ajustes::set('papel', '');
ok(str_ends_with(url_publica('consulta/index', ['nur' => 'X', 'codigo' => 'Y']), 'index.php?r=consulta%2Findex&nur=X&codigo=Y') && str_starts_with(url_publica(), 'http'), 'url_publica arma una dirección absoluta');
App\Services\Ajustes::set('url_publica', 'https://ejemplo.gob.bo/'); ok(str_starts_with(url_publica('consulta/index'), 'https://ejemplo.gob.bo/index.php?r='), 'url_publica usa la dirección configurada'); App\Services\Ajustes::set('url_publica', '');
// importaciones: deshacer
$of = DB::insert('oficinas', ['nombre' => 'OFICINA LOTE', 'sigla' => 'LOT', 'activa' => 1]);
$plan = ['oficinas' => [['nombre' => 'OFICINA IMPORTADA', 'sigla' => 'IMP', 'existe' => false]], 'usuarios' => [
    ['login' => 'imp1', 'cargo' => 'CARGO UNO', 'unidad' => 'OFICINA IMPORTADA', 'rol' => 'usuario', 'jefe' => null, 'item' => '1', 'existe' => false],
    ['login' => 'imp2', 'cargo' => 'CARGO DOS', 'unidad' => 'OFICINA IMPORTADA', 'rol' => 'usuario', 'jefe' => 'imp1', 'item' => '2', 'existe' => false]], 'avisos' => []];
$cred = App\Services\ImportadorCargos::aplicar($plan, 'prueba.xlsx'); $lote = (int)DB::val('SELECT MAX(id) FROM importaciones');
ok(count($cred) === 2 && (int)DB::val('SELECT COUNT(*) FROM usuarios WHERE importacion_id=?', [$lote]) === 2 && (int)DB::val('SELECT n_usuarios FROM importaciones WHERE id=?', [$lote]) === 2, 'importar registra el lote y marca lo creado');
$u2 = (int)DB::val("SELECT id FROM usuarios WHERE login='imp2'"); $ux = DB::one("SELECT * FROM usuarios WHERE login='imp1'");
$doc = (int)DB::val('SELECT id FROM hojas_ruta LIMIT 1'); DB::insert('derivaciones', ['hoja_id' => $doc, 'de_usuario_id' => $u2, 'a_usuario_id' => (int)DB::val("SELECT id FROM usuarios WHERE login='admin'"), 'tipo' => 'copia', 'estado' => 'no_recibido', 'accion' => 'x', 'proveido' => 'x', 'fecha_envio' => ahora()]);
$r = App\Services\ImportadorCargos::eliminar($lote);
ok($r['usuarios_borrados'] === 1 && $r['usuarios_conservados'] === 1 && (int)DB::val("SELECT COUNT(*) FROM usuarios WHERE login='imp1'") === 0 && (int)DB::val("SELECT COUNT(*) FROM usuarios WHERE login='imp2'") === 1, 'Eliminar registros: borra lo sin actividad y conserva lo que ya tiene trámites');
ok($r['oficinas_conservadas'] === 1 && (int)DB::val("SELECT COUNT(*) FROM oficinas WHERE sigla='IMP'") === 1, 'Eliminar registros: conserva la oficina que aún tiene usuarios');
$f = false; try { App\Services\ImportadorCargos::eliminar($lote); } catch (RuntimeException $e) { $f = true; } ok($f, 'no se puede eliminar dos veces la misma importación');
$cred2 = App\Services\ImportadorCargos::aplicar(['oficinas' => [['nombre' => 'OFICINA SOLA', 'sigla' => 'SOL1', 'existe' => false]], 'usuarios' => [['login' => 'imp3', 'cargo' => 'CARGO TRES', 'unidad' => 'OFICINA SOLA', 'rol' => 'usuario', 'jefe' => null, 'item' => '3', 'existe' => false]], 'avisos' => []], 'otra.xlsx');
$r2 = App\Services\ImportadorCargos::eliminar((int)DB::val('SELECT MAX(id) FROM importaciones')); ok($r2['usuarios_borrados'] === 1 && $r2['oficinas_borradas'] === 1 && (int)DB::val("SELECT COUNT(*) FROM oficinas WHERE sigla='SOL1'") === 0, 'Eliminar registros: borra también la oficina que quedó vacía');
// reintento por bloqueo en transacciones
$n = 0; $v = DB::tx(function () use (&$n) { $n++; if ($n < 3) { $e = new PDOException('deadlock'); $e->errorInfo = ['40001', 1213, 'Deadlock']; throw $e; } return 'ok'; }); ok($v === 'ok' && $n === 3, 'DB::tx reintenta ante deadlock (3 intentos)');

echo "== v1.5: nombres en el Excel, plantilla, eliminar usuarios, caché\n";
ok(str_contains(asset('css/app.css'), '?v=1.5'), 'asset() agrega la versión (el navegador descarga el CSS nuevo)');
file_put_contents('/tmp/plt.xlsx', App\Services\ImportadorCargos::plantillaXlsx());
$fl = App\Services\ImportadorCargos::leer('/tmp/plt.xlsx', 'plt.xlsx'); $pl = App\Services\ImportadorCargos::planificar($fl);
ok(count($fl) === 4 && count($pl['usuarios']) === 3 && $pl['usuarios'][0]['nombre'] !== '', 'la plantilla .xlsx se lee con el propio importador (Ítem, Unidad, Cargo, Nombre)');
$cr = App\Services\ImportadorCargos::aplicar($pl, 'plantilla.xlsx');
ok(count($cr) === 3 && (int)DB::val("SELECT COUNT(*) FROM usuarios WHERE nombre='Apellido Paterno Apellido Materno Nombres' AND mosca='APA'") === 3, 'importar con columna NOMBRE crea los usuarios con su nombre y mosca');
$ids3 = array_map('intval', array_column(DB::all("SELECT id FROM usuarios WHERE login IN ('u101','u102','u103') ORDER BY login"), 'id'));
file_put_contents('/tmp/nom.csv', "CARGO;NOMBRE COMPLETEO\nALCALDE (SA) MUNICIPAL;PEREZ LOPEZ JUAN\nCARGO QUE NO EXISTE;GOMEZ RUIZ ANA\n");
$pn = App\Services\ImportadorCargos::planificar(App\Services\ImportadorCargos::leer('/tmp/nom.csv', 'nom.csv'));
ok(($pn['modo'] ?? '') === 'nombres' && count($pn['asignaciones']) === 2 && $pn['asignaciones'][1]['estado'] === 'sin_usuario', 'Excel solo con CARGO y NOMBRE: modo «asignar nombres» (tolera «NOMBRE COMPLETEO»)');
$na = App\Services\ImportadorCargos::aplicarNombres($pn);
ok($na === 0 || $na === 1, 'aplicar nombres por cargo no falla (' . $na . ')');
DB::insert('usuarios', ['login' => 'alc1', 'nombre' => 'Por asignar', 'cargo' => 'CARGO PARA NOMBRE', 'oficina_id' => (int)DB::val('SELECT id FROM oficinas LIMIT 1'), 'rol' => 'usuario', 'password_hash' => 'x']);
file_put_contents('/tmp/nom2.csv', "CARGO;NOMBRE\nCARGO PARA NOMBRE;RUIZ DIAZ MARIA\n");
$pn2 = App\Services\ImportadorCargos::planificar(App\Services\ImportadorCargos::leer('/tmp/nom2.csv', 'nom2.csv')); $n2 = App\Services\ImportadorCargos::aplicarNombres($pn2);
ok($n2 === 1 && DB::val("SELECT CONCAT(nombre,'|',mosca) FROM usuarios WHERE login='alc1'") === 'Ruiz Diaz Maria|RDM', 'aplicar nombres por cargo (nombre en mayúsculas del Excel → nombre propio + mosca)');
DB::insert('derivaciones', ['hoja_id' => (int)DB::val('SELECT id FROM hojas_ruta LIMIT 1'), 'de_usuario_id' => $ids3[0], 'a_usuario_id' => (int)DB::val("SELECT id FROM usuarios WHERE login='admin'"), 'tipo' => 'copia', 'estado' => 'no_recibido', 'accion' => 'x', 'proveido' => 'x', 'fecha_envio' => ahora()]);
$rr = App\Services\Usuarios::eliminar($ids3);
ok($rr['borrados'] === 2 && count($rr['conservados']) === 1 && (int)DB::val("SELECT COUNT(*) FROM usuarios WHERE id=?", [$ids3[0]]) === 1, 'Eliminar usuarios: borra los que no tienen trámites y conserva al que sí');
$adm = (int)DB::val("SELECT id FROM usuarios WHERE login='admin'"); $ra = App\Services\Usuarios::eliminar([$adm]);
ok($ra['borrados'] === 0 && count($ra['omitidos']) === 1 && (int)DB::val("SELECT COUNT(*) FROM usuarios WHERE id=?", [$adm]) === 1, 'no se elimina al último administrador');
ok(App\Services\Usuarios::desactivar([$ids3[0]]) === 1 && (int)DB::val("SELECT activo FROM usuarios WHERE id=?", [$ids3[0]]) === 0, 'Desactivar seleccionados: el usuario con trámites queda inactivo (no se borra)');
ok(trim((string)file_get_contents(dirname(__DIR__) . '/VERSION')) === '1.5', 'versión 1.5');

echo "== Migraciones repetibles\n";
DB::exec('DROP TABLE IF EXISTS migraciones'); DB::exec('DROP TABLE IF EXISTS ajustes');
DB::exec('ALTER TABLE hojas_ruta DROP COLUMN ext_anexos'); DB::exec('ALTER TABLE hojas_ruta DROP COLUMN ext_celular'); DB::exec('ALTER TABLE adjuntos DROP COLUMN derivacion_id'); DB::exec('ALTER TABLE usuarios DROP COLUMN importacion_id'); DB::exec('ALTER TABLE oficinas DROP COLUMN importacion_id'); DB::exec('DROP TABLE IF EXISTS importaciones');
$m1 = App\Services\Migrador::aplicar(); $m2 = App\Services\Migrador::aplicar();
ok(in_array('003_recepcion_y_ajustes', $m1, true) && in_array('004_adjuntos_derivacion', $m1, true) && in_array('005_importaciones', $m1, true) && $m2 === [], 'Migración aplicada una vez y repetible sin error: ' . implode(',', $m1));
ok(App\Services\Migrador::alDia(), 'alDia() es verdadero tras migrar');
ok((bool)DB::val("SELECT 1 FROM information_schema.COLUMNS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='hojas_ruta' AND COLUMN_NAME='ext_celular'") && (bool)DB::val("SELECT 1 FROM information_schema.TABLES WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='ajustes'"), 'Columnas y tabla ajustes recreadas');

echo $fallos ? "\n$fallos FALLO(S)\n" : "\nTODO OK\n";
exit($fallos ? 1 : 0);
