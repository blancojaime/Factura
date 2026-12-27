"""Migración / restauración de la base de datos del SIIM antiguo (Visual FoxPro: archivos SAT*.DBF) hacia SIIM 2026.

Entrada: un .ZIP (incluso anidado) o una carpeta con SATNOMBR.DBF, SATINMUS.DBF, etc.
Migra: municipio y parámetros, zonas y barrios, cotizaciones dólar/UFV, tablas base de impuestos y patentes, fechas de vencimiento,
padrón (contribuyentes, inmuebles, vehículos, actividades), clasificador de recursos y subniveles, FUC con su detalle, liquidaciones y
pagos históricos de IPBI/IPVA/PAF y usuarios (desactivados, con clave nueva obligatoria).
No migra (se informa): rectificatorias, planes de pago, bitácora antigua (SATTROL), contraseñas.
Los códigos numéricos del sistema antiguo se traducen según el Manual del SIIM; los supuestos se listan en el informe.
"""
import json
import secrets
import shutil
import tempfile
import zipfile
from datetime import date, datetime
from pathlib import Path

from ..core import security
from ..core.dbf import DbfFile
from ..core.seed import _seed_historico
from .base import Ctx, ServiceError

TIPO_DOC = {1: "CI", 2: "RUN", 3: "NIT", 4: "PASAPORTE", 5: "CEDULA_EXTRANJERA"}
TIPO_VIA = {1: "CALLE", 2: "PLAZA", 3: "AVENIDA", 4: "PASAJE"}
TP_INMU = {1: "CASA", 2: "TERRENO", 3: "DEPARTAMENTO", 4: "RURAL"}
MATERIAL = {1: "ASFALTO", 2: "ADOQUIN", 3: "CEMENTO", 4: "LOSETA", 5: "PIEDRA", 6: "RIPIO", 7: "TIERRA", 8: "LADRILLO"}
INCLINACION = {1: "PLANO", 2: "INCLINADO", 3: "MUY INCLINADO"}
CALIDAD = {1: "LUJO", 2: "MUY BUENA", 3: "BUENA", 4: "ECONOMICA", 5: "INTERES SOCIAL", 6: "MARGINAL"}
TP_VEHI = {1: "AUTOMOVIL", 2: "JEEP", 3: "VAGONETA", 4: "CAMIONETA", 5: "FURGONETA", 6: "CAMION", 7: "TRACTOCAMION", 8: "MICROBUS", 9: "BUS", 10: "MOTOCICLETA", 11: "MOTONETA"}
PROCEDENCIA = {1: "LATINOAMERICA", 2: "JAPON", 3: "USA", 4: "EUROPA_OCC", 5: "MEXICO", 6: "EUROPA_OR", 7: "COREA_ASIA", 8: "LATINOAMERICA"}
USO = {1: "PARTICULAR", 2: "PUBLICO", 3: "COMERCIAL"}
CHASIS = {1: "TORPEDO", 2: "CABINADO"}
CARROC = {1: "ESTACAS", 2: "MICRO", 3: "BUS", 4: "OTROS"}
ROL_NIVEL = {1: "SUPERVISOR", 2: "SUPERVISOR", 3: "LIQUIDADOR", 4: "LIQUIDADOR", 5: "CAJERO"}
SUPUESTOS = [
    "Persona: 1=Natural, 2=Jurídica, 3=Sucesión indivisa. Documento: 1=CI, 2=RUN, 3=RUC/NIT, 4=Pasaporte, 5=Cédula extranjera (Manual SIIM 98).",
    "Tipo de vía: 1=Calle, 2=Plaza, 3=Avenida, 4=Pasaje (orden del Manual SIIM 98).",
    "Inmueble: 1=Casa, 2=Terreno, 3=Departamento, 4=Propiedad rural. Material de vía 1..8 = Asfalto, Adoquín, Cemento, Loseta, Piedra, Ripio, Tierra, Ladrillo.",
    "Calidad de construcción 1..6 = Lujo, Muy buena, Buena, Económica, Interés social, Marginal.",
    "Vehículos: el tipo (1..11) y la procedencia (1..8) se tradujeron por el orden de las tablas del SIIM 98; revise una muestra. Se conserva el código original en la columna 'legacy'.",
    "Expedición del documento: sólo se tradujo el código 4 (= LP, el más frecuente); los demás códigos se conservaron como número.",
    "Estado de inmueble 1=activo; 0 y 2 = inactivo. Estado de contribuyente 1=activo, 0=incompleto.",
    "Liquidaciones: total pagado = campo MONTO; descuento = D10 + DESCONT; sanciones = SAN_ADM + MUL_MORA + POR_FORM (reposición de formulario).",
    "Tasa de interés: se importó el valor INT_BANC / 100 como 'r' (verifique que sea la tasa vigente + 3 puntos, Art. 47 Ley 2492).",
    "Las exenciones del sistema antiguo se migran como 'OTRO'; el código original queda en 'legacy'.",
]
NO_MIGRADO = ["Rectificatorias (SATREC*)", "Planes de pago (SATPLAN)", "Bitácora antigua (SATTROL)", "Contraseñas de usuarios (se crean cuentas desactivadas con clave nueva obligatoria)",
              "Tabla zona‑superficie de patentes (SATPORCE: no hay rangos definidos en la base antigua)"]


class Fila(dict):
    """Registro tolerante: un campo que no existe en esa versión del SIIM antiguo se lee como None."""
    def __missing__(self, k):
        return None


def _buscar(raiz: Path, nombre):
    nombre = nombre.lower()
    for p in raiz.rglob("*"):
        if p.is_file() and p.name.lower() == nombre:
            return p
    return None


def preparar_origen(origen, tmp: Path) -> Path:
    """Devuelve la carpeta que contiene SATNOMBR.DBF (extrae ZIP, incluso anidados)."""
    origen = Path(origen)
    if origen.is_dir():
        raiz = origen
    else:
        if not zipfile.is_zipfile(origen):
            raise ServiceError("Seleccione un archivo .ZIP o la carpeta DATA del SIIM antiguo.")
        raiz = tmp / "x"
        raiz.mkdir()
        with zipfile.ZipFile(origen) as z:
            z.extractall(raiz)
    for _ in range(4):
        if _buscar(raiz, "SATNOMBR.DBF"):
            break
        zs = [p for p in raiz.rglob("*") if p.is_file() and p.suffix.lower() == ".zip"]
        if not zs:
            break
        for z in zs:
            d = z.parent / (z.stem + "_x")
            if not d.exists():
                d.mkdir()
                with zipfile.ZipFile(z) as zz:
                    zz.extractall(d)
    f = _buscar(raiz, "SATNOMBR.DBF")
    if not f:
        raise ServiceError("No se encontró SATNOMBR.DBF: la carpeta o el ZIP no es una base de datos del SIIM antiguo.")
    return f.parent


class _Migrador:
    def __init__(self, ctx: Ctx, carpeta: Path, progreso=None, simular=False):
        self.ctx, self.db, self.dir, self.simular = ctx, ctx.db, carpeta, simular
        self.progreso = progreso or (lambda *a: None)
        self.res, self.avisos = {}, []

    def tabla(self, nombre):
        p = _buscar(self.dir, nombre + ".DBF")
        return DbfFile(p) if p else None

    def filas(self, nombre):
        t = self.tabla(nombre)
        return (Fila(r) for r in t) if t else []

    def contar(self, nombre):
        t = self.tabla(nombre)
        return len(t) if t else 0

    def paso(self, txt, frac):
        self.progreso(txt, frac)

    def ok(self, k, n):
        self.res[k] = self.res.get(k, 0) + n

    # --------------------------------------------------------------------------- pasos
    def run(self):
        db = self.db
        if self.simular:
            for t in ("SATNOMBR", "SATINMUS", "SATVEHIS", "SATACTIS", "SATLIQIN", "SATLIQVE", "SATLIQAC", "SATCABE", "SATMOV", "SATFECHA", "SATUSRID", "SATRECUR", "SATAUX"):
                self.res[t] = self.contar(t)
            g = self.tabla("SATGLOBA")
            for r in (g or []):
                self.res["municipio"] = r.get("NOM_HAM")
            return
        with db.tx():
            self._catalogos(); self._tablas_base(); self._padron(); self._recursos(); self._liquidaciones(); self._fuc(); self._usuarios()
            self.ctx.log("MIGRACION_SIIM98", None, None, self.res)

    def _catalogos(self):
        db = self.db
        self.paso("Parámetros del municipio", 0.01)
        for r in self.filas("SATGLOBA"):
            db.set_param("municipio", "GOBIERNO AUTÓNOMO MUNICIPAL DE " + str(r["NOM_HAM"] or "").upper())
            db.set_param("codigo_ine", r["COD_HAM"] or "")
            hoy = date.today().year
            if r["DEL"]:
                db.set_param("gestion_desde", int(r["DEL"]))
            if r["AL"]:
                db.set_param("gestion_hasta", min(int(r["AL"]), hoy))
            if r["POR_FORM"]:
                db.set_param("reposicion_formulario", r["POR_FORM"])
            if r["INT_BANC"]:
                db.execute("INSERT OR REPLACE INTO tasas_interes VALUES(?,?)", ("2001-01-01", float(r["INT_BANC"]) / 100))
                db.set_param("tasa_interes", float(r["INT_BANC"]) / 100)
            db.set_param("migrado_siim98", datetime.now().isoformat(timespec="seconds"))
            self.res["municipio"] = r["NOM_HAM"]
            break
        # base limpia: se descartan las tablas de ejemplo/capacitación para que reflejen exactamente el sistema antiguo
        for t in ("zonas", "barrios", "cotizaciones", "tasas_interes", "fechas_venc", "tb_param", "tb_material_via", "tb_calidad_const", "tb_const_zona", "tb_deprec_inm", "tb_escala_inm", "tb_veh_valor",
                  "tb_veh_cilindrada", "tb_moto_valor", "tb_veh_deprec", "tb_veh_escala", "tb_veh_correccion", "tb_act_tope", "tb_act_pua", "tb_act_zona_sup", "tb_act_consumo", "tb_publicidad"):
            db.execute(f"DELETE FROM {t}")
        if r_tasa := db.param("tasa_interes"):
            db.execute("INSERT OR REPLACE INTO tasas_interes VALUES('2001-01-01',?)", (float(r_tasa),))
        z = [(r["ZONA"], r["DESCRIP"] or r["ZONA"]) for r in self.filas("SATZONAS") if r["ZONA"]]
        db.executemany("INSERT OR REPLACE INTO zonas VALUES(?,?)", z); self.ok("zonas", len(z))
        b = [(r["BARRIO"], r["DESCRIP"] or r["BARRIO"], None) for r in self.filas("SATBARRI") if r["BARRIO"]]
        db.executemany("INSERT OR REPLACE INTO barrios VALUES(?,?,?)", b); self.ok("barrios", len(b))
        self.paso("Cotizaciones del dólar y UFV", 0.04)
        cot = [(r["FECHA"], "FERIADO" if r["TIPODIA"] == "F" else "HABIL", float(r["COTI"] or 0), float(r["UFV"] or 0)) for r in self.filas("SATFECHA") if r["FECHA"]]
        db.executemany("INSERT OR REPLACE INTO cotizaciones VALUES(?,?,?,?)", cot); self.ok("cotizaciones", len(cot))
        # actividades
        tipos, cats = {}, []
        for r in self.filas("SATCODAC"):
            a, c = r["ACTIVIDAD"], r["CATEGORIA"] or 0
            if a is None:
                continue
            if c == 0:
                tipos[a] = r["DESCRIP"] or f"Actividad {a}"
            else:
                tipos.setdefault(a, f"Actividad {a}")
                cats.append((f"{a:02d}", f"{c:02d}", r["DESCRIP"] or ""))
        if tipos:
            db.execute("DELETE FROM act_categorias"); db.execute("DELETE FROM act_tipos")
            db.executemany("INSERT OR REPLACE INTO act_tipos VALUES(?,?)", [(f"{a:02d}", d) for a, d in tipos.items()])
            db.executemany("INSERT OR REPLACE INTO act_categorias VALUES(?,?,?)", cats)
            self.ok("actividades_tipos", len(tipos)); self.ok("actividades_categorias", len(cats))
        for r in self.filas("SATCIIU"):
            db.execute("INSERT OR REPLACE INTO ciiu VALUES(?,?,?)", (r["CIIU"], r["DESCRIP"] or "", 1 if r["TIPO"] == "S" else 0))

    def _grupos(self, nombre):
        g = {}
        for r in self.filas(nombre):
            if r.get("GESTION") is None or any(v is None for k, v in r.items() if k not in ("ZONA",) and not isinstance(v, (bool,))):
                continue
            g.setdefault(int(r["GESTION"]), []).append(r)
        return g

    def _tablas_base(self):
        db = self.db
        self.paso("Tablas base de impuestos y patentes", 0.08)
        hist = {}
        for g, rs in self._grupos("SAT_D_VE").items():
            hist.setdefault(g, {})["veh_deprec"] = [[i, float(r["FACTOR"])] for i, r in enumerate(rs)]
        for g, rs in self._grupos("SAT_P_VE").items():
            t = [[i + 1, float(r["EXCEDENTE"]) or 1.0, None, float(r["CUOTAFIJA"]), float(r["MASPORCENT"]), float(r["EXCEDENTE"])] for i, r in enumerate(rs)]
            for i in range(len(t) - 1):
                t[i][2] = t[i + 1][1] - 1
            hist.setdefault(g, {})["veh_escala"] = t
        for g, rs in self._grupos("SAT_CIPR").items():
            hist.setdefault(g, {})["veh_valor"] = [[50 + i, {"MEXICO": float(r["MEXICO"]), "JAPON": float(r["ASIA"]), "USA": float(r["USA"]), "EUROPA_OCC": float(r["EUROPAOCC"]), "EUROPA_OR": float(r["EUROPAORI"]),
                                                          "LATINOAMERICA": float(r["LATINOAM"]), "COREA_ASIA": float(r["COREA"])}] for i, r in enumerate(rs)]
        for g, rs in self._grupos("SAT_MOTO").items():
            hist.setdefault(g, {})["moto_valor"] = [[50 + i, float(r["BOLIVIANOS"])] for i, r in enumerate(rs)]
        chas = self._grupos("SAT_CHAS")
        for g, rs in self._grupos("SAT_CARR").items():
            ch = chas.get(g, [])
            hist.setdefault(g, {})["veh_correccion"] = [[i + 1, float(r["ESTACAS"]), float(r["MICROS"]), float(r["BUSES"]), float(r["OTROS"]),
                                                          float(ch[i]["TORPEDO"]) if i < len(ch) else 0, float(ch[i]["CABINADO"]) if i < len(ch) else 0] for i, r in enumerate(rs)]
        for g, d in hist.items():
            _seed_historico(db, g, d)
        self.ok("tablas_vehiculos_gestiones", len(hist))
        # inmuebles: material en vías, construcción por zona (unifamiliar), horizontal, depreciación, escala
        n = 0
        for r in self.filas("SAT_M_VI"):
            if r["GESTION"] is None or not r["ZONA"]:
                continue
            for k, nm in enumerate(MATERIAL.values(), 1):
                v = r.get(nm)
                if v:
                    db.execute("INSERT OR REPLACE INTO tb_material_via VALUES(?,?,?,?)", (int(r["GESTION"]), r["ZONA"], nm, float(v))); n += 1
        self.ok("material_vias", n)
        n = 0
        cal = [("LUJOSO", "LUJO"), ("MUY_BUENO", "MUY BUENA"), ("BUENO", "BUENA"), ("ECONOMICO", "ECONOMICA"), ("MUY_ECONO", "INTERES SOCIAL"), ("MARGINAL", "MARGINAL")]
        for r in self.filas("SAT_UNIF"):
            if r["GESTION"] is None or not r["ZONA"]:
                continue
            for src, dst in cal:
                if r.get(src):
                    db.execute("INSERT OR REPLACE INTO tb_const_zona VALUES(?,?,?,?)", (int(r["GESTION"]), r["ZONA"], dst, float(r[src]))); n += 1
        self.ok("construccion_por_zona", n)
        for r in self.filas("SAT_HORI"):
            if r["GESTION"] is None:
                continue
            for src, dst in (("LUJOSO", "LUJO"), ("MUY_BUENO", "MUY BUENA"), ("BUENO", "BUENA"), ("ECONOMICO", "ECONOMICA")):
                if r.get(src):
                    db.execute("INSERT OR REPLACE INTO tb_calidad_const VALUES(?,?,?,?)", (int(r["GESTION"]), "DEPARTAMENTO", dst, float(r[src])))
        dep = self._grupos("SAT_D_IN")
        for g, rs in dep.items():
            for i, r in enumerate(rs):
                db.execute("INSERT OR REPLACE INTO tb_deprec_inm VALUES(?,?,?,?)", (g, i, i, float(r["FACTOR"])))
        self.ok("depreciacion_inmuebles_gestiones", len(dep))
        for g, rs in self._grupos("SAT_P_IN").items():
            t, ult = [], None
            for r in rs:
                ex = float(r["EXCEDENTE"] or 0)
                if ult is not None and ex == ult:
                    continue
                t.append([float(r["CUOTAFIJA"]), float(r["MASPORCENT"]), ex]); ult = ex
            for i, (c, p, e) in enumerate(t, 1):
                desde = e if e else 1.0
                hasta = (t[i][2] - 1) if i < len(t) else 1e12
                db.execute("INSERT OR REPLACE INTO tb_escala_inm VALUES(?,?,?,?,?,?,?)", (g, i, desde, hasta, c, p, e))
        # patentes
        n = 0
        for r in self.filas("SATTOPES"):
            if r["GESTION"] is None or r["ACTIVIDAD"] is None:
                continue
            db.execute("INSERT OR REPLACE INTO tb_act_tope VALUES(?,?,?,?,?)", (int(r["GESTION"]), f"{int(r['ACTIVIDAD']):02d}", f"{int(r['CATEGORIA'] or 0):02d}", float(r["TOPE_MAX"] or 0), 0.0)); n += 1
        self.ok("topes_patentes", n)
        for r in self.filas("SAT_ACEP"):
            if r["GESTION"] and r["ZONA"] and r["PUA"]:
                db.execute("INSERT OR REPLACE INTO tb_act_pua VALUES(?,?,?)", (int(r["GESTION"]), r["ZONA"], float(r["PUA"])))
        for rubro, tab in (("IPBI", "SATVENIN"), ("IPVA", "SATVENVE"), ("PAF", "SATVENAC")):
            for r in self.filas(tab):
                if r["GESTION"] and r["FECHAC"]:
                    db.execute("INSERT OR REPLACE INTO fechas_venc VALUES(?,?,?,?,?,?)", (rubro, int(r["GESTION"]), r["FECHAC"], r["FECHAP1"], r["FECHAP2"], r["FECHAP3"]))

    def _padron(self):
        db = self.db
        self.paso("Padrón: contribuyentes", 0.15)
        legacy = lambda **k: json.dumps({a: b for a, b in k.items() if b not in (None, "", 0)}, ensure_ascii=False)
        c = []
        for r in self.filas("SATNOMBR"):
            try:
                pmc = int(r["ID"])
            except (TypeError, ValueError):
                continue
            exp = r["EXPEDIDO"]
            c.append((pmc, {1: "N", 2: "J", 3: "S"}.get(r["PERSONA"], "N"), TIPO_DOC.get(r["TIPODOCUM"]), r["DOCUMENTO"], "LP" if exp == 4 else (str(exp) if exp else None), r["PATERNO"], r["MATERNO"], r["NOMBRE"],
                      r["RUC"], r["RAZON_SOC"], r["ZONA"], r["BARRIO"], TIPO_VIA.get(r["TIPOCALLE"], "CALLE" if r["TIPOCALLE"] else None), r["NOMBRECALL"], r["NUMCASA"], r["BLOQUE"], r["PISO"], r["NUMDPTO"], r["TELEFONO"],
                      r["MEDIDOR"], r["CASILLA"], r["DESCRIP"], r["FECHA_NAC"], "ACTIVO" if r["ESTADO"] == 1 else "INCOMPLETO", r["FEC_REG"], r["USUARIO"], legacy(expedido=exp, cod_ham=r["COD_HAM"], gam=r["GAM"])))
        db.executemany("""INSERT OR REPLACE INTO contribuyentes(pmc,persona,tipo_doc,nro_doc,expedido,paterno,materno,nombre,nit,razon_social,zona,barrio,tipo_via,calle,numero,bloque,piso,dpto,telefono,medidor,casilla,
                          observaciones,fecha_nacimiento,estado,fecha_registro,usuario,legacy) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""", c)
        self.ok("contribuyentes", len(c))
        pmcs = {x[0] for x in c}
        self.paso("Padrón: inmuebles", 0.25)
        rows = []
        for r in self.filas("SATINMUS"):
            try:
                pmc = int(r["ID"])
            except (TypeError, ValueError):
                continue
            if pmc not in pmcs:
                continue
            tp = TP_INMU.get(r["TP_INMU"], "TERRENO")
            rural = tp == "RURAL"
            sup = (r["SUP_HA"] or 0) * 10000 if rural else (r["SUPERFICIE"] or 0)
            valor = (r["SUP_HA"] or 0) * (r["VALOR_HA"] or 0) if rural else 0
            rows.append((pmc, tp, r["ZONA"], r["BARRIO"], TIPO_VIA.get(r["TIPOCALLE"]), r["NOMBRECALL"], r["NUMCASA"], r["CATASTRAL"], r["CENSAL"], MATERIAL.get(r["MAT_VIAS"]), sup,
                         INCLINACION.get(r["INCLINAC"], "PLANO"), int(r["LUZ"] or 0), int(r["AGUA"] or 0), int(r["TELEFONO"] or 0), int(r["ALCANTARI"] or 0), CALIDAD.get(r["CALIDAD"]), r["SUP_CONST"] or 0, r["ANT_CONST"] or None,
                         valor, "OTRO" if r["EXENTO"] else "NINGUNO", r["DDRR"], "ACTIVO" if r["ESTADO"] == 1 else "INACTIVO", f'{r["ID"]}/{r["ID_INMU"]}', legacy(tp_inmu=r["TP_INMU"], exento=r["EXENTO"], estado=r["ESTADO"], resolucion=r["RESOLUCION"]), r["USUARIO"]))
        db.executemany("""INSERT INTO inmuebles(pmc,tipo,zona,barrio,tipo_via,calle,numero,cod_catastral,cod_censal,material_via,superficie,inclinacion,luz,agua,telefono,alcantarillado,calidad,sup_construida,anio_construccion,
                          valor_declarado,exento,nro_ddrr,estado,legacy_key,legacy,usuario,otras_construcciones) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,0)""",
                       [x[:19] + (x[19],) + x[20:] for x in rows] if False else rows)
        self.ok("inmuebles", len(rows))
        self.paso("Padrón: vehículos y actividades", 0.35)
        v = []
        for r in self.filas("SATVEHIS"):
            try:
                pmc = int(r["ID"])
            except (TypeError, ValueError):
                continue
            if pmc not in pmcs or not r["PLACA"]:
                continue
            v.append((pmc, str(r["PLACA"]).strip().strip(".").upper() or "S/P", r["PTA"], TP_VEHI.get(r["TP_VEHI"], "AUTOMOVIL"), r["MARCA"], r["MODELO"], PROCEDENCIA.get(r["PROCEDEN"], "LATINOAMERICA"), r["PAIS"], r["ANO"], r["FECH_IMPOR"],
                      USO.get(r["PUBLICO"], "PARTICULAR"), "OTRO" if r["EXENTO"] else "NINGUNO", r["CILINDRADA"] or 0, r["CAPACIDAD"] or 0, int(r["TRACCION"] or 0), int(r["TURBO"] or 0), r["PUERTAS"] or 4, CHASIS.get(r["CHASIS"]),
                      CARROC.get(r["CARROCERIA"]), r["PLAZAS"] or 0, r["REVALOR"] or 0, "ACTIVO" if r["ESTADO"] == 1 else "INACTIVO", legacy(tp_vehi=r["TP_VEHI"], proceden=r["PROCEDEN"], marca=r["MARCA"], modelo=r["MODELO"], id=r["ID"]), r["USUARIO"]))
        db.executemany("""INSERT INTO vehiculos(pmc,placa,pta,tipo,marca,modelo,procedencia,pais,anio_fab,anio_imp,uso,exento,cilindrada,toneladas,doble_traccion,turbo,puertas,chasis,carroceria,plazas,revalorizacion,estado,legacy,usuario)
                          VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""", v)
        self.ok("vehiculos", len(v))
        a = []
        for r in self.filas("SATACTIS"):
            try:
                pmc = int(r["ID"])
            except (TypeError, ValueError):
                continue
            if pmc not in pmcs or r["ACTIVIDAD"] is None:
                continue
            a.append((pmc, f"{int(r['ACTIVIDAD']):02d}", f"{int(r['CATEGORIA'] or 0):02d}", r["NOMB_ACTIV"], r["RUC"], r["FECHA_INI"] or "2000-01-01", r["SUP_NEG"] or 0, r["CONSU_ELEC"] or 0, r["ZONA"], r["BARRIO"],
                      TIPO_VIA.get(r["TIPOCALLE"]), r["NOMBRECALL"], r["NUMCASA"], r["TELEFONO"], "ACTIVO" if r["ESTADO"] == 1 else "INACTIVO", f'{r["ID"]}/{r["ID_ACTI"]}', legacy(exento=r["EXENTO"]), r["USUARIO"]))
        db.executemany("""INSERT INTO actividades(pmc,act,cat,nombre_comercial,nit,fecha_inicio,superficie,consumo_elect,zona,barrio,tipo_via,calle,numero,telefono,estado,legacy_key,legacy,usuario)
                          VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""", [(x[0], x[1], x[2], x[3], x[4], x[5], x[6], x[7], x[8], x[9], x[10], x[11], x[12], x[13], x[14], x[15], x[16], x[17]) for x in a])
        self.ok("actividades", len(a))

    def _recursos(self):
        db = self.db
        self.paso("Clasificador de recursos y subniveles", 0.45)
        rub = []
        for r in self.filas("SATRECUR"):
            if r["RECURSO"]:
                rub.append((str(r["RECURSO"]), r["DES"] or r["RECURSO"], r["TIPO"] or "S", int(r["AUX"] or 0)))
        db.executemany("INSERT OR REPLACE INTO rubros(codigo,descripcion,tipo,permite_subniveles) VALUES(?,?,?,?)", rub); self.ok("rubros", len(rub))
        have = {r[0] for r in db.all("SELECT codigo FROM rubros")}
        sub = []
        for r in self.filas("SATAUX"):
            if not r["AUX"] or not r["RECURSO"]:
                continue
            if str(r["RECURSO"]) not in have:
                db.execute("INSERT OR IGNORE INTO rubros(codigo,descripcion,tipo,permite_subniveles) VALUES(?,?,?,1)", (str(r["RECURSO"]), str(r["RECURSO"]), "S")); have.add(str(r["RECURSO"]))
            padre = r["PADREA"] if r["PADREA"] and r["PADREA"] != r["AUX"] else None
            sub.append((r["AUX"], str(r["RECURSO"]), padre, r["RAZON"] or r["AUX"], "AGREGACION" if r["TIPO"] == 3 else "ENTRADA", "EVENTUAL", r["COSTO"] or 0, r["PORCENTAJE"] or 0, r["DOCUMENTO"], r["FECHA"]))
        db.execute("DELETE FROM subniveles")
        db.executemany("INSERT OR REPLACE INTO subniveles(codigo,rubro,padre,descripcion,tipo,frecuencia,monto,porcentaje,documento,fecha) VALUES(?,?,?,?,?,?,?,?,?,?)", sub); self.ok("subniveles", len(sub))
        self.descr = {r[0]: r[3] for r in sub}

    def _liquidaciones(self):
        db = self.db
        nid = db.scalar("SELECT COALESCE(MAX(id),0) FROM liquidaciones", default=0) + 1
        npago = db.scalar("SELECT COALESCE(MAX(id),0) FROM pagos", default=0) + 1
        inm = {r["legacy_key"]: r["id"] for r in db.all("SELECT id, legacy_key FROM inmuebles WHERE legacy_key IS NOT NULL")}
        act = {r["legacy_key"]: r["id"] for r in db.all("SELECT id, legacy_key FROM actividades WHERE legacy_key IS NOT NULL")}
        veh = {}
        for r in db.all("SELECT id, pmc, placa FROM vehiculos"):
            veh[(r["pmc"], r["placa"])] = r["id"]
        pmcs = {r[0] for r in db.all("SELECT pmc FROM contribuyentes")}
        cfg = [("IPBI", "SATLIQIN", 0.50), ("IPVA", "SATLIQVE", 0.78), ("PAF", "SATLIQAC", 0.82)]
        liq, pag, seq = [], [], 0
        for rubro, tabla, frac in cfg:
            self.paso(f"Liquidaciones y pagos históricos: {rubro}", frac)
            for r in self.filas(tabla):
                try:
                    pmc = int(r["ID"])
                except (TypeError, ValueError):
                    continue
                if pmc not in pmcs or not r["GESTION"]:
                    continue
                if rubro == "IPBI":
                    oid, desc = inm.get(f'{r["ID"]}/{r["ID_INMU"]}'), f'Inmueble {r["ID"]}/{r["ID_INMU"]} (histórico SIIM 98)'
                elif rubro == "IPVA":
                    placa = str(r["PLACA"] or "").strip().strip(".").upper()
                    oid, desc = veh.get((pmc, placa)), f"Vehículo placa {placa} (histórico SIIM 98)"
                else:
                    oid, desc = act.get(f'{r["ID"]}/{r["ID_ACTI"]}'), f'Actividad {r["ID"]}/{r["ID_ACTI"]} (histórico SIIM 98)'
                neto = float(r["IMP_NETO"] or 0)
                pagado = r["PAGADO"]
                seq += 1
                lid = nid; nid += 1
                liq.append((lid, f"H98-{rubro}-{seq:07d}", rubro, pmc, oid, desc, int(r["GESTION"]), "ORIGINAL", "CONTADO", float(r.get("BASE_IMP") or r.get("VAL_ZONA") or 0), neto, neto, r["FECH_IMP"] or r["FECH_VENC"], r["HORA"], r["FECH_VENC"],
                            "PAGADA" if pagado else "PENDIENTE", r["USUARIO"], "SIIM98"))
                if pagado:
                    desc_ = float(r["D10"] or 0) + float(r["DESCONT"] or 0)
                    sanc = float(r["SAN_ADM"] or 0) + float(r["MUL_MORA"] or 0) + float(r["POR_FORM"] or 0)
                    total = float(r["MONTO"] or 0) or (neto - desc_ + float(r["MANT_VAL"] or 0) + float(r["INTERES"] or 0) + float(r["DEB_FOR"] or 0) + sanc)
                    pag.append((npago, f"H98-{npago:08d}", lid, rubro, pmc, int(r["GESTION"]), pagado, r["HORA"], "CAJA", r["USUARIO"], neto, desc_, float(r["MANT_VAL"] or 0), float(r["INTERES"] or 0),
                                float(r["DEB_FOR"] or 0), sanc, total, r["USUARIO"]))
                    npago += 1
        self.paso("Grabando liquidaciones y pagos", 0.88)
        db.executemany("""INSERT INTO liquidaciones(id,nro,rubro,pmc,objeto_id,objeto_desc,gestion,tipo_liq,forma_pago,base_imponible,impuesto,neto,fecha,hora,fecha_venc,estado,usuario,origen)
                          VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""", liq)
        db.executemany("""INSERT INTO pagos(id,nro_recibo,liq_id,rubro,pmc,gestion,fecha,hora,modalidad,cajero,monto_neto,descuento,mant_valor,interes,multa_df,sancion,total,usuario) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""", pag)
        self.ok("liquidaciones", len(liq)); self.ok("pagos", len(pag))

    def _fuc(self):
        db = self.db
        self.paso("Otros ingresos: formularios únicos de caja", 0.92)
        ids, fuc = {}, []
        nid = db.scalar("SELECT COALESCE(MAX(id),0) FROM fuc", default=0) + 1
        vistos = set()
        for r in self.filas("SATCABE"):
            if r["TRANS"] is None or not r["FECHA"] or int(r["TRANS"]) in vistos:
                continue
            vistos.add(int(r["TRANS"]))
            est = {1: "BORRADOR", 4: "ANULADO"}.get(r["ESTADO"], "RECAUDADO")
            ids[int(r["TRANS"])] = nid
            fuc.append((nid, f'H98-{int(r["TRANS"])}', r["FECHA"], r["HORA"], r["RAZON"] or "(sin nombre)", r["GLOSA"], est, float(r["TOTRANS"] or 0), r["PAGADO"] or (r["FECHA"] if est == "RECAUDADO" else None), r["USUARIO"], r["USUARIO"]))
            nid += 1
        db.executemany("INSERT INTO fuc(id,nro,fecha,hora,nombre,detalle,estado,total,fecha_pago,cajero,usuario) VALUES(?,?,?,?,?,?,?,?,?,?,?)", fuc); self.ok("fuc", len(fuc))
        det = []
        for r in self.filas("SATMOV"):
            fid = ids.get(int(r["TRANS"])) if r["TRANS"] is not None else None
            if not fid:
                continue
            det.append((fid, str(r["RECURSO"] or ""), r["AUX"], self.descr.get(r["AUX"], r["AUX"]), float(r["COSTO"] or 0), float(r["CANTIDAD"] or 0), float(r["MONTO"] or 0)))
        db.executemany("INSERT INTO fuc_det(fuc_id,rubro,subnivel,descripcion,costo,cantidad,total) VALUES(?,?,?,?,?,?,?)", det); self.ok("fuc_detalle", len(det))
        db.execute("INSERT OR REPLACE INTO contador VALUES('FUC', ?)", (0,)) if False else None

    def _usuarios(self):
        self.paso("Usuarios", 0.98)
        creados = []
        for r in self.filas("SATUSRID"):
            u = (r["USUARIO"] or "").strip().lower().replace(" ", "")
            if not u or u == "siim" or self.db.one("SELECT 1 FROM usuarios WHERE usuario=?", (u,)):
                continue
            clave = security.new_temp_password()
            uid = security.create_user(self.db, u, r["DESCRIP"] or u, ROL_NIVEL.get(r["NIVEL"], "CONSULTA"), clave, cambiar_clave=True)
            self.db.update("usuarios", {"activo": 0}, "id=?", (uid,))
            creados.append(u)
        self.ok("usuarios_desactivados", len(creados))


def restaurar_siim_antiguo(ctx: Ctx, origen, simular=False, progreso=None) -> dict:
    """Importa la base del SIIM antiguo. Requiere padrón vacío (instalación nueva). Devuelve dict(resumen, supuestos, no_migrado, simulado)."""
    ctx.require("util.backup")
    if ctx.session is not None and ctx.session.rol != "ADMINISTRADOR":
        raise ServiceError("Sólo el administrador puede restaurar la base del SIIM antiguo.")
    db = ctx.db
    if not simular and (db.scalar("SELECT COUNT(*) FROM contribuyentes", default=0) or db.scalar("SELECT COUNT(*) FROM liquidaciones", default=0)):
        raise ServiceError("Esta instalación ya tiene datos. La restauración del SIIM antiguo sólo puede hacerse en una instalación NUEVA (sin contribuyentes ni liquidaciones). "
                           "Instale SIIM 2026 en un equipo limpio o restaure un respaldo vacío.")
    tmp = Path(tempfile.mkdtemp(prefix="siim98_"))
    try:
        carpeta = preparar_origen(origen, tmp)
        m = _Migrador(ctx, carpeta, progreso, simular)
        m.run()
        if progreso:
            progreso("Terminado", 1.0)
        avisos = []
        if not simular:
            for rubro, tab, nombre in (("IPBI", "tb_material_via", "valores de vías (IPBI)"), ("IPBI", "tb_const_zona", "valores de construcción por zona (IPBI)"), ("IPVA", "tb_veh_valor", "valores de vehículos (IPVA)")):
                mx = db.scalar(f"SELECT MAX(gestion) FROM {tab}", default=None)
                avisos.append(f"Tablas de {nombre}: la base antigua trae datos hasta la gestión {mx}. Para liquidar gestiones posteriores cargue las tablas vigentes (Mantenimiento).")
            avisos.append("Las liquidaciones históricas se importaron tal como estaban (no se recalculan). Las pendientes se muestran en la cuenta corriente y se actualizarán con los accesorios a la fecha de pago "
                          "si están cargadas las cotizaciones del dólar/UFV vigentes.")
            ult = db.scalar("SELECT MAX(fecha) FROM cotizaciones", default=None)
            avisos.append(f"Última cotización dólar/UFV importada: {ult}. Cargue las cotizaciones posteriores antes de cobrar.")
        return dict(resumen=m.res, supuestos=SUPUESTOS, no_migrado=NO_MIGRADO, avisos=avisos, simulado=simular, carpeta=str(carpeta))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
