"""Bande-son originale des Reels, générée par le code (aucun droit d'auteur tiers).

Une boucle électro/tech à 120 BPM (kick, charleston, basse, nappe, arpège) + bruitages
calés sur le montage : impact d'ouverture, « tic » sur les lignes de titre, impact sur
le mot-clé, whoosh aux transitions, « pop » à chaque info, carillon final.
"""
import wave

import numpy as np
from scipy.signal import butter, lfilter

SR = 44100
BPM = 120
BEAT = 60 / BPM


def _t(d):
    return np.arange(int(d * SR)) / SR


def _env(n, a=0.005, r=0.2):
    t = np.arange(n) / SR
    e = np.minimum(1, t / max(a, 1e-4)) * np.exp(-t / max(r, 1e-4))
    return e


def _lp(x, f):
    b, a = butter(2, min(f / (SR / 2), 0.99), "low")
    return lfilter(b, a, x)


def _hp(x, f):
    b, a = butter(2, min(f / (SR / 2), 0.99), "high")
    return lfilter(b, a, x)


def _bp(x, lo, hi):
    b, a = butter(2, [lo / (SR / 2), min(hi / (SR / 2), 0.99)], "band")
    return lfilter(b, a, x)


def _add(buf, sig, at, gain=1.0):
    i = int(at * SR)
    if i >= len(buf):
        return
    j = min(len(buf), i + len(sig))
    buf[i:j] += sig[: j - i] * gain


def _note(n):  # numéro MIDI -> Hz
    return 440 * 2 ** ((n - 69) / 12)


def kick():
    t = _t(0.35)
    f = 45 + 110 * np.exp(-t * 28)
    ph = 2 * np.pi * np.cumsum(f) / SR
    return np.sin(ph) * np.exp(-t * 9) + 0.15 * np.sin(ph * 2) * np.exp(-t * 30)


def hat(rng):
    n = rng.standard_normal(int(0.05 * SR))
    return _hp(n, 7000) * _env(len(n), 0.001, 0.015)


def pluck(freq, d=0.25):
    t = _t(d)
    s = np.sin(2 * np.pi * freq * t) + 0.35 * np.sin(4 * np.pi * freq * t) + 0.12 * np.sin(6 * np.pi * freq * t)
    return s * _env(len(t), 0.002, 0.09)


def saw(freq, d):
    t = _t(d)
    return 2 * ((t * freq) % 1) - 1


def bass(freq, d):
    s = _lp(saw(freq, d) + 0.5 * np.sin(2 * np.pi * freq / 2 * _t(d)), 600)
    return s * _env(len(s), 0.005, d * 0.7)


def pad(freqs, d):
    s = sum(_lp(saw(f, d) + saw(f * 1.006, d), 1400) for f in freqs) / len(freqs)
    t = _t(d)
    return s * np.minimum(1, t / 0.4) * np.minimum(1, (d - t) / 0.3)


def whoosh(rng, d=0.45, up=True):
    n = rng.standard_normal(int(d * SR))
    out = np.zeros_like(n)
    steps = 12
    seg = len(n) // steps
    for k in range(steps):  # balayage de filtre passe-bande
        f = 400 + 4600 * (k / steps) if up else 5000 - 4500 * (k / steps)
        part = _bp(n[k * seg:(k + 1) * seg], max(f * 0.6, 80), f * 1.4)
        out[k * seg:(k + 1) * seg] = part
    t = np.arange(len(n)) / len(n)
    return out * np.sin(np.pi * t) ** 1.5


def impact(rng):
    t = _t(0.9)
    low = np.sin(2 * np.pi * (38 + 60 * np.exp(-t * 12)) * t) * np.exp(-t * 4)
    noise = _lp(rng.standard_normal(len(t)), 1800) * np.exp(-t * 14)
    return low * 0.9 + noise * 0.5


def riser(rng, d=1.5):
    """Montée de tension avant la révélation : souffle qui s'ouvre + note qui grimpe."""
    n = int(d * SR)
    t = np.arange(n) / SR
    noise = rng.standard_normal(n)
    out = np.zeros(n)
    steps = 16
    seg = n // steps
    for k in range(steps):
        f = 300 + 5200 * (k / steps) ** 1.6
        out[k * seg:(k + 1) * seg] = _bp(noise[k * seg:(k + 1) * seg], max(f * 0.7, 80), f * 1.3)
    f0 = 110 * (2 ** (2.0 * t / d))          # deux octaves de montée
    tone = np.sin(2 * np.pi * np.cumsum(f0) / SR)
    env = (t / d) ** 2
    return (out * 0.8 + tone * 0.35) * env


def roll(rng, d=1.5):
    """Roulement de caisse claire qui accélère."""
    n = int(d * SR)
    out = np.zeros(n)
    at, gap = 0.0, 0.11
    while at < d - 0.02:
        hit = _bp(rng.standard_normal(int(0.05 * SR)), 900, 5000) * np.exp(-np.arange(int(0.05 * SR)) / SR * 70)
        i = int(at * SR)
        out[i:i + len(hit)] += hit[: max(0, n - i)] * (0.4 + 0.6 * at / d)
        at += gap
        gap = max(0.028, gap * 0.92)
    return out


def swell(rng, d=1.1):
    """Souffle d'air qui monte puis retombe : transition douce entre deux étapes."""
    n = int(d * SR)
    x = _bp(rng.standard_normal(n), 300, 5000)
    t = np.arange(n) / n
    env = np.sin(np.pi * t) ** 2
    return _lp(x * env, 2500) * 0.9


def boom(rng, d=2.2):
    """Grave cinématographique (sous-basse qui descend + souffle) : le plan large."""
    tt = _t(d)
    f = 62 * np.exp(-tt * 0.6) + 30
    ph = 2 * np.pi * np.cumsum(f) / SR
    sub = np.sin(ph) * np.exp(-tt * 1.4)
    air = _lp(rng.standard_normal(len(tt)), 900) * np.exp(-tt * 2.0) * 0.25
    return sub + air


def tick():
    t = _t(0.06)
    return np.sin(2 * np.pi * 2400 * t) * np.exp(-t * 90)


def pop():
    t = _t(0.12)
    f = 900 - 500 * t / 0.12
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 35)


def _load_voice(path):
    with wave.open(path) as w:
        sr, n = w.getframerate(), w.getnframes()
        x = np.frombuffer(w.readframes(n), dtype=np.int16).astype(float) / 32768
        if w.getnchannels() == 2:
            x = x[::2]
    if sr != SR:  # rééchantillonnage simple
        x = np.interp(np.arange(int(len(x) * SR / sr)) * sr / SR, np.arange(len(x)), x)
    x = _hp(x, 80)
    return x / (np.max(np.abs(x)) + 1e-9) * 0.9


def _load_track(fichier, debut, n):
    """Décode un fichier audio (mp3…) en stéréo 44,1 kHz à partir de « debut » ; boucle s'il est trop court."""
    import subprocess
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{debut:.3f}", "-i", str(fichier), "-ac", "2", "-ar", str(SR),
                          "-f", "s16le", "-"], capture_output=True, check=True).stdout
    x = np.frombuffer(raw, dtype=np.int16).reshape(-1, 2) / 32768.0
    if len(x) == 0:
        return np.zeros((n, 2))
    while len(x) < n:
        x = np.concatenate([x, x])
    return x[:n]


def make_audio(path, duree, events, seed=7, mood="tech", voices=None, piste=None, piste_debut=0.0):
    """events : liste de (instant_s, type) avec type parmi impact, tick, whoosh, pop, chime.
    piste : fichier musical fourni par l'utilisateur (remplace la musique générée), lu à partir de piste_debut.
    mood="aucune" : pas de musique (voix et bruitages seulement, pour ajouter un son au moment de publier)."""
    if piste:
        mood = "piste"
    rng = np.random.default_rng(seed)
    n = int(duree * SR)
    music = np.zeros(n)
    sfx = np.zeros(n)

    # Grille d'accords (la mineur) : Am - F - C - G, une mesure (4 temps) chacun
    prog = [(57, [69, 72, 76]), (53, [69, 72, 77]), (48, [67, 72, 76]), (55, [67, 71, 74])]
    bar = 4 * BEAT
    nb_bars = int(np.ceil(duree / bar))
    k_sig = kick()
    if mood == "sobre":  # nappe + piano doux, sans percussion
        prog = [(57, [69, 72, 76]), (53, [65, 69, 72]), (48, [64, 67, 72]), (52, [64, 68, 71])]
        for b in range(nb_bars):
            root, chord = prog[b % 4]
            t0 = b * bar
            _add(music, pad([_note(x - 12) for x in chord], bar + 0.4), t0, 0.22)
            _add(music, bass(_note(root - 12), bar * 0.9), t0, 0.12)
            for beat in range(4):
                _add(music, pluck(_note(chord[beat % 3]), 0.9), t0 + beat * BEAT, 0.08)
    if mood == "motion":  # plan-séquence : nappe, basse pulsée, percussions qui entrent peu à peu
        for b in range(nb_bars):
            root, chord = prog[b % 4]
            t0 = b * bar
            _add(music, pad([_note(x - 12) for x in chord] + [_note(chord[0])], bar + 0.5), t0, 0.2)
            for e8 in range(8):
                tb = t0 + e8 * BEAT / 2
                _add(music, bass(_note(root - 12), BEAT * 0.42), tb, 0.26 if e8 % 2 == 0 else 0.17)
                _add(music, hat(rng), tb + BEAT / 4, 0.09)
            for beat in range(4):           # pulsation franche dès la première mesure
                _add(music, k_sig, t0 + beat * BEAT, 0.46 if b >= 1 or beat >= 2 else 0.3)
            for beat in range(4):
                _add(music, pluck(_note(chord[(b + beat) % 3] + 12), 0.6), t0 + beat * BEAT + BEAT / 2, 0.05)
        lo = _lp(music, 700)
        w = np.clip(np.arange(n) / SR / 2.5, 0, 1)   # le filtre s'ouvre vite
        music = lo * (1 - w) + music * w
    for b in (range(nb_bars) if mood not in ("sobre", "motion", "piste", "aucune") else []):
        root, chord = prog[b % 4]
        t0 = b * bar
        _add(music, pad([_note(x - 12) for x in chord], bar + 0.3), t0, 0.16)
        for beat in range(4):
            tb = t0 + beat * BEAT
            if b > 0 or beat >= 2:  # entrée progressive du kick
                _add(music, k_sig, tb, 0.55)
            _add(music, bass(_note(root - 12), BEAT * 0.9), tb + BEAT / 2, 0.32)
            _add(music, hat(rng), tb + BEAT / 2, 0.18)
            for s16 in range(4):  # arpège en doubles croches
                note = chord[(beat * 4 + s16) % 3] + (12 if (beat + s16) % 4 == 3 else 0)
                _add(music, pluck(_note(note)), tb + s16 * BEAT / 4, 0.07)

    for at, kind in events:
        if kind == "impact":
            _add(sfx, impact(rng), at, 0.55)
        elif kind == "tick":
            _add(sfx, tick(), at, 0.25)
        elif kind == "whoosh":
            _add(sfx, whoosh(rng), max(at - 0.3, 0), 0.22)
        elif kind == "pop":
            _add(sfx, pop(), at, 0.35)
        elif kind == "softpop":
            _add(sfx, pluck(_note(81), 0.5), at, 0.10)
        elif kind == "riser":
            _add(sfx, riser(rng), at, 0.30)
            _add(sfx, roll(rng), at, 0.32)
        elif kind == "reveal":
            _add(sfx, impact(rng), at, 0.8)
            for i, m in enumerate([69, 73, 76, 81]):
                _add(sfx, pluck(_note(m), 1.4), at + 0.05 + i * 0.06, 0.2)
        elif kind == "swell":
            _add(sfx, swell(rng), max(at - 0.5, 0), 0.16)
        elif kind == "boom":
            _add(sfx, boom(rng), at, 0.55)
        elif kind == "chime":
            for i, m in enumerate([69, 76, 81]):
                _add(sfx, pluck(_note(m), 1.2), at + i * 0.07, 0.22)

    # fondu de fin + mixage + limiteur doux
    fade = np.ones(n)
    fl = int(1.2 * SR)
    fade[-fl:] = np.linspace(1, 0, fl)
    vbuf = np.zeros(n)
    for at, vpath in voices or []:
        _add(vbuf, _load_voice(vpath), at, 1.0)
    if voices:  # la musique et les bruitages s'effacent quand la voix parle (et restent bas entre deux phrases proches)
        hop = SR // 100
        nfr = int(np.ceil(n / hop))
        e = np.abs(np.concatenate([vbuf, np.zeros(nfr * hop - n)])).reshape(nfr, hop).max(axis=1)
        e = e / (np.max(e) + 1e-9)
        tenue = 45                      # ±0,45 s : les blancs de moins d'une seconde ne font pas remonter la musique
        e = np.lib.stride_tricks.sliding_window_view(np.pad(e, tenue, mode="edge"), 2 * tenue + 1).max(axis=1)
        e = np.convolve(np.pad(e, 12, mode="edge"), np.ones(25) / 25, mode="valid")   # attaque / relâche ≈ 0,25 s
        env = np.interp(np.arange(n) / hop, np.arange(nfr), e)
        duck = 1 - 0.7 * np.clip(env * 3, 0, 1)
        music, sfx = music * duck, sfx * (0.4 + 0.6 * duck)
    if piste:   # musique de l'utilisateur, en stéréo, avec les bruitages discrets par-dessus
        track = _load_track(piste, piste_debut, n)
        if voices:
            track = track * duck[:, None]
        fin = np.ones(n)
        fin[-fl:] = np.linspace(1, 0, fl)
        fin[:int(0.04 * SR)] = np.linspace(0, 1, int(0.04 * SR))
        mixs = track * 0.82 * fin[:, None] + (sfx * 0.6 + vbuf * (1.6 if voices else 0))[:, None]
        mixs = np.tanh(mixs * 1.1) / np.tanh(1.1)
        mixs = mixs / (np.max(np.abs(mixs)) + 1e-9) * 0.89
        data = (mixs * 32767).astype(np.int16)
        with wave.open(path, "wb") as w:
            w.setnchannels(2)
            w.setsampwidth(2)
            w.setframerate(SR)
            w.writeframes(data.tobytes())
        return path
    mix = music * fade + sfx + vbuf * (1.6 if voices else 0)
    mix = np.tanh(mix * 1.4) / np.tanh(1.4)
    mix = mix / (np.max(np.abs(mix)) + 1e-9) * 0.89
    # léger élargissement stéréo : retard de quelques ms sur un canal pour la musique
    d = int(0.012 * SR)
    left = mix
    right = mix if mood == "aucune" else np.concatenate([np.zeros(d), mix[:-d]]) * 0.5 + mix * 0.5   # voix seule : pas d'élargissement
    stereo = np.stack([left, right], axis=1)
    data = (stereo * 32767).astype(np.int16)
    with wave.open(path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(data.tobytes())
    return path
