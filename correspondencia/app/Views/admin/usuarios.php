<p class="noprint"><a class="btn primary" href="<?= url('admin/usuario') ?>">+ Nuevo usuario</a></p>
<form method="post" action="<?= url('admin/usuarios_eliminar') ?>" id="fusuarios"><?= csrf_field() ?>
<p class="noprint"><label>Filtrar: <input type="search" data-filtro="tbody tr"></label>
  <button class="btn" name="accion" value="eliminar" data-confirm="¿Eliminar los usuarios marcados? Solo se borran los que todavía no tienen trámites; los demás se conservan.">Eliminar seleccionados</button>
  <button class="btn" name="accion" value="desactivar" data-confirm="¿Desactivar los usuarios marcados? Ya no podrán ingresar, pero su historial se conserva.">Desactivar seleccionados</button>
  <span class="muted">Marque uno o varios cargos en la primera columna.</span></p>
<table class="t"><thead><tr><th style="width:2rem"><input type="checkbox" data-todos="#fusuarios tbody input[type=checkbox]" title="Marcar todos"></th><th>Usuario</th><th>Nombre / Cargo</th><th>Oficina</th><th>Jefe</th><th>Rol</th><th>Estado</th><th></th></tr></thead><tbody>
<?php foreach ($rows as $r): ?><tr><td><input type="checkbox" name="ids[]" value="<?= (int)$r['id'] ?>" aria-label="Marcar <?= e($r['login']) ?>"></td><td><?= e($r['login']) ?></td><td><b><?= e($r['nombre']) ?></b><br><small><?= e($r['cargo']) ?></small></td><td><?= e($r['oficina']) ?></td><td><?= e($r['jefe']) ?></td><td><?= e($r['rol']) ?></td><td><?= $r['activo'] ? 'Activo' : 'Inactivo' ?></td>
  <td class="acciones"><a class="btn sm" href="<?= url('admin/usuario', ['id' => $r['id']]) ?>">Editar</a> <button class="btn sm" name="solo" value="<?= (int)$r['id'] ?>" data-confirm="¿Eliminar el usuario «<?= e($r['login']) ?>»? Solo se borra si todavía no tiene trámites.">Eliminar</button></td></tr><?php endforeach; ?></tbody></table>
</form>
<p class="muted">Los usuarios que ya tienen trámites no se pueden borrar (para no perder el historial): use <b>Desactivar</b>. No puede eliminarse a sí mismo ni al último administrador.</p>
