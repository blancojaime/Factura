<?php
// Página del reverso con el QR de seguimiento. Requiere: $hoja, $pos, $tam
use App\Services\Ajustes;
$logo = Ajustes::logoUrl(); $entidad = Ajustes::entidad();
$enlace = url_publica('consulta/index', ['nur' => $hoja['nur'], 'codigo' => $hoja['codigo_consulta']]);
?>
<section class="pagina rv-hoja">
  <div class="rv-q pos-<?= e($pos) ?> tam-<?= e($tam) ?>">
    <div class="rv-esc"><?php if ($logo): ?><img src="<?= e($logo) ?>" alt="Escudo"><?php else: ?><b><?= e($entidad) ?></b><?php endif; ?></div>
    <div class="rv-tit">¿DÓNDE ESTÁ MI TRÁMITE?</div>
    <div class="rv-qr" data-qr="<?= e($enlace) ?>" data-qr-bytes="1"></div>
    <div class="rv-ins">Apunte la cámara de su celular a este código: verá <b>en qué oficina está su trámite</b>, sin ingresar datos.</div>
    <div class="rv-nur"><?= e($hoja['nur']) ?></div>
    <div class="rv-cod">Código de control: <b><?= e($hoja['codigo_consulta']) ?></b></div>
  </div>
</section>
