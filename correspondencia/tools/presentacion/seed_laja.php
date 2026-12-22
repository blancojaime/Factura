<?php
// Asigna a los usuarios de la demo los nombres reales del Excel (por cargo). Uso: php tools/presentacion/seed_laja.php
require dirname(__DIR__, 2) . '/app/bootstrap.php';
use App\Core\DB;
$rows = json_decode(file_get_contents(__DIR__ . '/nombres_cargos.json'), true);
$mapa = []; foreach ($rows as [$c, $n]) $mapa[mb_strtoupper(trim($c))] = $n;
$t = fn($s) => mb_convert_case(mb_strtolower($s), MB_CASE_TITLE);
$ok = 0; $sin = [];
foreach (DB::all("SELECT id, cargo FROM usuarios WHERE rol<>'admin'") as $u) {
    $n = $mapa[mb_strtoupper(trim($u['cargo']))] ?? null; if (!$n) { $sin[] = $u['cargo']; continue; }
    $nom = $t($n); $mosca = mb_strtoupper(implode('', array_map(fn($w) => mb_substr($w, 0, 1), array_slice(preg_split('/\s+/u', $nom), 0, 3))));
    DB::exec('UPDATE usuarios SET nombre=?, mosca=?, password_hash=?, cambiar_clave=0 WHERE id=?', [$nom, $mosca, password_hash('Demo12345', PASSWORD_DEFAULT), $u['id']]); $ok++;
}
echo "asignados: $ok; sin coincidencia: " . count($sin) . "\n";
