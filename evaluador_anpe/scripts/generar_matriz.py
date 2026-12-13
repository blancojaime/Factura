"""Genera docs/MATRIZ_REGLAS.md a partir del catálogo (única fuente de verdad). Uso: python scripts/generar_matriz.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from anpe.rules import catalogo as C  # noqa: E402

L = []
w = L.append
w("# Matriz de reglas de negocio – 9 modelos de DBC ANPE (D.S. N° 0181 – NB-SABS)\n")
w("> Generada automáticamente desde `anpe/rules/catalogo.py` (`python scripts/generar_matriz.py`). Es la **misma** configuración que ejecuta el motor.\n")
w("> **Parámetros a confirmar contra el DBC vigente de cada proceso:** denominación y alcance de formularios (p. ej. sufijos A-2a/b/c/d, B-3), "
  "factores de preferencia marcados *provisional*, umbral técnico de consultoría (70/100) y qué omisiones son subsanables. Todos son editables por proceso en la aplicación.\n")

w("## 1. Resumen comparativo\n")
w("| N° | Modelo | Proponentes elegibles | Métodos | Adjudicación | Garantía seriedad (> Bs200.000) | Márgenes de preferencia |")
w("|---|---|---|---|---|---|---|")
for m in sorted(C.MODELOS.values(), key=lambda m: m.id):
    pts = ", ".join(C.TIPOS_PROPONENTE[t] for t in m.proponentes)
    mets = "; ".join(C.METODOS[x] for x in m.metodos)
    fa = ", ".join(C.FORMAS_ADJ[x].replace("Por el ", "").replace("Por ", "") for x in m.formas_adj)
    gar = f"{float(m.garantia_pct) * 100:g} %" if m.garantia_pct else "No"
    mar = "; ".join(f"{C.MARGENES[k].nombre} (×{C.MARGENES[k].factor}{'' if C.MARGENES[k].verificado else ' *provisional*'})" for k in m.margenes) or "—"
    w(f"| {m.id} | **{m.nombre}** | {pts} | {mets} | {fa} | {gar} | {mar} |")

for m in sorted(C.MODELOS.values(), key=lambda m: m.id):
    w(f"\n## 2.{m.id} {m.nombre}\n")
    if m.notas:
        w(f"*{m.notas}*\n")
    if m.variantes:
        w("**Variantes:** " + "; ".join(v[1] for v in m.variantes) + "\n")
    if m.cuantia_min is not None:
        w(f"**Cuantía:** mayor a Bs{m.cuantia_min:,.0f} y hasta Bs{m.cuantia_max:,.0f} (validación bloqueante al crear el proceso).\n")
    w("**Formularios verificados en V-1 (PRESENTÓ / NO PRESENTÓ):**\n")
    w("| Código | Formulario | Obligatorio | Firma | Omisión | Aplica a |")
    w("|---|---|---|---|---|---|")
    for f in m.formularios:
        ap = ", ".join(C.TIPOS_PROPONENTE[t] for t in f.aplica) if f.aplica else "Todos"
        if f.metodos:
            ap += f" · solo {', '.join(C.METODOS[x] for x in f.metodos)}"
        omi = "subsanable" if f.subsanable else "**descalifica**"
        fir = ("sí – " + ("subsanable" if f.firma_subsanable else "**descalifica**")) if f.firma else "no"
        w(f"| {f.codigo} | {f.nombre} | {'Sí' if f.obligatorio else 'No'} | {fir} | {omi} | {ap} |")
    if m.docs_especificos:
        w("\n**Documentos específicos de la modalidad:**\n")
        for d in m.docs_especificos:
            w(f"- **{d.nombre}** – omisión {'subsanable' if d.subsanable else '**descalifica**'}{'; se verifica vigencia' if d.vigencia else ''}"
              f"{'; aplica a ' + ', '.join(C.TIPOS_PROPONENTE[t] for t in d.aplica) if d.aplica else ''}.")
    w("\n**Puntaje por método:**\n")
    w("| Método | Estructura | Económico | Técnico | Detalle |")
    w("|---|---|---|---|---|")
    for me in m.metodos:
        p = C.ponderacion_de(m, me)
        if me == C.PEMB:
            w(f"| {C.METODOS[me]} | Menor precio ajustado + técnica CUMPLE/NO CUMPLE en cascada | — | — | Gana el menor precio evaluado que cumple todo |")
        elif me == C.MC:
            w(f"| {C.METODOS[me]} | Umbral técnico + menor costo | — | ≥ {p.umbral_tecnico} / 100 | Entre los que superan el umbral, el de menor costo |")
        elif p.estructura == C.EST_CUMPLE_ADIC:
            w(f"| {C.METODOS[me]} | CUMPLE + condiciones adicionales (C-2) | {p.peso_economico} | {p.pts_cumple} (cumple) + ≤{p.pts_adicionales_max} (C-2) | Total 100 |")
        else:
            w(f"| {C.METODOS[me]} | Criterios puntuados (suman 100) ponderados | {p.peso_economico} | {p.peso_tecnico} | Umbral técnico {p.umbral_tecnico} / 100 |")
    w(f"\n**Formularios de evaluación (Anexo 2):** {m.form_v1} · {m.form_v2} · {m.form_v3}\n")

w("""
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
""")
out = Path(__file__).resolve().parents[1] / "docs" / "MATRIZ_REGLAS.md"
out.write_text("\n".join(L), encoding="utf-8")
print("escrito", out)
