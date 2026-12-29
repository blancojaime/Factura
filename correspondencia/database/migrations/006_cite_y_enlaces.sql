-- v1.6: siglas del CITE por Secretaría/Dirección y enlaces web (Drive, etc.) en la recepción.
ALTER TABLE oficinas ADD COLUMN sigla_cite VARCHAR(20) NULL AFTER sigla;
CREATE TABLE IF NOT EXISTS enlaces_hoja (
  id INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  hoja_id INT UNSIGNED NOT NULL,
  url VARCHAR(500) NOT NULL,
  titulo VARCHAR(120) NOT NULL DEFAULT '',
  creado_por INT UNSIGNED NULL,
  creado_en DATETIME NOT NULL,
  KEY idx_enlaces_hoja (hoja_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
