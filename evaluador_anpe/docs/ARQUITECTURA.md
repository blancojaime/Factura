# Arquitectura y esquema de base de datos

## 1. Diagrama de arquitectura

```mermaid
flowchart TB
  subgraph UI["Interfaz de escritorio (PyQt6) – anpe/ui"]
    L[Acceso: BD cifrada + usuario] --> MW[Ventana principal]
    MW --> P1["1 Proceso + Actividades previas"] --> P2["2 Propuestas + V-1"] --> P3["3 Evaluación preliminar"] --> P4["4 Económica y técnica"] --> P5["5 Recomendación"] --> P6["6 Informes"]
  end
  subgraph SV["Servicios – anpe/servicios.py"]
    PERM["Permisos por rol"] --- AUD["Bitácora con hash encadenado"]
    ORQ["Casos de uso: crear proceso, cargar DBC/propuestas, V-1, evaluar, exportar"]
  end
  subgraph MOTOR["Motor de reglas D.S. 0181 – anpe/rules (puro, sin E/S)"]
    CAT["catalogo.py: 9 modelos, formularios, márgenes, ponderaciones"]
    ENG["engine.py: preliminar → económica → técnica → puntaje → decisión"]
    CAT --> ENG
  end
  subgraph PDF["Procesamiento documental – anpe/pdf"]
    EXT["extractor.py: texto + tablas (pdfplumber) · OCR Tesseract · firmas PAdES"]
    DBC["dbc_parser.py: Partes I/II/III, EE.TT./TDR, C-2, cronograma"]
    PRO["propuesta_parser.py: formularios, montos numeral/literal, líneas de precio"]
    CRU["cruce.py: EE.TT. ↔ propuesta (mínimos, unidades, mejoras)"]
    EXT --> DBC & PRO --> CRU
  end
  subgraph REP["Entregables – anpe/reports"]
    DOCX["word.py → Informe .docx"]
    XLSX["excel.py → Libro .xlsx (fórmulas vivas)"]
  end
  subgraph DB["Persistencia – anpe/db"]
    SEC["securedb.py: SQLite en memoria ⇄ archivo .anpedb\nAES-256-GCM, clave scrypt"]
    SCH["schema.sql (relacional)"]
  end
  UI --> SV
  SV --> MOTOR & PDF & REP & DB
  REP -. lee resultados .-> MOTOR
```

### Decisiones de diseño
| Decisión | Motivo |
|---|---|
| **Motor puro** (`rules/engine.py` recibe dataclasses y devuelve resultados) | Verificable con pruebas unitarias; la misma lógica alimenta pantalla, Word y Excel. |
| **Normativa como datos** (`catalogo.py`) | Los 9 modelos difieren en formularios, márgenes, garantías y ponderaciones; cambiarlos no exige tocar la lógica. Los formularios y factores se pueden **editar por proceso** en la UI. |
| **SQLite cifrado en reposo sin SQLCipher** | El archivo `.anpedb` = `MAGIC‖salt‖nonce‖AES-256-GCM(sqlite serializado)`; clave por `scrypt`. Funciona en Windows sin compilar extensiones nativas; cualquier alteración del archivo se detecta (GCM). |
| **Contraseñas** PBKDF2-HMAC-SHA256 (600 000 it.), bloqueo tras 5 intentos | Estándar OWASP. |
| **Bitácora con hash encadenado** | Cada registro incluye el hash del anterior: alterar o borrar uno se detecta (`Bitacora.verificar_cadena`). |
| **Cruce técnico = sugerencia, no decisión** | La Comisión es la responsable legal; la herramienta muestra evidencia y confianza y exige confirmar. |
| **Excel con fórmulas reales** | Si la Comisión corrige un precio o un CUMPLE/NO CUMPLE, el libro recalcula (corrección, factor, mínimo, puntaje, orden). Verificado recalculando con LibreOffice contra el motor. |

## 2. Roles (separación de funciones)
| Permiso | Administrador | Responsable de Evaluación | Comisión de Calificación |
|---|:-:|:-:|:-:|
| Usuarios, bitácora completa, respaldo | ✔ | – | – |
| Crear proceso | – | ✔ | – |
| Editar proceso / cargar PDF / V-1 | – | ✔ | ✔ |
| Evaluar (CUMPLE/NO CUMPLE, puntajes, decisión motivada) | – | ✔ | ✔ |
| Emitir informe FINAL (cierra el proceso) / reabrir | – | ✔ | – |
| Borrador de informe (marca de agua) | – | ✔ | ✔ |

## 3. Esquema de base de datos

```mermaid
erDiagram
  usuarios ||--o{ bitacora : "registra"
  procesos ||--o{ actividades_previas : "4 tipos"
  procesos ||--o{ cronograma : tiene
  procesos ||--o{ unidades : "ítems/lotes"
  procesos ||--o{ requisitos : "EE.TT./TDR/C-2"
  procesos ||--o{ proponentes : recibe
  procesos ||--o{ documentos : "DBC y propuestas PDF"
  procesos ||--o{ resultados : calcula
  procesos ||--o{ decisiones : "adjudica/desierta"
  procesos ||--o{ informes : "historial .docx/.xlsx"
  proponentes ||--o{ verificacion_v1 : "PRESENTÓ/NO PRESENTÓ"
  proponentes ||--|| garantias : tiene
  proponentes ||--o{ ofertas : "líneas de precio"
  proponentes ||--o{ totales_declarados : "numeral/literal"
  proponentes ||--o{ evaluacion_tecnica : "CUMPLE/NO CUMPLE, puntaje"
  requisitos ||--o{ evaluacion_tecnica : evalúa
  unidades ||--o{ ofertas : cotiza
  procesos { int id PK  text cuce UK  text modelo  text metodo  text forma_adjudicacion  real precio_referencial  text estado }
  proponentes { int id PK  int proceso_id FK  text nombre  text tipo  int orden  text preferencias_json  text override_estado }
  requisitos { int id PK  int proceso_id FK  int unidad_id FK  text tipo  real puntaje_max  int obligatorio }
  evaluacion_tecnica { int proponente_id PK,FK  int requisito_id PK,FK  text resultado  real puntaje  text sugerido  real confianza  text evidencia }
  actividades_previas { int proceso_id FK  text tipo  text fecha  text hora  text estado  text observaciones }
  decisiones { int proceso_id PK  int unidad_id PK  text tipo  int proponente_id  real monto  text causal }
```

DDL completo y comentado: [`anpe/db/schema.sql`](../anpe/db/schema.sql). Tablas (18):
`meta`, `usuarios`, `bitacora`, `procesos`, `cronograma`, `actividades_previas`, `unidades`, `documentos`, `requisitos`, `proponentes`, `verificacion_v1`, `garantias`, `ofertas`, `totales_declarados`, `evaluacion_tecnica`, `resultados`, `decisiones`, `informes`.

Restricciones relevantes: `CHECK` de rol, tipo de actividad, estado (`REALIZADA`/`NO_CORRESPONDE`), resultado técnico y tipo de informe; `UNIQUE(cuce)`, `UNIQUE(proceso_id, tipo)` en actividades previas, `FOREIGN KEY … ON DELETE CASCADE`. Los PDF no se copian a la base: se guarda ruta, **SHA-256**, páginas, firmas detectadas y el texto comprimido (para el cruce y la auditoría).

## 4. Flujo de datos de una evaluación
1. **Paso 1** – `crear_proceso` valida CUCE, método ↔ modelo, forma de adjudicación y cuantía (Seguros); `cargar_dbc` extrae datos, EE.TT./TDR y criterios C-2; `guardar_actividad` exige fecha, hora, estado y observaciones.
2. **Paso 2** – `importar_masivo` crea un proponente por subcarpeta/PDF, detecta formularios y firmas y pre-marca V-1.
3. **Pasos 3–5** – `construir_entrada` arma las dataclasses desde la BD → `engine.evaluar` → `evaluar()` persiste `resultados`/`decisiones` y registra la bitácora.
4. **Paso 6** – `exportar_informes` genera `.docx` y `.xlsx`, guarda su SHA-256 en `informes` y cierra el proceso (informe final).
