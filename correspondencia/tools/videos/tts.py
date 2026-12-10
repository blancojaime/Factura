# Genera un .wav por frase con Piper (voz neuronal offline). Uso: python3 tts.py voz.onnx entrada.json salida_dir
import sys, json, wave, os, hashlib, warnings
warnings.filterwarnings('ignore')
from piper import PiperVoice, SynthesisConfig
voz, entrada, salida = sys.argv[1:4]
v = PiperVoice.load(voz); cfg = SynthesisConfig(length_scale=float(os.environ.get('LENGTH', '1.08')), noise_scale=0.6, noise_w_scale=0.7)
os.makedirs(salida, exist_ok=True); res = {}
for t in json.load(open(entrada)):
    h = hashlib.md5((os.path.basename(voz) + t).encode()).hexdigest()[:12]; f = f'{salida}/{h}.wav'
    if not os.path.exists(f):
        with wave.open(f, 'wb') as w: v.synthesize_wav(t, w, cfg)
    with wave.open(f) as w: res[t] = [f, w.getnframes() / w.getframerate()]
json.dump(res, open(entrada + '.out', 'w'))
