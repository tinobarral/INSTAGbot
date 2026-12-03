"""Synthèse des voix off d'un film.

Moteur ElevenLabs (qualité studio) si le secret GitHub ELEVENLABS_API_KEY existe et que config.json
indique les voix à utiliser (section "elevenlabs") ; sinon Piper (voix libres, hors ligne).

Usage (GitHub, workflow « Voix off ») : python -m bot.voix voix/<film>.json
  Répliques : {"lignes": [{"id": "l1", "role": "narrateur", "voix": "pierre", "texte": "...", "vitesse": 1.08}]}
  (role = narrateur | proche… → identifiant de voix ElevenLabs dans config.json ; voix = voix Piper de secours ;
   vitesse > 1 = diction plus lente)
  Sortie : voix/<film>/<id>.wav + voix/<film>/durees.json (+ moteur.json)
python -m bot.voix --lister : liste des voix françaises ElevenLabs → voix/elevenlabs_voix.json (avec extraits)
"""
import json
import os
import subprocess
import sys
import wave
from pathlib import Path

from .reel import ROOT, VOIX, _say

ELEVEN = "https://api.elevenlabs.io/v1"


def _cfg_eleven():
    try:
        cfg = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))
    except Exception:
        return {}
    return cfg.get("elevenlabs") or {}


class ElevenErreur(RuntimeError):
    def __init__(self, code, texte):
        super().__init__(f"ElevenLabs {code} : {texte}")
        self.code = code


def ajouter_voix(voice_id, public_owner_id, nom):
    """Ajoute une voix de la bibliothèque partagée au compte (nécessaire avant de l'utiliser via l'API)."""
    import requests
    r = requests.post(f"{ELEVEN}/voices/add/{public_owner_id}/{voice_id}", timeout=60,
                      headers={"xi-api-key": os.environ["ELEVENLABS_API_KEY"]}, json={"new_name": nom or voice_id})
    if r.status_code != 200:
        raise ElevenErreur(r.status_code, r.text[:300])
    return r.json().get("voice_id", voice_id)


def _bibliotheque(voice_id):
    try:
        for v in json.loads((ROOT / "voix" / "elevenlabs_voix.json").read_text(encoding="utf-8")):
            if v.get("voice_id") == voice_id:
                return v
    except Exception:
        pass
    return {}


def synth_elevenlabs(text, path, voice_id, modele="eleven_multilingual_v2", vitesse=1.0, reglages=None):
    """Voix ElevenLabs (clé API lue dans l'environnement, jamais écrite dans le dépôt)."""
    import requests
    body = {"text": text, "model_id": modele,
            "voice_settings": {"stability": 0.45, "similarity_boost": 0.8, "style": 0.25, "use_speaker_boost": True,
                               "speed": round(max(0.7, min(1.2, 1 / vitesse)), 2), **(reglages or {})}}
    r = requests.post(f"{ELEVEN}/text-to-speech/{voice_id}", params={"output_format": "mp3_44100_128"},
                      headers={"xi-api-key": os.environ["ELEVENLABS_API_KEY"], "Accept": "audio/mpeg"},
                      json=body, timeout=180)
    if r.status_code != 200:
        raise ElevenErreur(r.status_code, r.text[:300])
    mp3 = Path(path).with_suffix(".mp3")
    mp3.write_bytes(r.content)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(mp3), "-ac", "1", "-ar", "44100", str(path)], check=True)
    mp3.unlink()
    with wave.open(str(path)) as w:
        return w.getnframes() / w.getframerate()


def mots_alignement(al):
    """Alignement ElevenLabs (caractère par caractère) → [{"w": mot, "a": début, "b": fin}] ; ponctuation isolée collée au mot précédent."""
    mots, cur = [], None
    for c, a, b in zip(al.get("characters", []), al.get("character_start_times_seconds", []), al.get("character_end_times_seconds", [])):
        if c.isspace():
            cur = None
            continue
        if cur is None:
            cur = {"w": "", "a": round(a, 3), "b": round(b, 3)}
            mots.append(cur)
        cur["w"] += c
        cur["b"] = round(b, 3)
    out = []
    for m in mots:
        if out and not any(ch.isalnum() for ch in m["w"]):
            out[-1]["w"] += "\u202F" + m["w"]
        else:
            out.append(m)
    return out


def synth_elevenlabs_mots(text, path, voice_id, modele="eleven_multilingual_v2", vitesse=1.0, reglages=None):
    """Comme synth_elevenlabs, avec en plus le minutage de chaque mot (sous-titres dynamiques). Renvoie (durée, mots)."""
    import base64
    import hashlib
    import requests
    body = {"text": text, "model_id": modele,
            "voice_settings": {"stability": 0.45, "similarity_boost": 0.8, "style": 0.25, "use_speaker_boost": True,
                               "speed": round(max(0.7, min(1.2, 1 / vitesse)), 2), **(reglages or {})}}
    cle = hashlib.sha1(json.dumps([voice_id, body], ensure_ascii=False, sort_keys=True).encode()).hexdigest()[:16]
    cache = ROOT / "voix" / "cache"
    mp3 = Path(path).with_suffix(".mp3")
    if (cache / f"{cle}.mp3").exists() and (cache / f"{cle}.json").exists():
        mp3.write_bytes((cache / f"{cle}.mp3").read_bytes())
        j = {"alignment": json.loads((cache / f"{cle}.json").read_text(encoding="utf-8"))}
        print(f"[voix] cache : {text[:40]}…")
    else:
        r = requests.post(f"{ELEVEN}/text-to-speech/{voice_id}/with-timestamps", params={"output_format": "mp3_44100_128"},
                          headers={"xi-api-key": os.environ["ELEVENLABS_API_KEY"]}, json=body, timeout=180)
        if r.status_code != 200:
            raise ElevenErreur(r.status_code, r.text[:300])
        j = r.json()
        mp3.write_bytes(base64.b64decode(j["audio_base64"]))
        cache.mkdir(parents=True, exist_ok=True)
        (cache / f"{cle}.mp3").write_bytes(mp3.read_bytes())
        (cache / f"{cle}.json").write_text(json.dumps(j.get("alignment") or {}), encoding="utf-8")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(mp3), "-ac", "1", "-ar", "44100", str(path)], check=True)
    mp3.unlink()
    with wave.open(str(path)) as w:
        duree = w.getnframes() / w.getframerate()
    return duree, mots_alignement(j.get("alignment") or {})


def lister():
    """Voix françaises disponibles (bibliothèque partagée + voix du compte), avec lien d'écoute."""
    import requests
    h = {"xi-api-key": os.environ["ELEVENLABS_API_KEY"]}
    out = []
    r = requests.get(f"{ELEVEN}/voices", headers=h, timeout=60)
    for v in (r.json().get("voices", []) if r.ok else []):
        lab = v.get("labels") or {}
        out.append({"source": "compte", "voice_id": v["voice_id"], "nom": v.get("name"), "genre": lab.get("gender"),
                    "age": lab.get("age"), "accent": lab.get("accent"), "usage": lab.get("use_case"),
                    "description": (v.get("description") or lab.get("description") or "")[:160], "extrait": v.get("preview_url")})
    r = requests.get(f"{ELEVEN}/shared-voices", headers=h, timeout=60,
                     params={"language": "fr", "page_size": 60, "sort": "trending"})
    for v in (r.json().get("voices", []) if r.ok else []):
        out.append({"source": "bibliotheque", "voice_id": v.get("voice_id"), "public_owner_id": v.get("public_owner_id"),
                    "nom": v.get("name"), "genre": v.get("gender"), "age": v.get("age"), "accent": v.get("accent"),
                    "usage": v.get("use_case"), "description": (v.get("description") or "")[:160], "extrait": v.get("preview_url")})
    (ROOT / "voix" / "elevenlabs_voix.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"[voix] {len(out)} voix listées (compte : {sum(v['source'] == 'compte' for v in out)})")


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
    """Synthèse de chaque réplique. Une réplique peut fixer sa voix ElevenLabs ("voice_id") ou passer par son rôle
    (config.json → elevenlabs.voix). "moteur": "elevenlabs" = pas de secours Piper (essais de voix)."""
    spec = Path(spec)
    data = json.loads(spec.read_text(encoding="utf-8"))
    out = spec.with_suffix("")
    out.mkdir(parents=True, exist_ok=True)
    el = _cfg_eleven()
    roles = el.get("voix") or {}
    mode = data.get("moteur", "auto")
    cle = bool(os.environ.get("ELEVENLABS_API_KEY")) and mode != "piper"
    durees, moteurs, erreurs = {}, {}, {}
    for ligne in data["lignes"]:
        dst = out / f'{ligne["id"]}.wav'
        role = ligne.get("role", "narrateur")
        vid = ligne.get("voice_id") or roles.get(role)
        reglages = {**((el.get("reglages") or {}).get(role) or {}), **(ligne.get("reglages") or {})}
        d = None
        if cle and vid:
            args = (ligne["texte"], dst, vid, ligne.get("modele") or el.get("modele", "eleven_multilingual_v2"),
                    ligne.get("vitesse", 1.0), reglages)
            try:
                try:
                    d = synth_elevenlabs(*args)
                except ElevenErreur as e:
                    biblio = _bibliotheque(vid)
                    if e.code not in (400, 404) or not biblio.get("public_owner_id"):
                        raise
                    print(f"[voix] {ligne['id']} : voix pas encore dans le compte → ajout de « {biblio.get('nom')} »")
                    vid = ajouter_voix(vid, biblio["public_owner_id"], biblio.get("nom"))
                    d = synth_elevenlabs(ligne["texte"], dst, vid, *args[3:])
                moteurs[ligne["id"]] = f"elevenlabs:{vid}"
            except Exception as e:   # on ne bloque jamais la production : Piper prend le relais
                erreurs[ligne["id"]] = str(e)[:300]
                print(f"[voix] ElevenLabs indisponible pour {ligne['id']} ({e})" + (" → Piper" if mode != "elevenlabs" else ""))
        if d is None and mode == "elevenlabs":
            continue
        if d is None:
            d = synth(ligne["texte"], dst, ligne.get("voix", "pierre"), ligne.get("vitesse", 1.0))
            moteurs[ligne["id"]] = f"piper:{ligne.get('voix', 'pierre')}"
        durees[ligne["id"]] = round(d, 3)
        print(f'[voix] {ligne["id"]} ({moteurs[ligne["id"]]}) : {d:.2f} s')
    (out / "durees.json").write_text(json.dumps(durees, indent=2), encoding="utf-8")
    (out / "moteur.json").write_text(json.dumps(moteurs, indent=2), encoding="utf-8")
    if erreurs:
        (out / "erreurs.json").write_text(json.dumps(erreurs, indent=2, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    if sys.argv[1] == "--lister":
        lister()
    else:
        main(sys.argv[1])
