# Matriz de reglas de negocio – 9 modelos de DBC ANPE (D.S. N° 0181 – NB-SABS)

> Generada automáticamente desde `anpe/rules/catalogo.py` (`python scripts/generar_matriz.py`). Es la **misma** configuración que ejecuta el motor.

> **Parámetros a confirmar contra el DBC vigente de cada proceso:** denominación y alcance de formularios (p. ej. sufijos A-2a/b/c/d, B-3), factores de preferencia marcados *provisional*, umbral técnico de consultoría (70/100) y qué omisiones son subsanables. Todos son editables por proceso en la aplicación.

## 1. Resumen comparativo

| N° | Modelo | Proponentes elegibles | Métodos | Adjudicación | Garantía seriedad (> Bs200.000) | Márgenes de preferencia |
|---|---|---|---|---|---|---|
| 1 | **Adquisición de Bienes** | Persona jurídica (empresa), Empresa unipersonal, Persona natural, Asociación accidental | Precio Evaluado Más Bajo; Calidad, Propuesta Técnica y Costo | Total, Ítems, Lotes, Paquetes | 1 % | MyPES / OECAS / APP (×0.80 *provisional*); Producción nacional (×0.80 *provisional*) |
| 2 | **Contratación de Obras** | Persona jurídica (empresa), Empresa unipersonal, Asociación accidental | Precio Evaluado Más Bajo; Calidad, Propuesta Técnica y Costo | Total, Ítems, Lotes | 1 % | Empresa nacional (Obras) – 5 % (×0.95) |
| 3 | **Servicios Generales** | Persona jurídica (empresa), Empresa unipersonal, Persona natural, Asociación accidental | Precio Evaluado Más Bajo; Calidad, Propuesta Técnica y Costo; Presupuesto Fijo | Total, Ítems, Lotes | 1 % | MyPES / OECAS / APP (×0.80 *provisional*) |
| 4 | **Servicios de Consultoría para Empresas Consultoras** | Persona jurídica (empresa), Empresa unipersonal, Asociación accidental | Calidad, Propuesta Técnica y Costo; Calidad; Presupuesto Fijo; Menor Costo | Total | 0.5 % | — |
| 5 | **Servicios de Consultoría Individual** | Persona natural | Calidad; Calidad, Propuesta Técnica y Costo | Total | 0.5 % | — |
| 6 | **Servicios de Supervisión Técnica** | Persona jurídica (empresa), Empresa unipersonal, Asociación accidental, Persona natural | Calidad, Propuesta Técnica y Costo; Calidad; Presupuesto Fijo; Menor Costo | Total | 0.5 % | — |
| 7 | **Adquisición de Productos Farmacéuticos – Medicamentos** | Persona jurídica (empresa), Empresa unipersonal, Asociación accidental | Precio Evaluado Más Bajo; Calidad, Propuesta Técnica y Costo | Ítems | 1 % | Buenas Prácticas de Manufactura – Medicamentos (10 %) (×0.90); Producción nacional (×0.80 *provisional*) |
| 8 | **Contratación de Seguros** | Persona jurídica (empresa) | Precio Evaluado Más Bajo; Calidad, Propuesta Técnica y Costo | Total, Lotes, Ramos | 1 % | — |
| 9 | **Adquisición o Arrendamiento de Bienes Inmuebles** | Persona jurídica (empresa), Empresa unipersonal, Persona natural, Asociación accidental | Precio Evaluado Más Bajo | Total | 1 % | — |

## 2.1 Adquisición de Bienes

*Incluye adjudicación por total, ítems o lotes; subasta electrónica cuando aplique.*

**Formularios verificados en V-1 (PRESENTÓ / NO PRESENTÓ):**

| Código | Formulario | Obligatorio | Firma | Omisión | Aplica a |
|---|---|---|---|---|---|
| A-1 | Presentación de Propuesta y Declaración Jurada | Sí | sí – **descalifica** | **descalifica** | Todos |
| A-2a | Identificación del proponente – Persona jurídica | Sí | no | subsanable | Persona jurídica (empresa) |
| A-2b | Identificación del proponente – Empresa unipersonal | Sí | no | subsanable | Empresa unipersonal |
| A-2c | Identificación del proponente – Asociación accidental | Sí | no | subsanable | Asociación accidental |
| A-2d | Identificación del proponente – Persona natural | Sí | no | subsanable | Persona natural |
| RE | Reporte Electrónico de precios (RUPE/SICOES) | Sí | no | **descalifica** | Todos |
| C-1 | Especificaciones técnicas propuestas | Sí | no | **descalifica** | Todos |
| C-2 | Condiciones adicionales | No | sí – subsanable | subsanable | Todos · solo Calidad, Propuesta Técnica y Costo |

**Puntaje por método:**

| Método | Estructura | Económico | Técnico | Detalle |
|---|---|---|---|---|
| Precio Evaluado Más Bajo | Menor precio ajustado + técnica CUMPLE/NO CUMPLE en cascada | — | — | Gana el menor precio evaluado que cumple todo |
| Calidad, Propuesta Técnica y Costo | CUMPLE + condiciones adicionales (C-2) | 30 | 35 (cumple) + ≤35 (C-2) | Total 100 |

**Formularios de evaluación (Anexo 2):** Formulario V-1 – Evaluación Preliminar · Formulario V-2 – Evaluación de Especificaciones Técnicas (CUMPLE / NO CUMPLE) · Formulario V-3 – Condiciones Adicionales (C-2) y puntaje


## 2.2 Contratación de Obras

*Margen de preferencia para empresa nacional 5 % (factor 0,95).*

**Formularios verificados en V-1 (PRESENTÓ / NO PRESENTÓ):**

| Código | Formulario | Obligatorio | Firma | Omisión | Aplica a |
|---|---|---|---|---|---|
| A-1 | Presentación de Propuesta y Declaración Jurada | Sí | sí – **descalifica** | **descalifica** | Todos |
| A-2a | Identificación del proponente – Persona jurídica | Sí | no | subsanable | Persona jurídica (empresa) |
| A-2b | Identificación del proponente – Empresa unipersonal | Sí | no | subsanable | Empresa unipersonal |
| A-2c | Identificación del proponente – Asociación accidental | Sí | no | subsanable | Asociación accidental |
| A-7 | Cronograma de ejecución de obra | Sí | no | **descalifica** | Todos |
| A-8 | Cronograma de movilización / personal y equipo | Sí | no | subsanable | Todos |
| B-1 | Presupuesto por ítems y general de la obra | Sí | no | **descalifica** | Todos |
| B-2 | Análisis de precios unitarios | Sí | no | **descalifica** | Todos |
| B-3 | Cargas sociales / beneficios sociales e IVA | Sí | no | subsanable | Todos |
| RE | Reporte Electrónico de precios (RUPE/SICOES) | Sí | no | **descalifica** | Todos |
| C-1 | Especificaciones técnicas propuestas | Sí | no | **descalifica** | Todos |
| C-2 | Condiciones adicionales | No | sí – subsanable | subsanable | Todos · solo Calidad, Propuesta Técnica y Costo |

**Puntaje por método:**

| Método | Estructura | Económico | Técnico | Detalle |
|---|---|---|---|---|
| Precio Evaluado Más Bajo | Menor precio ajustado + técnica CUMPLE/NO CUMPLE en cascada | — | — | Gana el menor precio evaluado que cumple todo |
| Calidad, Propuesta Técnica y Costo | CUMPLE + condiciones adicionales (C-2) | 30 | 35 (cumple) + ≤35 (C-2) | Total 100 |

**Formularios de evaluación (Anexo 2):** Formulario V-1 – Evaluación Preliminar (Obras) · Formulario V-2 – Evaluación de Especificaciones Técnicas (CUMPLE / NO CUMPLE) · Formulario V-3 – Calidad / Propuesta Técnica y Costo


## 2.3 Servicios Generales

*Presupuesto Fijo solo para servicios discontinuos.*

**Variantes:** Servicio continuo; Servicio discontinuo

**Formularios verificados en V-1 (PRESENTÓ / NO PRESENTÓ):**

| Código | Formulario | Obligatorio | Firma | Omisión | Aplica a |
|---|---|---|---|---|---|
| A-1 | Presentación de Propuesta y Declaración Jurada | Sí | sí – **descalifica** | **descalifica** | Todos |
| A-2a | Identificación del proponente – Persona jurídica | Sí | no | subsanable | Persona jurídica (empresa) |
| A-2b | Identificación del proponente – Empresa unipersonal | Sí | no | subsanable | Empresa unipersonal |
| A-2c | Identificación del proponente – Asociación accidental | Sí | no | subsanable | Asociación accidental |
| A-2d | Identificación del proponente – Persona natural | Sí | no | subsanable | Persona natural |
| RE | Reporte Electrónico de precios (RUPE/SICOES) | Sí | no | **descalifica** | Todos |
| C-1 | Especificaciones técnicas propuestas | Sí | no | **descalifica** | Todos |
| C-2 | Condiciones adicionales | No | sí – subsanable | subsanable | Todos · solo Calidad, Propuesta Técnica y Costo |

**Puntaje por método:**

| Método | Estructura | Económico | Técnico | Detalle |
|---|---|---|---|---|
| Precio Evaluado Más Bajo | Menor precio ajustado + técnica CUMPLE/NO CUMPLE en cascada | — | — | Gana el menor precio evaluado que cumple todo |
| Calidad, Propuesta Técnica y Costo | CUMPLE + condiciones adicionales (C-2) | 30 | 35 (cumple) + ≤35 (C-2) | Total 100 |
| Presupuesto Fijo | CUMPLE + condiciones adicionales (C-2) | 0 | 50 (cumple) + ≤50 (C-2) | Total 100 |

**Formularios de evaluación (Anexo 2):** Formulario V-1 – Evaluación Preliminar · Formulario V-2 – Evaluación de Especificaciones Técnicas · Formulario V-3 – Condiciones Adicionales (C-2)


## 2.4 Servicios de Consultoría para Empresas Consultoras

*Garantía de seriedad de propuesta 0,5 %. Umbral técnico 70/100 (editable).*

**Formularios verificados en V-1 (PRESENTÓ / NO PRESENTÓ):**

| Código | Formulario | Obligatorio | Firma | Omisión | Aplica a |
|---|---|---|---|---|---|
| A-1 | Presentación de Propuesta y Declaración Jurada | Sí | sí – **descalifica** | **descalifica** | Todos |
| A-2a | Identificación del proponente – Persona jurídica | Sí | no | subsanable | Persona jurídica (empresa) |
| A-2b | Identificación del proponente – Empresa unipersonal | Sí | no | subsanable | Empresa unipersonal |
| A-2c | Identificación del proponente – Asociación accidental | Sí | no | subsanable | Asociación accidental |
| A-3 | Experiencia general y específica de la empresa | Sí | no | **descalifica** | Todos |
| A-4 | Experiencia y formación del Gerente / Director del servicio | Sí | sí – subsanable | **descalifica** | Todos |
| A-5 | Personal clave propuesto (formación y experiencia) | Sí | sí – subsanable | **descalifica** | Todos |
| A-6 | Compromiso del personal clave | No | sí – subsanable | subsanable | Todos |
| B-1 | Propuesta económica | Sí | no | **descalifica** | Todos |
| C-1 | Propuesta técnica (enfoque y metodología) | Sí | no | **descalifica** | Todos |
| C-2 | Condiciones adicionales | No | sí – subsanable | subsanable | Todos |

**Puntaje por método:**

| Método | Estructura | Económico | Técnico | Detalle |
|---|---|---|---|---|
| Calidad, Propuesta Técnica y Costo | Criterios puntuados (suman 100) ponderados | 30 | 70 | Umbral técnico 70 / 100 |
| Calidad | Criterios puntuados (suman 100) ponderados | 0 | 100 | Umbral técnico 70 / 100 |
| Presupuesto Fijo | Criterios puntuados (suman 100) ponderados | 0 | 100 | Umbral técnico 70 / 100 |
| Menor Costo | Umbral técnico + menor costo | — | ≥ 70 / 100 | Entre los que superan el umbral, el de menor costo |

**Formularios de evaluación (Anexo 2):** Formulario V-1 – Evaluación Preliminar (Consultoría) · Formulario V-2 – Evaluación de la Propuesta Técnica · Formulario V-3 – Evaluación Económica y Puntaje Total


## 2.5 Servicios de Consultoría Individual

*Dirigida solo a personas naturales. CPTC: 30 pts económica / 70 pts técnica.*

**Variantes:** Consultor individual de línea; Consultor individual por producto

**Formularios verificados en V-1 (PRESENTÓ / NO PRESENTÓ):**

| Código | Formulario | Obligatorio | Firma | Omisión | Aplica a |
|---|---|---|---|---|---|
| A-1 | Presentación de Propuesta y Declaración Jurada | Sí | sí – **descalifica** | **descalifica** | Todos |
| A-2d | Identificación del proponente – Persona natural | Sí | no | subsanable | Persona natural |
| B-1 | Propuesta económica | Sí | no | **descalifica** | Todos |
| C-1 | Formación y experiencia del consultor | Sí | sí – subsanable | **descalifica** | Todos |

**Puntaje por método:**

| Método | Estructura | Económico | Técnico | Detalle |
|---|---|---|---|---|
| Calidad | Criterios puntuados (suman 100) ponderados | 0 | 100 | Umbral técnico 70 / 100 |
| Calidad, Propuesta Técnica y Costo | Criterios puntuados (suman 100) ponderados | 30 | 70 | Umbral técnico 70 / 100 |

**Formularios de evaluación (Anexo 2):** Formulario V-1 – Evaluación Preliminar (Consultor Individual) · Formulario V-2 – Evaluación de Formación y Experiencia (C-1) · Formulario V-3 – Puntaje Total


## 2.6 Servicios de Supervisión Técnica

*Dirigida a empresas consultoras o a personas naturales según el carácter multidisciplinario.*

**Variantes:** Empresas consultoras (V-1a); Personas naturales – multidisciplinario (V-1b)

**Formularios verificados en V-1 (PRESENTÓ / NO PRESENTÓ):**

| Código | Formulario | Obligatorio | Firma | Omisión | Aplica a |
|---|---|---|---|---|---|
| A-1 | Presentación de Propuesta y Declaración Jurada | Sí | sí – **descalifica** | **descalifica** | Todos |
| A-2a | Identificación del proponente – Persona jurídica | Sí | no | subsanable | Persona jurídica (empresa) |
| A-2b | Identificación del proponente – Empresa unipersonal | Sí | no | subsanable | Empresa unipersonal |
| A-2c | Identificación del proponente – Asociación accidental | Sí | no | subsanable | Asociación accidental |
| A-3 | Experiencia general y específica | Sí | no | **descalifica** | Persona jurídica (empresa), Empresa unipersonal, Asociación accidental |
| A-4 | Experiencia del Gerente / Supervisor principal | Sí | sí – subsanable | **descalifica** | Todos |
| A-5 | Personal clave propuesto | Sí | sí – subsanable | **descalifica** | Persona jurídica (empresa), Empresa unipersonal, Asociación accidental |
| B-1 | Propuesta económica | Sí | no | **descalifica** | Todos |
| C-1 | Propuesta técnica | Sí | no | **descalifica** | Todos |
| C-2 | Condiciones adicionales | No | sí – subsanable | subsanable | Todos |

**Puntaje por método:**

| Método | Estructura | Económico | Técnico | Detalle |
|---|---|---|---|---|
| Calidad, Propuesta Técnica y Costo | Criterios puntuados (suman 100) ponderados | 30 | 70 | Umbral técnico 70 / 100 |
| Calidad | Criterios puntuados (suman 100) ponderados | 0 | 100 | Umbral técnico 70 / 100 |
| Presupuesto Fijo | Criterios puntuados (suman 100) ponderados | 0 | 100 | Umbral técnico 70 / 100 |
| Menor Costo | Umbral técnico + menor costo | — | ≥ 70 / 100 | Entre los que superan el umbral, el de menor costo |

**Formularios de evaluación (Anexo 2):** Formulario V-1a / V-1b – Evaluación Preliminar (Supervisión) · Formulario V-2 – Evaluación de la Propuesta Técnica · Formulario V-3 – Evaluación Económica y Puntaje Total


## 2.7 Adquisición de Productos Farmacéuticos – Medicamentos

*Adjudicación por ítems; priorización de producción nacional; margen BPM 10 % (factor 0,90).*

**Formularios verificados en V-1 (PRESENTÓ / NO PRESENTÓ):**

| Código | Formulario | Obligatorio | Firma | Omisión | Aplica a |
|---|---|---|---|---|---|
| A-1 | Presentación de Propuesta y Declaración Jurada | Sí | sí – **descalifica** | **descalifica** | Todos |
| A-2a | Identificación del proponente – Persona jurídica | Sí | no | subsanable | Persona jurídica (empresa) |
| A-2b | Identificación del proponente – Empresa unipersonal | Sí | no | subsanable | Empresa unipersonal |
| A-2c | Identificación del proponente – Asociación accidental | Sí | no | subsanable | Asociación accidental |
| RE | Reporte Electrónico de precios (RUPE/SICOES) | Sí | no | **descalifica** | Todos |
| C-1 | Especificaciones técnicas del medicamento ofertado | Sí | no | **descalifica** | Todos |
| C-2 | Condiciones adicionales | No | sí – subsanable | subsanable | Todos · solo Calidad, Propuesta Técnica y Costo |

**Documentos específicos de la modalidad:**

- **Registro Sanitario AGEMED vigente** – omisión **descalifica**; se verifica vigencia.
- **Certificado CONCAMYT-INLASA** – omisión **descalifica**.

**Puntaje por método:**

| Método | Estructura | Económico | Técnico | Detalle |
|---|---|---|---|---|
| Precio Evaluado Más Bajo | Menor precio ajustado + técnica CUMPLE/NO CUMPLE en cascada | — | — | Gana el menor precio evaluado que cumple todo |
| Calidad, Propuesta Técnica y Costo | CUMPLE + condiciones adicionales (C-2) | 30 | 35 (cumple) + ≤35 (C-2) | Total 100 |

**Formularios de evaluación (Anexo 2):** Formulario V-1 – Evaluación Preliminar (Medicamentos) · Formulario V-2 – Evaluación de Especificaciones Técnicas (Medicamentos) · Formulario V-3 – Condiciones Adicionales (C-2)


## 2.8 Contratación de Seguros

*Cuantía ANPE específica: mayor a Bs20.000 y hasta Bs60.000.*

**Cuantía:** mayor a Bs20,000 y hasta Bs60,000 (validación bloqueante al crear el proceso).

**Formularios verificados en V-1 (PRESENTÓ / NO PRESENTÓ):**

| Código | Formulario | Obligatorio | Firma | Omisión | Aplica a |
|---|---|---|---|---|---|
| A-1 | Presentación de Propuesta y Declaración Jurada | Sí | sí – **descalifica** | **descalifica** | Todos |
| A-2a | Identificación del proponente – Persona jurídica | Sí | no | subsanable | Persona jurídica (empresa) |
| B-1 | Tasas y Primas | Sí | no | **descalifica** | Todos |
| B-2 | Resumen de Primas | Sí | no | **descalifica** | Todos |
| C-1 | Propuesta técnica | Sí | no | **descalifica** | Todos |

**Documentos específicos de la modalidad:**

- **Certificado Único vigente emitido por la APS** – omisión **descalifica**; se verifica vigencia.

**Puntaje por método:**

| Método | Estructura | Económico | Técnico | Detalle |
|---|---|---|---|---|
| Precio Evaluado Más Bajo | Menor precio ajustado + técnica CUMPLE/NO CUMPLE en cascada | — | — | Gana el menor precio evaluado que cumple todo |
| Calidad, Propuesta Técnica y Costo | CUMPLE + condiciones adicionales (C-2) | 30 | 35 (cumple) + ≤35 (C-2) | Total 100 |

**Formularios de evaluación (Anexo 2):** Formulario V-1 – Evaluación Preliminar (Seguros) · Formulario V-2 – Evaluación de la Propuesta Técnica · Formulario V-3 – Evaluación Económica (Primas)


## 2.9 Adquisición o Arrendamiento de Bienes Inmuebles

*Método Precio Evaluado Más Bajo.*

**Variantes:** Adquisición; Arrendamiento

**Formularios verificados en V-1 (PRESENTÓ / NO PRESENTÓ):**

| Código | Formulario | Obligatorio | Firma | Omisión | Aplica a |
|---|---|---|---|---|---|
| A-1 | Presentación de Propuesta y Declaración Jurada | Sí | sí – **descalifica** | **descalifica** | Todos |
| A-2a | Identificación del proponente – Persona jurídica | Sí | no | subsanable | Persona jurídica (empresa) |
| A-2b | Identificación del proponente – Empresa unipersonal | Sí | no | subsanable | Empresa unipersonal |
| A-2c | Identificación del proponente – Asociación accidental | Sí | no | subsanable | Asociación accidental |
| A-2d | Identificación del proponente – Persona natural | Sí | no | subsanable | Persona natural |
| RE | Reporte Electrónico de precios (RUPE/SICOES) | Sí | no | **descalifica** | Todos |
| C-1 | Características del inmueble ofertado | Sí | no | **descalifica** | Todos |

**Documentos específicos de la modalidad:**

- **Testimonio de Derecho Propietario** – omisión **descalifica**.
- **Folio Real / Tarjeta Computarizada de Derechos Reales** – omisión **descalifica**; se verifica vigencia.
- **Poder del Representante Legal** – omisión subsanable; aplica a Persona jurídica (empresa), Asociación accidental.

**Puntaje por método:**

| Método | Estructura | Económico | Técnico | Detalle |
|---|---|---|---|---|
| Precio Evaluado Más Bajo | Menor precio ajustado + técnica CUMPLE/NO CUMPLE en cascada | — | — | Gana el menor precio evaluado que cumple todo |

**Formularios de evaluación (Anexo 2):** Formulario V-1 – Evaluación Preliminar (Inmuebles) · Formulario V-2 – Evaluación de Características del Inmueble · Formulario V-3 – Resumen


## 3. Reglas transversales del motor

### 3.1 Evaluación preliminar (CONTINÚA / DESCALIFICA)
| Causal | Efecto | Subsanable |
|---|---|---|
| Tipo de proponente no elegible para el modelo | DESCALIFICA | No |
| Formulario/documento obligatorio no presentado | Según catálogo | Según catálogo (vencido el plazo ⇒ descalifica) |
| Formulario sin firma (digital validada o escaneada) | Según catálogo (A-1: descalifica) | Según catálogo |
| Declaración Jurada A-1 incumplida | DESCALIFICA | No |
| Garantía de seriedad exigible (Precio Ref. > Bs200.000) no presentada / monto < % exigido / no vigente | DESCALIFICA | No |
| Borrones / tachaduras; dos o más alternativas; otros errores no subsanables | DESCALIFICA | No |
| Documento específico no vigente (Reg. Sanitario, APS, Folio Real) | DESCALIFICA | No |
| Decisión motivada de la Comisión (≥ 15 caracteres, queda en bitácora) | Sobrescribe | — |

### 3.2 Evaluación económica (por ítem/lote/total)
1. **Corrección aritmética:** total de línea = cantidad × precio unitario (**prevalece el precio unitario**).
2. **Numeral vs. literal:** el literal prevalece; diferencia > 2 % ⇒ DESCALIFICA (`error_num_lit`).
3. **Error aritmético:** |monto corregido − monto declarado| / declarado > 2 % ⇒ DESCALIFICA; ≤ 2 % ⇒ se corrige y se documenta.
4. **Precio > Precio Referencial** (unidad por unidad) ⇒ DESCALIFICA.
5. **Margen de preferencia:** factor del margen acreditado más favorable (no acumulativo). Precio ajustado = precio corregido × factor (solo para comparar). **Se adjudica por el monto ofertado/corregido.**

### 3.3 Evaluación técnica
- Cada requisito de EE.TT./TDR: CUMPLE / NO CUMPLE (obligatorio ⇒ NO CUMPLE descalifica). Mejoras superiores a lo requerido se registran como beneficiosas y cuentan como CUMPLE.
- Criterios con puntaje: se limitan a su máximo; en estructura *CUMPLE + C-2* se aplica el tope de 35 pts; en estructura *puntuada* se pondera al peso técnico y se aplica el umbral.
- Requisitos sin evaluar ⇒ estado PENDIENTE: bloquea la recomendación y el informe final.

### 3.4 Puntajes
- **PEMB:** orden ascendente por precio ajustado entre habilitados.
- **CPTC:** `PE = peso_económico × Pmin_ajustado / Pi_ajustado` (Pmin entre las propuestas habilitadas); `Total = PE + PT`. Desempate: mayor PT, luego menor precio; si persiste ⇒ se señala empate (sorteo).
- **Calidad / Presupuesto Fijo:** mayor puntaje técnico (sobre 100). **Menor Costo:** menor precio entre los que superan el umbral técnico.

### 3.5 Decisión
- **ADJUDICACIÓN** al primero del orden de prelación (monto ofertado y plazo).
- **DECLARATORIA DESIERTA** (Art. 27 D.S. N° 0181): (a) no se presentaron propuestas; (b) ninguna propuesta cumplió lo especificado en el DBC; (c) todos los precios superaron el Precio Referencial. Con adjudicación por ítems/lotes se decide unidad por unidad.
