"""Sintetiza la narración (voz neuronal Piper, offline) y escribe duraciones. Uso: python3 sintetizar.py <modelo.onnx> <salida_dir>"""
import json, re, subprocess, sys, wave
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from guiones import GUIONES

SUST = [("Sigep", "Sigep"), ("SIGEP", "Sigep"), (r"\bJB\b", "Jota Be")]
modelo, salida = sys.argv[1], Path(sys.argv[2]); salida.mkdir(parents=True, exist_ok=True)
dur = {}
for vid, escenas in GUIONES.items():
    for sid, _, texto in escenas:
        wav = salida / f"{vid}__{sid}.wav"
        t = texto
        for a, b in SUST:
            t = re.sub(a, b, t)
        subprocess.run([sys.executable, "-m", "piper", "-m", modelo, "-f", str(wav), "--length_scale", "1.08", "--sentence_silence", "0.35"],
                       input=t.encode(), check=True, capture_output=True)
        with wave.open(str(wav)) as w:
            dur[f"{vid}__{sid}"] = w.getnframes() / w.getframerate()
    print(vid, round(sum(dur[f"{vid}__{s[0]}"] for s in escenas)), "s de narración")
(salida / "duraciones.json").write_text(json.dumps(dur, indent=1))
