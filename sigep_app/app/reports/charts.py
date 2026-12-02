"""Gráficos estadísticos de alta resolución (matplotlib, 200 dpi) para incrustar en Word y PDF."""
from __future__ import annotations

import textwrap
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt                      # noqa: E402
from matplotlib.ticker import FuncFormatter          # noqa: E402

from app.reports.indicadores import Indicadores      # noqa: E402
from app.utils.numfmt import fmt_bo                  # noqa: E402

C_VIG, C_DEV, C_PAG = "#2F5597", "#ED7D31", "#548235"
PALETA = ["#2F5597", "#ED7D31", "#548235", "#7F6000", "#7030A0", "#C00000", "#00808B", "#8C8C8C", "#B8860B", "#4F81BD"]
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.spines.top": False, "axes.spines.right": False})


def _millones(v, _pos=None):
    if abs(v) >= 1e6:
        return fmt_bo(v / 1e6, 1) + " M"
    if abs(v) >= 1e3:
        return fmt_bo(v / 1e3, 0) + " mil"
    return fmt_bo(v, 0)


def _short(txt: str, n: int = 34) -> str:
    txt = " ".join(str(txt).split())
    return txt if len(txt) <= n else txt[: n - 1] + "…"


def barras_categorias(ind: Indicadores, path: Path, top: int = 10) -> Path:
    df = ind.por_cat.head(top).iloc[::-1]
    labels = [f"{c}\n{_short(d, 30)}" for c, d in zip(df["cat_prg"], df["desc_cat_prg"])]
    fig, ax = plt.subplots(figsize=(10, 0.62 * len(df) + 2.0))
    h, y = 0.26, range(len(df))
    ax.barh([i + h for i in y], df["pres_vigente"], h, label="Presupuesto Vigente", color=C_VIG)
    ax.barh([i for i in y], df["devengado"], h, label="Devengado", color=C_DEV)
    ax.barh([i - h for i in y], df["pagado"], h, label="Pagado", color=C_PAG)
    ax.set_yticks(list(y)); ax.set_yticklabels(labels, fontsize=7.5)
    ax.xaxis.set_major_formatter(FuncFormatter(_millones))
    for i, (v, d) in enumerate(zip(df["pres_vigente"], df["pct_dev"])):
        ax.text(v, i + h, f"  {fmt_bo(d, 1)}% ejec.", va="center", fontsize=7, color="#333")
    ax.set_title(f"Presupuesto Vigente vs. Devengado vs. Pagado · {len(df)} categorías programáticas de mayor presupuesto (Bs)", fontsize=10, loc="left")
    ax.legend(loc="lower right", frameon=False)
    ax.grid(axis="x", alpha=.25)
    fig.tight_layout(); fig.savefig(path, dpi=200); plt.close(fig)
    return path


def torta_fuentes(ind: Indicadores, path: Path, medida: str = "devengado") -> Path:
    df = ind.por_fuente[ind.por_fuente[medida] > 0].sort_values(medida, ascending=False)
    if len(df) > 7:
        otros = df.iloc[6:][medida].sum()
        vals = df.iloc[:6][medida].tolist() + [otros]
        labs = df.iloc[:6]["nombre"].tolist() + ["Otras fuentes"]
    else:
        vals, labs = df[medida].tolist(), df["nombre"].tolist()
    fig, ax = plt.subplots(figsize=(7.5, 5.2))
    tot = sum(vals) or 1
    wedges, _ = ax.pie(vals, colors=PALETA[: len(vals)], startangle=90, counterclock=False, wedgeprops=dict(width=0.55, edgecolor="white"))
    ax.legend(wedges, [f"{_short(l, 38)} · {fmt_bo(100 * v / tot, 1)}% · Bs {fmt_bo(v, 0)}" for l, v in zip(labs, vals)],
              loc="center left", bbox_to_anchor=(1.0, 0.5), frameon=False, fontsize=8)
    ax.text(0, 0, f"Bs {_millones(tot)}", ha="center", va="center", fontsize=12, fontweight="bold")
    ax.set_title(f"Distribución del {medida.capitalize()} por Fuente de Financiamiento", fontsize=10, loc="left")
    fig.tight_layout(); fig.savefig(path, dpi=200, bbox_inches="tight"); plt.close(fig)
    return path


def barras_grupos(ind: Indicadores, path: Path) -> Path:
    df = ind.por_grupo[ind.por_grupo["pres_vigente"] != 0]
    fig, ax = plt.subplots(figsize=(10, 4.6))
    n = len(df); w = 0.26
    xs = range(n)
    ax.bar([x - w for x in xs], df["pres_vigente"], w, label="Presupuesto Vigente", color=C_VIG)
    ax.bar(list(xs), df["devengado"], w, label="Devengado", color=C_DEV)
    ax.bar([x + w for x in xs], df["pagado"], w, label="Pagado", color=C_PAG)
    ax.set_xticks(list(xs)); ax.set_xticklabels([f"{g}0000\n" + "\n".join(textwrap.wrap(nm, 16)[:3]) for g, nm in zip(df["grupo_gasto"], df["nombre"])], fontsize=7)
    ax.yaxis.set_major_formatter(FuncFormatter(_millones))
    for x, p in zip(xs, df["pct_dev"]):
        ax.text(x, df["pres_vigente"].max() * 0.02, f"{fmt_bo(p, 1)}%", ha="center", fontsize=7, color="white", fontweight="bold")
    ax.set_title("Ejecución por Grupo de Gasto (Bs) — % = Devengado / Vigente", fontsize=10, loc="left")
    ax.legend(frameon=False); ax.grid(axis="y", alpha=.25)
    fig.tight_layout(); fig.savefig(path, dpi=200); plt.close(fig)
    return path


def generar_todos(ind: Indicadores, carpeta: Path) -> dict[str, Path]:
    carpeta.mkdir(parents=True, exist_ok=True)
    return {"cat": barras_categorias(ind, carpeta / "g_categorias.png"),
            "fuente": torta_fuentes(ind, carpeta / "g_fuentes.png"),
            "grupo": barras_grupos(ind, carpeta / "g_grupos.png")}
