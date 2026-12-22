# JB-Activos

App Flutter (Android/iOS) **100 % offline** para inventariar, fotografiar, codificar y exportar a Excel
los activos fijos de una entidad municipal. Autor: Jaime Blanco — Consultor Administrativo Financiero.
(Antes llamada *SPEC-AF Inventario*.)

## Descargar el APK (versión 3.2.0)
`releases/JB-Activos_v3.2.0.apk` en este repositorio, o desde GitHub → *Actions* → último flujo verde → artefacto **jb-activos-apk**.
Instalación y actualización: `docs/MANUAL_INSTALACION_Y_PRUEBAS.md` §0.1.

## Funciones (v3.0)
- **Ingreso con usuario y contraseña** (Administrador, Inventariador, Unidad de AF); **15 días de prueba** y **activación por equipo** (firma Ed25519; la clave privada no está en el repositorio).
- **Edificios y ambientes** con responsable en lista desplegable (+ «registrar otro nombre»).
- **Catálogo contable desde un Excel** (`PLAN_DE_CUENTAS` + `AUXILIARES`); auxiliares nuevos con correlativo automático.
- **Código impreso ≤ 15 caracteres** con separadores, p. ej. `025-02-35021-01` (cuenta y auxiliar contable unidos, sin punto; segmentos configurables, suma ≤ 12 dígitos).
- Eliminar con renumeración antes de imprimir; **anular** después, con reporte de anulados por edificio y ambiente.
- **Fichas técnicas** de vehículos (revalúo) e inmuebles (avalúo) con 4 fotos y PDF individual.
- **Unidad de Activos Fijos**: Acta de Conformidad → Ingreso → Salida → Acta de Entrega (PDF).
- Stickers PDF, Reporte de Asignación, Acta de Visita, paquetes de trabajo/resultados y consolidación.

## Estructura
```
lib/
  core/{db,providers,utils,widgets}   esquema SQLite, repositorio, codificación, servicios Excel/foto/GPS/respaldo
  features/{home,edificios,catalogo,activos,config,exportar}
test/                                  codificación, repositorio (SQLite), Excel, PDF, consolidación y migración
```

## Manuales (`docs/`, en .md/.docx/.pdf)
- `MANUAL_DE_USUARIO_Y_METODOLOGIA`: uso y metodología de campo.
- `MANUAL_INSTALACION_Y_PRUEBAS`: instalación, actualización, pruebas y anexo con la estructura del Excel del catálogo.
- `MANUAL_UNIDAD_ACTIVOS_FIJOS`: uso y pruebas del módulo de almacén.
- `MANUAL_EMULADOR_PASO_A_PASO`: pruebas en emulador. Excel de ejemplo en `docs/ejemplos/`.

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
