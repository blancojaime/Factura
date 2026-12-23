<p class="muted">Use esta pantalla cuando algo falle en el servidor (se sale del sistema, no sube archivos, la hora sale mal…). Envíe una captura al soporte.</p>
<table class="t"><tbody><?php foreach ($filas as $k => $v): ?><tr><th style="width:36%;text-align:left"><?= e($k) ?></th><td><?= e($v) ?></td></tr><?php endforeach; ?></tbody></table>
<h3>Últimos errores registrados</h3>
<?php if ($ultimas === ''): ?><p class="muted">No hay errores registrados. ✔</p><?php else: ?><pre style="white-space:pre-wrap;max-height:360px;overflow:auto;background:#f6f8fb;border:1px solid #d5dce6;padding:.7rem;font-size:.8rem"><?= e($ultimas) ?></pre><?php endif; ?>
