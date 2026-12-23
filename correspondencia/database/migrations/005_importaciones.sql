-- v1.4: historial de importaciones de Excel y posibilidad de deshacerlas (Eliminar registros).
CREATE TABLE IF NOT EXISTS importaciones (
  id INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  fecha DATETIME NOT NULL,
  usuario_id INT UNSIGNED NULL,
  archivo VARCHAR(200) NOT NULL DEFAULT '',
  n_oficinas INT UNSIGNED NOT NULL DEFAULT 0,
  n_usuarios INT UNSIGNED NOT NULL DEFAULT 0,
  estado VARCHAR(20) NOT NULL DEFAULT 'aplicada',
  eliminada_en DATETIME NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
ALTER TABLE usuarios ADD COLUMN importacion_id INT UNSIGNED NULL;
ALTER TABLE oficinas ADD COLUMN importacion_id INT UNSIGNED NULL;
