<?php
declare(strict_types=1);
namespace App\Controllers;

use App\Core\{Controller, DB};

/** Consulta pública del estado de un trámite con NUR + código (sin datos personales). */
final class ConsultaController extends Controller
{
    protected array $publicas = ['index'];

    /** Trazabilidad pública: solo oficinas y cargos (sin nombres ni contenido). */
    public function index(): void
    {
        $nur = strtoupper($this->in('nur'));
        $cod = strtoupper($this->in('codigo'));
        $res = null; $error = '';
        if ($nur !== '' || $cod !== '') {
            $ip = $_SERVER['REMOTE_ADDR'] ?? '';
            $desde = date('Y-m-d H:i:s', time() - 900);
            if ((int)DB::val("SELECT COUNT(*) FROM intentos_login WHERE ok=0 AND login='consulta' AND ip=? AND fecha>=?", [$ip, $desde]) >= 10) {
                $error = 'Demasiados intentos. Intente nuevamente en unos minutos.';
            } else {
                $h = DB::one('SELECT * FROM hojas_ruta WHERE nur=? AND codigo_consulta=?', [$nur, $cod]);
                if (!$h) {
                    DB::insert('intentos_login', ['login' => 'consulta', 'ip' => $ip, 'ok' => 0, 'fecha' => ahora()]);
                    $error = 'No se encontró un trámite con esos datos.';
                } else {
                    $res = \App\Services\Trazabilidad::de($h, false);
                }
            }
        }
        $this->view('consulta/index', ['nur' => $nur, 'codigo' => $cod, 'res' => $res, 'error' => $error], 'layout_simple');
    }
}
