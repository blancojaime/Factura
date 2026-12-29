<?php
declare(strict_types=1);
namespace App\Controllers;

use App\Core\{Audit, Auth, Controller, DB, Uploader};
use App\Services\Correspondencia as C;

final class HojaController extends Controller
{
    private function pag(string $tpl, string $titulo, array $d = []): void
    {
        $this->view($tpl, $d + ['menu' => 'hojas', 'titulo' => $titulo]);
    }

    public function lista(): void
    {
        $u = Auth::user();
        $rows = DB::all("SELECT h.*, (SELECT GROUP_CONCAT(dc.cite SEPARATOR ', ') FROM documentos dc WHERE dc.hoja_id=h.id) AS cites,
            (SELECT COUNT(*) FROM derivaciones d WHERE d.hoja_id=h.id AND d.de_usuario_id=? AND d.estado<>'cancelado') AS derivadas
            FROM hojas_ruta h WHERE h.creada_por=? ORDER BY h.id DESC LIMIT 200", [$u['id'], $u['id']]);
        $this->pag('hoja/lista', 'Hojas de ruta creadas', ['rows' => $rows, 'tipos' => C::tiposHabilitados($u)]);
    }

    public function derivar(): void
    {
        $u = Auth::user();
        $hojaId = $this->inInt('id');
        $hoja = C::hoja($hojaId);
        $hold = C::tenencia((int)$u['id'], $hojaId);
        if (!$hold && (int)$hoja['creada_por'] !== (int)$u['id']) throw new \RuntimeException('No tiene esta hoja de ruta para derivarla.');
        if ($this->esPost()) {
            // Archivos digitales: se validan y guardan ANTES de derivar; si uno falla no se deriva nada.
            $guardados = [];
            try {
                $files = $_FILES['archivos'] ?? null;
                if ($files && is_array($files['name'])) {
                    foreach ($files['name'] as $i => $nombre) {
                        if ($files['error'][$i] === UPLOAD_ERR_NO_FILE) continue;
                        $guardados[] = Uploader::guardar(['name' => $nombre, 'tmp_name' => $files['tmp_name'][$i], 'size' => $files['size'][$i], 'error' => $files['error'][$i]]);
                    }
                }
                $txt = $this->in('adjunto_txt');
                if ($txt === '' && $guardados) $txt = mb_substr(implode(', ', array_column($guardados, 0)), 0, 255);
                $derId = C::derivar($u, $hojaId, $this->inInt('destino'), $this->in('tipo'), $this->in('accion'), $this->in('proveido'), ($this->in('accion') === 'ATENCIÓN URGENTE') || $this->in('urgente') === '1', $txt);
            } catch (\Throwable $e) {
                foreach ($guardados as $g) @unlink(Uploader::dir() . '/' . $g[1]);
                throw $e;
            }
            foreach ($guardados as [$orig, $disco, $mime, $tam]) {
                $aid = DB::insert('adjuntos', ['hoja_id' => $hojaId, 'documento_id' => null, 'derivacion_id' => $derId, 'nombre_original' => $orig, 'nombre_disco' => $disco, 'mime' => $mime, 'tamano' => $tam, 'subido_por' => $u['id'], 'creado_en' => ahora()]);
                Audit::log('adjuntar', 'adjunto', (int)$aid, $orig);
            }
            flash(($this->in('tipo') === 'oficial' ? 'Derivación oficial registrada.' : 'Copia derivada.') . ($guardados ? ' Se adjuntaron ' . count($guardados) . ' archivo(s).' : ''));
            redirect('hoja/derivar', ['id' => $hojaId]);
        }
        $padre = $hold['id'] ?? null;
        $enviadas = DB::all("SELECT d.*, au.nombre AS a_nombre, au.cargo AS a_cargo, ao.nombre AS a_oficina FROM derivaciones d JOIN usuarios au ON au.id=d.a_usuario_id JOIN oficinas ao ON ao.id=au.oficina_id
            WHERE d.hoja_id=? AND d.de_usuario_id=? AND d.padre_id <=> ? AND d.estado<>'cancelado' ORDER BY d.id", [$hojaId, $u['id'], $padre]);
        $docs = DB::all('SELECT d.id, d.cite, d.referencia, t.nombre AS tipo FROM documentos d JOIN tipos_documento t ON t.id=d.tipo_id WHERE d.hoja_id=? ORDER BY d.id', [$hojaId]);
        $adjuntos = DB::all('SELECT a.*, u.nombre AS por FROM adjuntos a LEFT JOIN usuarios u ON u.id=a.subido_por WHERE a.hoja_id=? ORDER BY a.id', [$hojaId]);
        $this->pag('hoja/derivar', 'Derivar hoja de ruta', [
            'adjuntos' => $adjuntos, 'hoja' => $hoja, 'docs' => $docs, 'enviadas' => $enviadas,
            'hayOficial' => (bool)array_filter($enviadas, fn($x) => $x['tipo'] === 'oficial'),
        ]);
    }

    public function quitar(): void
    {
        $d = DB::one('SELECT hoja_id FROM derivaciones WHERE id=?', [$this->inInt('id')]);
        C::cancelar(Auth::user(), $this->inInt('id'));
        flash('Derivación eliminada.');
        redirect('hoja/derivar', ['id' => $d['hoja_id'] ?? 0]);
    }

    /** Formulario: imprimir la hoja de ruta de un trámite (registrada o en blanco) con hojas anexas. */
    public function blanco(): void
    {
        $this->pag('hoja/blanco', 'Imprimir hoja de ruta (con anexas o en blanco)', ['modo' => $this->in('modo', 'blanco'), 'nur' => $this->in('nur'), 'anexas' => $this->in('anexas', '2')]);
    }

    public function imprimir(): void
    {
        $u = Auth::user();
        $nur = $this->in('nur');
        $id = $this->inInt('id');
        if (!$id && $nur === '') { $this->blanco(); return; }
        $hoja = $id ? C::hoja($id) : DB::one('SELECT * FROM hojas_ruta WHERE nur=?', [strtoupper($nur)]);
        if (!$hoja) throw new \RuntimeException("No existe la hoja de ruta «$nur».");
        if (!C::puedeVer($u, (int)$hoja['id'])) throw new \RuntimeException('No tiene acceso a esta hoja de ruta.');
        $modo = $this->in('modo') === 'blanco' ? 'blanco' : 'registrado';
        $anexas = max(0, min(20, $this->inInt('anexas')));
        $doc = DB::one('SELECT d.*, t.nombre AS tipo, o.nombre AS oficina FROM documentos d JOIN tipos_documento t ON t.id=d.tipo_id JOIN oficinas o ON o.id=d.oficina_id WHERE d.hoja_id=? ORDER BY d.id LIMIT 1', [$hoja['id']]);
        $seg = $modo === 'blanco' ? [] : C::seguimiento((int)$hoja['id']);
        // Si hay más derivaciones que bloques disponibles, se agregan anexas automáticamente.
        $necesarias = max(0, (int)ceil((count($seg) - 3) / 4));
        $this->view('hoja/imprimir', [
            'hoja' => $hoja, 'doc' => $doc, 'seg' => $seg, 'modo' => $modo, 'anexas' => max($anexas, $necesarias), 'solicitadas' => $anexas, 'titulo' => 'Hoja de ruta ' . $hoja['nur'],
        ], 'layout_print');
    }

    /** Reverso de la hoja de ruta: QR de seguimiento (se abre sin usuario ni clave desde el celular). */
    public function reverso(): void
    {
        $u = Auth::user();
        $hoja = C::hoja($this->inInt('id'));
        if (!$hoja) throw new \RuntimeException('Hoja de ruta no encontrada.');
        if (!C::puedeVer($u, (int)$hoja['id']) && !Auth::es('admin', 'ventanilla')) throw new \RuntimeException('No tiene acceso a esta hoja de ruta.');
        $this->view('hoja/reverso', ['hoja' => $hoja, 'pos' => hoja_reverso_pos(), 'tam' => hoja_reverso_tam(), 'titulo' => 'Reverso ' . $hoja['nur']], 'layout_print');
    }
}
