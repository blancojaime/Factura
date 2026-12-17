# SPEC-AF Inventario

App Flutter (Android/iOS) **100 % offline** para inventariar, fotografiar, codificar y exportar a Excel
los activos fijos de una entidad municipal.

## Funciones
- **Edificios y ambientes** (códigos con ceros: `001`, `01`), sector, GPS (`geolocator`), fotos del edificio y del acta.
- **Catálogo contable**: importar *Plan de Cuentas* y *Auxiliares* desde `.xlsx` o cargarlos a mano.
  - Cuentas: `cod_cta, partida, descripcion_partida, cuenta, descripcion_cuenta`
  - Auxiliares: `cod_cta, cod_aux, des_auxiliar`
- **Activos fijos**: ficha completa, 4 fotos comprimidas a ≤1200 px (`fotos/` en el almacenamiento de la app), QR del código, alta en lote y duplicado en lote.
- **Código único ≤ 15 caracteres**: `EDIF(3) + AMB(2) + CTA(2) + AUX(3) + CORRELATIVO(5)`.
  El correlativo se calcula dentro de una transacción SQLite con
  `SELECT COALESCE(MAX(correlativo),0)+1 … WHERE id_edificio=? AND id_ambiente=? AND id_cta=? AND id_aux_cta=?`,
  por lo que **reinicia en 1 para cada combinación**. Las longitudes son editables (suma ≤ 15).
- **Exportar**: Excel (`AUXILIAR`, `EDIFICIOS`, `AMBIENTES`, `CUENTAS`, `AUX_CTA`) o ZIP con Excel + fotos, compartible por WhatsApp/Bluetooth/correo.
- **Respaldo/restauración** local (BD + fotos en un ZIP).

## Estructura
```
lib/
  core/{db,providers,utils,widgets}   esquema SQLite, repositorio, codificación, servicios Excel/foto/GPS/respaldo
  features/{home,edificios,catalogo,activos,config,exportar}
test/                                  codificación, repositorio (SQLite), Excel, PDF, consolidación y migración
```

## Novedades v2.0
- Código con separadores `EDIF-AMB-CTA.AUX-CORR` (≤ 15 dígitos), ej. `025-02-35.021-00001`.
- Codificación por lote (auxiliar → cuenta automática) y activos `PENDIENTE` hasta completar la ficha.
- PDF de **stickers** (3×8, logo, entidad, edificio, ambiente, auxiliar, QR), **Reporte de Asignación** (PDF/Excel) y **Acta de Visita** (PDF).
- Configuración de entidad, logos, equipo/inventariador.
- **Paquetes de trabajo/resultados** (ZIP) y consolidación de varios inventariadores en una sola base.

## Manuales
- `docs/MANUAL_DE_USUARIO_Y_METODOLOGIA` (.md/.docx/.pdf): uso y metodología de campo, con capturas.
Guía detallada de instalación y pruebas: `docs/MANUAL_INSTALACION_Y_PRUEBAS.md` (también en `.docx` y `.pdf`). Excel de ejemplo en `docs/ejemplos/`.

## Ejecutar
```bash
flutter pub get
flutter test
flutter run
```
Los permisos de cámara/ubicación ya están en `AndroidManifest.xml` e `Info.plist`.

## Decisiones de diseño
- Las rutas de fotos se guardan **relativas** (`fotos/x.jpg`) para que respaldos y ZIP sean portables.
- `activos_fijos` usa FK sin `CASCADE`: no se puede borrar un edificio/ambiente/cuenta/auxiliar con activos.
- Cambiar las longitudes de codificación no altera códigos ya emitidos; configúrelas antes de empezar.
- En edición, la ubicación contable y el código de un activo quedan fijos para no romper el sticker ya pegado.
