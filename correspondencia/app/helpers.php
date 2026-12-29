<?php
declare(strict_types=1);

use App\Core\Config;

function e($v): string { return htmlspecialchars((string)$v, ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8'); }

function ahora(): string { return date('Y-m-d H:i:s'); }

function gestion(): int { return (int)date('Y'); }

function base_path(): string
{
    $d = str_replace('\\', '/', dirname($_SERVER['SCRIPT_NAME'] ?? '/'));
    return rtrim($d, '/');
}

function url(string $ruta = '', array $q = []): string
{
    $params = $ruta !== '' ? ['r' => $ruta] + $q : $q;
    return base_path() . '/index.php' . ($params ? '?' . http_build_query($params) : '');
}

function asset(string $p): string
{
    // ?v=versión.fecha: cuando se actualiza el sistema, el navegador descarga el CSS/JS nuevo (evita pantallas sin estilos).
    $f = ROOT . '/public/assets/' . ltrim($p, '/');
    $v = (version_sistema() ?: '0') . (is_file($f) ? '.' . filemtime($f) : '');
    return base_path() . '/assets/' . ltrim($p, '/') . '?v=' . $v;
}

function redirect(string $ruta, array $q = []): never
{
    header('Location: ' . (str_starts_with($ruta, 'http') || str_starts_with($ruta, '/') ? $ruta : url($ruta, $q)));
    exit;
}

function flash(?string $msg = null, string $tipo = 'ok')
{
    if ($msg !== null) { $_SESSION['flash'][] = [$tipo, $msg]; return null; }
    $f = $_SESSION['flash'] ?? [];
    unset($_SESSION['flash']);
    return $f;
}

function fecha_larga(?string $dt): string
{
    if (!$dt) return '';
    $t = strtotime($dt);
    $dias = ['domingo','lunes','martes','miércoles','jueves','viernes','sábado'];
    $meses = ['enero','febrero','marzo','abril','mayo','junio','julio','agosto','septiembre','octubre','noviembre','diciembre'];
    return ucfirst($dias[(int)date('w', $t)]) . ', ' . date('d', $t) . ' de ' . ucfirst($meses[(int)date('n', $t) - 1]) . ' de ' . date('Y', $t);
}

function fecha_corta(?string $dt): string { return $dt ? date('d/m/Y H:i', strtotime($dt)) : ''; }

function dias_desde(?string $dt): int
{
    if (!$dt) return 0;
    return (int)floor((time() - strtotime($dt)) / 86400);
}

function csrf_field(): string { return App\Core\Csrf::field(); }

function acciones(): array
{
    return ['PARA SU ATENCIÓN', 'ATENCIÓN URGENTE', 'SE AUTORIZA', 'PARA SU CONOCIMIENTO', 'ELABORAR INFORME', 'PREPARE RESPUESTA', 'EFECTÚE SEGUIMIENTO', 'ARCHÍVESE', 'ACUDIR EN REPRESENTACIÓN', 'CITAR REUNIÓN'];
}

/** Posición (0-9) de una acción en acciones(); reconoce también los textos de versiones anteriores. -1 si no se reconoce. */
function accion_indice(string $a): int
{
    $n = fn(string $s) => trim(preg_replace('/[^a-z ]+/', '', strtr(mb_strtolower($s, 'UTF-8'), ['á' => 'a', 'é' => 'e', 'í' => 'i', 'ó' => 'o', 'ú' => 'u', 'ü' => 'u', 'ñ' => 'n'])));
    $x = $n($a);
    foreach (acciones() as $i => $t) if ($n($t) === $x) return $i;
    $viejas = ['para su consideracion' => 0, 'accion necesaria' => 0, 'elaborar respuesta' => 5, 'archivar' => 7, 'para vobo' => 0, 'seguimiento' => 6];
    return $viejas[$x] ?? -1;
}

/** Semáforo de antigüedad de una correspondencia pendiente. */
function semaforo(?string $desde): string
{
    $d = dias_desde($desde);
    if ($d >= (int)App\Core\Config::get('dias_alerta_rojo', 6)) return 'rojo';
    if ($d >= (int)App\Core\Config::get('dias_alerta_amarillo', 3)) return 'amarillo';
    return 'verde';
}

function usuarios_agrupados(int $excluirId = 0): array
{
    $r = App\Core\DB::all('SELECT u.id, u.nombre, u.cargo, u.rol, u.login, o.nombre AS oficina FROM usuarios u JOIN oficinas o ON o.id=u.oficina_id WHERE u.activo=1 AND o.activa=1 AND u.id<>? ORDER BY o.nombre, u.nombre', [$excluirId]);
    $g = [];
    foreach ($r as $x) $g[$x['oficina']][] = $x;
    return $g;
}

/** Color estable (0-11) de una oficina: se usa para distinguir a los funcionarios por oficina. */
function color_oficina(string $oficina): int { return crc32(mb_strtolower($oficina, 'UTF-8')) % 12; }

/** Selector de funcionarios con buscador y colores por oficina (si el navegador no ejecuta JS, funciona como lista normal). */
function select_usuarios(string $name, int $excluirId = 0, string $extra = ''): string
{
    $h = '<select name="' . e($name) . '" data-buscador="1" ' . $extra . '><option value="">— Seleccione —</option>';
    foreach (usuarios_agrupados($excluirId) as $of => $us) {
        $h .= '<optgroup label="' . e($of) . '" data-color="' . color_oficina($of) . '">';
        foreach ($us as $u) $h .= '<option value="' . (int)$u['id'] . '" data-nombre="' . e($u['nombre']) . '" data-cargo="' . e($u['cargo']) . '" data-oficina="' . e($of) . '" data-color="' . color_oficina($of) . '" data-jefe="' . ($u['rol'] === 'jefe' ? '1' : '') . '" data-login="' . e($u['login']) . '">' . e($u['nombre'] . ' — ' . $u['cargo']) . '</option>';
        $h .= '</optgroup>';
    }
    return $h . '</select>';
}

/** Color y descripción formal de cada tipo de documento (por prefijo del CITE). */
function tipo_estilo(string $prefijo): array
{
    static $m = [
        'INF' => ['#16457a', 'Informa hechos, avances o resultados.'],
        'CAR' => ['#8b1e3f', 'Comunicación formal hacia otra institución o persona.'],
        'CIR' => ['#1f6f3d', 'Disposición general dirigida a varias unidades.'],
        'MEM' => ['#3f3d9a', 'Instrucción o comunicación de una autoridad.'],
        'NI'  => ['#0f766e', 'Comunicación entre unidades de la misma entidad.'],
        'INS' => ['#a16207', 'Instrucciones de cumplimiento obligatorio.'],
        'CER' => ['#475569', 'Acredita un hecho o una situación.'],
        'RA'  => ['#7c3f1d', 'Decisión administrativa con efecto legal.'],
        'IL'  => ['#6d28d9', 'Opinión jurídica sobre un asunto.'],
        'EXT' => ['#c2410c', 'Comunicación externa recibida en ventanilla.'],
        'SOL' => ['#1d6fa5', 'Petición formal de un servicio o trámite.'],
    ];
    $x = $m[strtoupper($prefijo)] ?? ['#475569', 'Documento oficial.'];
    return ['color' => $x[0], 'desc' => $x[1]];
}

function tipo_badge(string $prefijo, string $nombre): string
{
    return '<span class="tbadge" style="--tc:' . e(tipo_estilo($prefijo)['color']) . '"><i>' . e($prefijo) . '</i>' . e($nombre) . '</span>';
}

/** Archivos digitales adjuntados al derivar (ligados a una derivación). */
function adjuntos_derivacion(int $derivacionId): array
{
    static $cache = [];
    return $cache[$derivacionId] ??= App\Core\DB::all('SELECT id, nombre_original, tamano FROM adjuntos WHERE derivacion_id=? ORDER BY id', [$derivacionId]);
}
function tam_legible(int $b): string { return $b >= 1048576 ? number_format($b / 1048576, 1) . ' MB' : max(1, (int)round($b / 1024)) . ' KB'; }
function version_sistema(): string { $f = ROOT . '/VERSION'; return is_file($f) ? trim((string)file_get_contents($f)) : ''; }
function enlaces_adjuntos(int $derivacionId): string
{
    $o = '';
    foreach (adjuntos_derivacion($derivacionId) as $a) $o .= '<a class="adj" href="' . e(url('documento/descargar', ['id' => $a['id']])) . '">📎 ' . e($a['nombre_original']) . ' <small>(' . tam_legible((int)$a['tamano']) . ')</small></a> ';
    return $o;
}

// ---------- v1.6: enlaces web (Drive, etc.) de la recepción ----------
/** Enlaces web guardados en una hoja de ruta (lista de ['url','titulo']). */
function enlaces_web_lista(int $hojaId): array
{
    static $c = [];
    if (!isset($c[$hojaId])) {
        try { $c[$hojaId] = App\Core\DB::all('SELECT id, url, titulo FROM enlaces_hoja WHERE hoja_id=? ORDER BY id', [$hojaId]); }
        catch (\Throwable $e) { $c[$hojaId] = []; }
    }
    return $c[$hojaId];
}

/** Enlaces web como HTML (se abren en otra pestaña). */
function enlaces_web(int $hojaId, string $prefijo = '🔗 '): string
{
    $o = '';
    foreach (enlaces_web_lista($hojaId) as $x) {
        $t = $x['titulo'] !== '' ? $x['titulo'] : preg_replace('#^https?://(www\.)?#', '', $x['url']);
        $o .= '<a class="adj" href="' . e($x['url']) . '" target="_blank" rel="noopener noreferrer">' . $prefijo . e(mb_strimwidth($t, 0, 60, '…')) . '</a> ';
    }
    return $o;
}

// ---------- v1.4: tamaño de papel y URL pública ----------
/** Tamaños de papel disponibles: [etiqueta, valor CSS de @page, ancho mm, alto mm]. */
function papeles(): array
{
    return ['carta' => ['Carta (21,6 × 27,9 cm)', 'letter', 215.9, 279.4], 'oficio' => ['Oficio (21,6 × 33,0 cm)', '216mm 330mm', 216, 330],
            'a4' => ['A4 (21,0 × 29,7 cm)', 'A4', 210, 297], 'legal' => ['Legal (21,6 × 35,6 cm)', 'legal', 215.9, 355.6]];
}

/** Papel vigente: ?papel= (solo esa impresión) > ajuste de la entidad > Carta. */
function papel_actual(): string
{
    $p = strtolower((string)($_GET['papel'] ?? ''));
    if (!isset(papeles()[$p])) $p = strtolower(App\Services\Ajustes::get('papel', 'carta'));
    return isset(papeles()[$p]) ? $p : 'carta';
}

/** Reglas @page y medidas del papel elegido (CSS no admite var() dentro de @page, por eso se generan aquí). */
function papel_css(): string
{
    [, $size, $w, $h] = papeles()[papel_actual()];
    $cw = $w - 16; $ch = $h - 16 - 1;
    $s = str_contains($size, 'mm') ? $size : $size . ' portrait'; // con medidas en mm no se admite la palabra «portrait»
    return '<style>@page{size:' . $s . ';margin:12mm}@page hoja{size:' . $s . ';margin:8mm}@page carta{size:' . $s . ';margin:8mm}@page sello{size:' . $s . ';margin:0}'
        . ':root{--pw:' . round($cw, 1) . 'mm;--ph:' . round($ch, 1) . 'mm;--pgw:' . $w . 'mm;--pgh:' . $h . 'mm}</style>';
}

/** Selector «Tamaño de papel» para las barras de impresión (recarga la misma página con ?papel=). */
function papel_selector(): string
{
    $cur = papel_actual(); $o = '';
    foreach (papeles() as $k => [$t]) $o .= '<option value="' . e($k) . '"' . ($k === $cur ? ' selected' : '') . '>' . e($t) . '</option>';
    return '<label class="papel-sel noprint">Tamaño de papel <select onchange="var u=new URL(location.href);u.searchParams.set(\'papel\',this.value);location.href=u.toString()">' . $o . '</select></label>';
}

/** URL absoluta (para los QR que se escanean desde un celular, sin sesión). */
function url_publica(string $ruta = '', array $q = []): string
{
    $base = rtrim(App\Services\Ajustes::get('url_publica', ''), '/');
    if ($base === '') {
        $https = (!empty($_SERVER['HTTPS']) && $_SERVER['HTTPS'] !== 'off') || ($_SERVER['HTTP_X_FORWARDED_PROTO'] ?? '') === 'https';
        $base = ($https ? 'https' : 'http') . '://' . ($_SERVER['HTTP_HOST'] ?? 'localhost') . base_path();
    } else {
        $base .= '';
    }
    $params = $ruta !== '' ? ['r' => $ruta] + $q : $q;
    return $base . '/index.php' . ($params ? '?' . http_build_query($params) : '');
}

/** Posición del QR de seguimiento en el reverso (por defecto: media derecha). */
function hoja_reverso_pos(): string { $p = (string)($_GET['pos'] ?? 'md'); return in_array($p, ['sd', 'md', 'id', 'si', 'mi', 'ii'], true) ? $p : 'md'; }
function hoja_reverso_tam(): string { $t = (string)($_GET['tam'] ?? 'm'); return in_array($t, ['p', 'm', 'g'], true) ? $t : 'm'; }
