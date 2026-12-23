<?php if (!$plan): ?>
<div class="card estructura">
  <h3>Estructura que debe tener el Excel</h3>
  <p>El archivo (.xlsx o .csv) debe tener <b>una fila de títulos</b> y debajo una fila por cada cargo. Los títulos pueden estar en cualquier orden, con mayúsculas o minúsculas:</p>
  <table class="t"><thead><tr><th>Ítem</th><th>UNIDAD ORGANIZACIONAL</th><th>CARGO <small>(o «Puesto Organizacional»)</small></th><th>NOMBRE COMPLETO <small>(opcional)</small></th></tr></thead><tbody>
    <tr><td>101</td><td>DESPACHO ALCALDE MUNICIPAL</td><td>ALCALDE (SA) MUNICIPAL</td><td>Apellido paterno, materno y nombres</td></tr>
    <tr><td>102</td><td>SECRETARÍA MUNICIPAL ADMINISTRATIVA FINANCIERA</td><td>SECRETARIO MUNICIPAL ADMINISTRATIVO FINANCIERO</td><td>Apellido paterno, materno y nombres</td></tr>
    <tr><td>103</td><td>SECRETARÍA MUNICIPAL ADMINISTRATIVA FINANCIERA</td><td>RESPONSABLE DE ARCHIVO</td><td>Apellido paterno, materno y nombres</td></tr></tbody></table>
  <ul>
    <li><b>Ítem</b>: número único de cada cargo (de él se forma el usuario, por ejemplo Ítem 101 → usuario <code>u101</code>). No se puede repetir.</li>
    <li><b>UNIDAD ORGANIZACIONAL</b>: la oficina. Se crea una oficina por cada unidad distinta.</li>
    <li><b>CARGO</b>: el cargo. Se crea un usuario por cada fila.</li>
    <li><b>NOMBRE COMPLETO</b> (opcional): si lo incluye, el usuario se crea con ese nombre; si no, queda «Por asignar» y se asigna después en <i>Asignar nombres</i>.</li>
  </ul>
  <p><b>Solo asignar nombres a cargos que ya existen:</b> suba un Excel con solo dos columnas, <b>CARGO</b> y <b>NOMBRE COMPLETO</b>; el sistema busca cada cargo y le pone su nombre.</p>
  <p><a class="btn" href="<?= url('admin/plantilla') ?>">Descargar plantilla de Excel (.xlsx)</a></p>
</div>
<?php endif; ?>
<?php if (!$plan): ?>
<div class="card">
  <p>Suba el archivo Excel con las columnas <b>Ítem</b>, <b>UNIDAD ORGANIZACIONAL</b> y <b>Puesto Organizacional</b>. Se mostrará un resumen para que lo revise <b>antes</b> de crear nada.</p>
  <form method="post" enctype="multipart/form-data" class="form"><?= csrf_field() ?>
    <label>Archivo Excel (.xlsx) o CSV<input type="file" name="archivo" accept=".xlsx,.csv" required></label>
    <button class="btn primary">Subir y revisar</button></form>
  <p class="muted">Se creará una oficina por cada unidad y un usuario por cada cargo, con el nombre «Por asignar» y una clave temporal. Si repite la importación, no se duplican los datos.</p>
</div>
<?php elseif (($plan['modo'] ?? '') === 'nombres'): $est = ['asignar' => 'Se asignará', 'igual' => 'Ya tiene ese nombre', 'sin_usuario' => 'No existe ese cargo en el sistema', 'ambiguo' => 'Hay varios usuarios con ese cargo (se omite)']; ?>
<div class="flash ok">Revise este resumen. Todavía no se ha cambiado nada.</div>
<?php foreach ($plan['avisos'] as $a): ?><div class="flash warn">⚠ <?= e($a) ?></div><?php endforeach; ?>
<h3>Asignación de nombres por cargo</h3>
<table class="t"><thead><tr><th>Cargo</th><th>Usuario</th><th>Nombre actual</th><th>Nombre nuevo</th><th>Estado</th></tr></thead><tbody>
<?php foreach ($plan['asignaciones'] as $x): ?><tr class="<?= $x['estado'] === 'asignar' ? '' : 'copia' ?>"><td><?= e($x['cargo']) ?></td><td><code><?= e($x['login'] ?: '—') ?></code></td><td><?= e($x['actual'] ?: '—') ?></td><td><b><?= e($x['nombre']) ?></b></td><td><?= e($est[$x['estado']] ?? $x['estado']) ?></td></tr><?php endforeach; ?></tbody></table>
<form method="post" action="<?= url('admin/importar_confirmar') ?>"><?= csrf_field() ?>
  <button class="btn primary" data-confirm="¿Asignar los nombres mostrados?">Confirmar y asignar nombres</button>
  <button class="btn" name="cancelar" value="1">Cancelar</button></form>
<?php else: $nuevasO = array_filter($plan['oficinas'], fn($o) => !$o['existe']); $nuevosU = array_filter($plan['usuarios'], fn($u) => !$u['existe']); ?>
<div class="flash ok">Revise este resumen. Todavía no se ha creado nada.</div>
<p><b><?= count($nuevasO) ?></b> oficina(s) nueva(s) · <b><?= count($nuevosU) ?></b> usuario(s) nuevo(s) · <?= count($plan['usuarios']) - count($nuevosU) ?> ya existente(s) (se omiten).</p>
<?php foreach ($plan['avisos'] as $a): ?><div class="flash warn">⚠ <?= e($a) ?></div><?php endforeach; ?>
<h3>Oficinas</h3>
<table class="t"><thead><tr><th>Nombre</th><th>Sigla (para el CITE)</th><th>Estado</th></tr></thead><tbody>
<?php foreach ($plan['oficinas'] as $o): ?><tr><td><?= e($o['nombre']) ?></td><td><?= e($o['sigla']) ?></td><td><?= $o['existe'] ? 'Ya existe' : 'Se creará' ?></td></tr><?php endforeach; ?></tbody></table>
<h3>Usuarios (uno por cargo)</h3>
<table class="t"><thead><tr><th>Ítem</th><th>Usuario</th><th>Oficina</th><th>Cargo</th><th>Nombre</th><th>Rol</th><th>Depende de</th><th></th></tr></thead><tbody>
<?php foreach ($plan['usuarios'] as $u): ?><tr><td><?= e($u['item']) ?></td><td><code><?= e($u['login']) ?></code></td><td><?= e($u['unidad']) ?></td><td><?= e($u['cargo']) ?></td><td><?= e($u['nombre'] ?? '') ?: '<i>Por asignar</i>' ?></td><td><?= e($u['rol']) ?></td><td><?= e($u['jefe'] ?? '—') ?></td><td><?= $u['existe'] ? 'ya existe' : '' ?></td></tr><?php endforeach; ?></tbody></table>
<form method="post" action="<?= url('admin/importar_confirmar') ?>"><?= csrf_field() ?>
  <button class="btn primary" data-confirm="¿Crear las oficinas y usuarios mostrados?">Confirmar e importar</button>
  <button class="btn" name="cancelar" value="1">Cancelar</button></form>
<?php endif; ?>
<?php if (!empty($lotes)): ?>
<h3>Historial de importaciones</h3>
<table class="t"><thead><tr><th>Fecha</th><th>Archivo</th><th>Oficinas</th><th>Usuarios</th><th>Estado</th><th></th></tr></thead><tbody>
<?php foreach ($lotes as $l): ?><tr><td><?= e(fecha_corta($l['fecha'])) ?></td><td><?= e($l['archivo'] ?: '—') ?></td><td><?= (int)$l['n_oficinas'] ?></td><td><?= (int)$l['n_usuarios'] ?></td>
  <td><?= $l['estado'] === 'eliminada' ? 'Eliminada el ' . e(fecha_corta($l['eliminada_en'])) : 'Aplicada' ?></td>
  <td><?php if ($l['estado'] !== 'eliminada'): ?><form method="post" action="<?= url('admin/importar_eliminar') ?>"><?= csrf_field() ?><input type="hidden" name="id" value="<?= (int)$l['id'] ?>"><button class="btn sm" data-confirm="¿Eliminar los registros creados por esta importación? Se borrarán las oficinas y usuarios que aún no tienen trámites; los que ya tienen actividad se conservan.">Eliminar registros</button></form><?php endif; ?></td></tr><?php endforeach; ?></tbody></table>
<p class="muted">«Eliminar registros» deshace la importación: borra los usuarios y oficinas que creó, salvo los que ya tienen trámites o actividad.</p>
<?php endif; ?>
