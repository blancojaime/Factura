<?php
declare(strict_types=1);

require dirname(__DIR__) . '/app/bootstrap.php';

/** Registra el error y devuelve un código corto para que el usuario lo informe. */
function registrar_error(string $detalle): string
{
    $id = strtoupper(bin2hex(random_bytes(3)));
    $u = $_SESSION['uid'] ?? '-';
    @file_put_contents(ROOT . '/storage/logs/error.log', '[' . date('c') . "] [$id] usuario=$u " . ($_SERVER['REQUEST_METHOD'] ?? '') . ' ' . ($_SERVER['REQUEST_URI'] ?? '') . "\n" . $detalle . "\n\n", FILE_APPEND);
    return $id;
}
function pagina_error(string $id, ?string $extra = null): void
{
    if (!headers_sent()) { http_response_code(500); header('Content-Type: text/html; charset=utf-8'); }
    $volver = htmlspecialchars((string)($_SERVER['HTTP_REFERER'] ?? ''), ENT_QUOTES);
    echo '<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Error</title><body style="font-family:sans-serif;padding:2rem;max-width:640px;margin:auto"><h1>No se pudo completar la operación</h1><p>Ocurrió un problema en el servidor. <b>Sus datos anteriores están a salvo.</b> Vuelva a la pantalla anterior y repita la operación; si se repite, informe al administrador el código <b>' . $id . '</b>.</p><p><a href="' . ($volver ?: '.') . '" style="padding:.6rem 1rem;background:#16457a;color:#fff;border-radius:6px;text-decoration:none">Volver</a> &nbsp; <a href="./">Ir al inicio</a></p>' . ($extra ? '<pre style="white-space:pre-wrap">' . htmlspecialchars($extra) . '</pre>' : '') . '</body>';
}
// Errores fatales de PHP (memoria, tiempo de ejecución…): antes dejaban la pantalla en blanco.
register_shutdown_function(function () {
    $e = error_get_last();
    if ($e && in_array($e['type'], [E_ERROR, E_PARSE, E_CORE_ERROR, E_COMPILE_ERROR], true)) {
        $id = registrar_error('FATAL ' . $e['message'] . ' en ' . $e['file'] . ':' . $e['line']);
        if (!headers_sent()) pagina_error($id);
    }
});

try {
    App\Core\Router::run();
} catch (Throwable $e) {
    error_log((string)$e);
    $id = registrar_error((string)$e);
    ob_get_level() && ob_end_clean();
    pagina_error($id, App\Core\Config::get('debug', false) ? (string)$e : null);
}
