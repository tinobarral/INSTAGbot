"""Synthèse des voix off d'un film (Piper, voix de synthèse sous licence libre).

Usage (GitHub, workflow « Voix off ») : python -m bot.voix voix/<film>.json
Le fichier liste les répliques : {"lignes": [{"id": "l1", "voix": "pierre", "texte": "...", "vitesse": 1.08}]}
Sortie : voix/<film>/<id>.wav + voix/<film>/durees.json
"""
import json
import subprocess
import sys
import wave
from pathlib import Path

from .reel import ROOT, VOIX, _say


def synth(text, path, voix="pierre", vitesse=1.0):
    modele, locuteur, _ = VOIX.get(voix, VOIX["pierre"])
    onnx = ROOT / "models" / f"{modele}.onnx"
    base = [sys.executable, "-m", "piper", "-m", str(onnx), "-f", str(path)]
    if locuteur:
        ids = json.load(open(f"{onnx}.json", encoding="utf-8")).get("speaker_id_map", {})
        base += ["--speaker", str(ids.get(locuteur, 0))]
    err = ""
    # « vitesse » > 1 = diction plus lente (length scale de Piper) ; selon la version, l'option change de nom
    for extra in (["--length-scale", str(vitesse)], ["--length_scale", str(vitesse)], []):
        r = subprocess.run(base + extra, input=_say(text).encode("utf-8"), capture_output=True)
        if r.returncode == 0:
            break
        err = r.stderr.decode(errors="ignore")[-400:]
    else:
        raise RuntimeError(f"piper : {err}")
    with wave.open(str(path)) as w:
        return w.getnframes() / w.getframerate()


def main(spec):
    spec = Path(spec)
    data = json.loads(spec.read_text(encoding="utf-8"))
    out = spec.with_suffix("")
    out.mkdir(parents=True, exist_ok=True)
    durees = {}
    for ligne in data["lignes"]:
        d = synth(ligne["texte"], out / f'{ligne["id"]}.wav', ligne.get("voix", "pierre"), ligne.get("vitesse", 1.0))
        durees[ligne["id"]] = round(d, 3)
        print(f'[voix] {ligne["id"]} ({ligne.get("voix")}) : {d:.2f} s')
    (out / "durees.json").write_text(json.dumps(durees, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1])
