#!/usr/bin/env python3
"""Produce un video de capacitación: voz (Microsoft Neural es-BO, gratuita), grabación de pantalla, subtítulos (.srt y grabados), intro y cierre.

  python3 producir.py ../guiones/01_recorrido.json [--url http://127.0.0.1:8777] [--salida DIR] [--sin-grabar]
Requiere: ffmpeg, node + playwright, pip install edge-tts pillow. Los guiones solo contienen datos FICTICIOS.
"""
import argparse, asyncio, hashlib, json, os, re, subprocess, sys
from pathlib import Path

import certifi
if Path("/root/.ccr/ca-bundle.crt").exists():                     # entorno con proxy corporativo: usar su CA (no se desactiva la verificación)
    certifi.where = lambda: "/root/.ccr/ca-bundle.crt"
import edge_tts
from PIL import Image, ImageDraw, ImageFont

AQUI = Path(__file__).resolve().parent
LOGO = AQUI.parent.parent / "frontend" / "img" / "logo_recortado.png"
VOZ = "es-BO-SofiaNeural"
RITMO = "-6%"
INTRO, OUTRO = 4.0, 5.0
FONT = "/usr/share/fonts/opentype/inter/Inter-Bold.otf"
FONT_R = "/usr/share/fonts/opentype/inter/Inter-Regular.otf"
PRON = [("JB-Personal", "Jota Be Personal"), ("CITE", "cite"), ("PDF", "pe de efe"), ("UAI", "U A I"), ("CGE", "C G E"), ("RRHH", "recursos humanos"), ("SIGEP", "sigep"),
        ("DS 0181", "decreto supremo cero uno ocho uno"), ("N°", "número"), ("Bs", "bolivianos"), ("CI", "ce i"), ("NIT", "nit"), ("RPA", "erre pe a"), ("POA", "poa"),
        (".xlsx", " excel"), (".docx", " word"), (".csv", " ce ese ve"), (".txt", " texto"), ("CENVI", "cenvi"), ("REJAP", "rejap"), ("SIP", "ese i pe"), ("DTH", "de te hache")]


def voz_texto(t):
    for a, b in PRON:
        t = t.replace(a, b)
    return t


def sh(*a, **k):
    return subprocess.run(a, check=True, capture_output=True, text=True, **k)


def duracion(f):
    return float(sh("ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(f)).stdout.strip())


async def _tts(texto, f):
    await edge_tts.Communicate(voz_texto(texto), VOZ, rate=RITMO).save(str(f))


def audio_paso(texto, cache):
    h = hashlib.sha1((VOZ + RITMO + voz_texto(texto)).encode()).hexdigest()[:16]
    f = cache / f"{h}.mp3"
    if not f.exists() or f.stat().st_size < 1000:
        for i in range(3):
            try:
                asyncio.run(_tts(texto, f)); break
            except Exception as e:
                if i == 2:
                    raise
    return f


def frases(texto, max_car=78):
    partes = re.split(r"(?<=[\.\?\!:;])\s+", texto.strip())
    res = []
    for p in partes:
        while len(p) > max_car:
            c = p.rfind(" ", 0, max_car)
            res.append(p[:c]); p = p[c + 1:]
        if p:
            res.append(p)
    return res


def ts(x):
    h, r = divmod(x, 3600); m, s = divmod(r, 60)
    return f"{int(h):02}:{int(m):02}:{int(s):02},{int(round((s - int(s)) * 1000)):03}"


def tarjeta(png, titulo, sub, pie):
    im = Image.new("RGB", (1920, 1080), (252, 244, 236))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 1920, 18], fill=(139, 58, 10)); d.rectangle([0, 1062, 1920, 1080], fill=(139, 58, 10))
    if LOGO.exists():
        lg = Image.open(LOGO).convert("RGBA"); lg.thumbnail((520, 220)); im.paste(lg, (960 - lg.width // 2, 150), lg)
    f1, f2, f3 = ImageFont.truetype(FONT, 72), ImageFont.truetype(FONT_R, 44), ImageFont.truetype(FONT_R, 34)
    def centro(t, y, f, col):
        for i, linea in enumerate(re.findall(r".{1,42}(?:\s|$)", t)):
            w = d.textlength(linea.strip(), font=f); d.text((960 - w / 2, y + i * (f.size + 14)), linea.strip(), font=f, fill=col)
    centro(titulo, 420, f1, (110, 40, 6)); centro(sub, 700, f2, (90, 70, 55)); centro(pie, 960, f3, (130, 110, 95))
    im.save(png)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("guion"); ap.add_argument("--url", default="http://127.0.0.1:8777"); ap.add_argument("--salida", default=str(AQUI / "salida"))
    ap.add_argument("--sin-grabar", action="store_true")
    a = ap.parse_args()
    g = json.loads(Path(a.guion).read_text(encoding="utf-8"))
    nombre = f"{g['id']:02d}_{g['slug']}"
    work = Path(a.salida) / nombre; work.mkdir(parents=True, exist_ok=True)
    cache = Path(a.salida) / "_audio"; cache.mkdir(exist_ok=True)
    pasos = []
    for i, p in enumerate(g["pasos"]):
        f = audio_paso(p["texto"], cache)
        pasos.append({"id": i, "texto": p["texto"], "acciones": p.get("acciones", []), "audio": str(f), "dur": duracion(f)})
    plan = {"url": a.url, "usuario": g.get("usuario", "admin"), "clave": "Admin#2026!", "pasos": pasos}
    if g.get("sin_login"):
        plan["usuario"] = None
    (work / "plan.json").write_text(json.dumps(plan, ensure_ascii=False, indent=1), encoding="utf-8")
    if not a.sin_grabar:
        for x in work.glob("*.webm"):
            x.unlink()
        r = subprocess.run(["node", str(AQUI / "grabar.js"), str(work / "plan.json"), str(work)], capture_output=True, text=True, env={**os.environ, "NODE_PATH": sh("npm", "root", "-g").stdout.strip()})
        print(r.stdout.strip(), r.stderr.strip()[:500])
    m = json.loads((work / "marcas.json").read_text())
    ini = {x["id"]: x["t"] for x in m["marcas"]}
    # audio de narración
    entradas, filtros, mezcla = [], [], []
    for i, p in enumerate(pasos):
        entradas += ["-i", p["audio"]]
        ms = int((ini[i] + 0.3) * 1000)
        filtros.append(f"[{i}:a]adelay={ms}|{ms},volume=1.15[a{i}]"); mezcla.append(f"[a{i}]")
    fc = ";".join(filtros) + ";" + "".join(mezcla) + f"amix=inputs={len(pasos)}:normalize=0,loudnorm=I=-16:TP=-1.5:LRA=11[out]"
    narr = work / "narracion.wav"
    sh("ffmpeg", "-y", *entradas, "-filter_complex", fc, "-map", "[out]", "-ar", "44100", str(narr))
    # subtítulos (tiempos sin intro)
    srt, n = [], 1
    for i, p in enumerate(pasos):
        fr = frases(p["texto"]); tot = sum(len(x) for x in fr); t = ini[i] + 0.3
        for x in fr:
            d = p["dur"] * len(x) / tot
            srt.append(f"{n}\n{ts(t)} --> {ts(t + d)}\n{x}\n"); n += 1; t += d
    (work / "base.srt").write_text("\n".join(srt), encoding="utf-8")
    # video principal
    webm = Path(m["video"])
    principal = work / "principal.mp4"
    sub = f"subtitles={work / 'base.srt'}:force_style='FontName=Inter,FontSize=11,Bold=1,BorderStyle=3,Outline=2,Shadow=0,BackColour=&H99000000,PrimaryColour=&HFFFFFF,MarginV=34'"
    sh("ffmpeg", "-y", "-i", str(webm), "-i", str(narr), "-vf", f"fps=30,scale=1920:1080,{sub}", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
       "-c:a", "aac", "-b:a", "160k", "-ar", "44100", "-shortest", str(principal))
    # intro y cierre
    tarjeta(work / "intro.png", g["titulo"], f"Módulo {g['modulo']} · Video {g['id']} de 24", "JB-Personal · Capacitación del personal")
    tarjeta(work / "fin.png", "Fin del video", ("Siguiente: " + g["siguiente"]) if g.get("siguiente") else "Gracias por su atención", "JB-Personal · Jaime Blanco — Consultor Administrativo Financiero")
    segs = []
    for nom, dur in (("intro", INTRO), ("fin", OUTRO)):
        o = work / f"{nom}.mp4"
        sh("ffmpeg", "-y", "-loop", "1", "-t", str(dur), "-i", str(work / f"{nom}.png"), "-f", "lavfi", "-t", str(dur), "-i", "anullsrc=r=44100:cl=stereo",
           "-vf", f"fps=30,fade=t=in:st=0:d=0.5,fade=t=out:st={dur - 0.5}:d=0.5", "-c:v", "libx264", "-crf", "20", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", str(o))
        segs.append(o)
    final = Path(a.salida) / f"{nombre}.mp4"
    sh("ffmpeg", "-y", "-i", str(segs[0]), "-i", str(principal), "-i", str(segs[1]), "-filter_complex", "[0:v][0:a][1:v][1:a][2:v][2:a]concat=n=3:v=1:a=1[v][a]",
       "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-crf", "21", "-preset", "veryfast", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", str(final))
    # SRT final (con el desplazamiento de la intro)
    out = []
    for blk in (work / "base.srt").read_text(encoding="utf-8").strip().split("\n\n"):
        l = blk.split("\n"); a1, a2 = l[1].split(" --> ")
        def sec(s): h, mi, rest = s.split(":"); sg, ms = rest.split(","); return int(h) * 3600 + int(mi) * 60 + int(sg) + int(ms) / 1000
        out.append(f"{l[0]}\n{ts(sec(a1) + INTRO)} --> {ts(sec(a2) + INTRO)}\n{chr(10).join(l[2:])}\n")
    (Path(a.salida) / f"{nombre}.srt").write_text("\n".join(out), encoding="utf-8")
    print("LISTO", final, f"{duracion(final) / 60:.1f} min", "errores:", len(m["errores"]))
    for e in m["errores"]:
        print("  ", e)


main()
