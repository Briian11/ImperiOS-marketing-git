"""Reel orgánico R15 «Las 2 de la mañana» (asistente 24/7): VO con pausas + timeline sincronizado con sus palabras (Scribe).

Uso: python3 build_timeline_r15.py <voz.words.json> <voz.mp3> <out.json> <out_vo.wav>
- La VO va a tempo 1.0, tras PRE s de silencio. Se abren pausas en la VO (PAUSES: tras la palabra i, n segundos) para que
  el chat respire y el reloj tenga tiempo de avanzar de 02:04 a 09:00; los tiempos de palabra se desplazan igual.
- Escenas: gancho con el reloj 02:00 (h) → el equipo duerme (e) → el asistente se enciende (s) → chat con las 3 preguntas (c) →
  el reloj avanza a las 09:00 y el panel con los leads de anoche, «Llamar» (m) → cierre (q).
  B.chat: tiempos de cada burbuja; B.sub: subtítulos; B.dings: avisos de mensaje.
"""
import json
import subprocess
import sys
import tempfile

import numpy as np
from scipy.io import wavfile

SR = 48000
PRE = 0.3
TAIL = 2.6

w_path, audio, out, vo_out = sys.argv[1:5]
W = [list(w) for w in json.load(open(w_path))]


def idx(word, start=0):
    """Índice de la primera palabra igual a `word` (sin puntuación; distingue mayúsculas) desde `start`."""
    for i in range(start, len(W)):
        if W[i][0].strip("¿?¡!.,:;…") == word:
            return i
    raise KeyError(word)


# pausas: tras «no.» (el asistente se enciende), tras «tú.» (fin del chat + reloj a las 9) y tras «primero.» (cambio al cierre:
# el texto final entra en la pausa y el logo cae justo con «Imperios»)
PAUSES = {idx("no"): .35, idx("tú"): 1.6, idx("primero"): .6}

# ---- VO con pausas (48 kHz mono) ----
with tempfile.NamedTemporaryFile(suffix=".wav") as tmp:
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", audio, "-af", "aresample=48000,aformat=channel_layouts=mono",
                    "-c:a", "pcm_f32le", tmp.name], check=True)
    _, x = wavfile.read(tmp.name)
x = x.astype(np.float32)
# sin llamada a la acción hablada: la voz acaba en «Imperios.» (se corta antes de «Comenta demo.»)
if any(w[0].startswith("Comenta") for w in W):   # la toma 1 aún decía «Comenta demo.»; la toma 2 (30/11) ya acaba en «Imperios.»
    cw = idx("Comenta")
    end_cut = int((W[cw - 1][2] + W[cw][1]) / 2 * SR)
    x = x[:end_cut]
    x[-int(.06 * SR):] *= np.linspace(1, 0, int(.06 * SR))
    W = W[:cw]


def db(t, win=.025):
    """Nivel RMS (dBFS) de la VO original en una ventana centrada en t."""
    a, b = max(0, int((t - win / 2) * SR)), min(len(x), int((t + win / 2) * SR))
    return 20 * np.log10(np.sqrt(np.mean(x[a:b] ** 2)) + 1e-9) if b > a else -120


# Los tiempos de Scribe pueden ir desplazados ~0,1–0,3 s respecto al audio real (p. ej. «primero.»→«Imperios.»): el corte NO se
# hace en el punto medio de Scribe, sino en el punto más silencioso del hueco medido sobre el audio; y el inicio de la palabra
# siguiente se corrige al arranque real (primer instante por encima de -40 dBFS), para que la imagen caiga con la voz.
CUTS = {}
for i in sorted(PAUSES):
    lo, hi = max(W[i][1] + .1, W[i][2] - .35), W[i + 1][1] + .06
    ts = np.arange(lo, hi, .005)
    cut = float(ts[np.argmin([db(t) for t in ts])])
    on = next((t for t in np.arange(cut, cut + .5, .005) if db(t, .01) > -40), W[i + 1][1])
    W[i + 1][1] = float(on)
    CUTS[i] = cut
    print(f"corte tras «{W[i][0]}»: {cut:.3f} s ({db(cut):.0f} dB) · «{W[i + 1][0]}» arranca en {on:.3f} s")

segs, prev = [], 0
fo, fi = int(.04 * SR), int(.012 * SR)   # fundidos en silencio: salida 40 ms, entrada 12 ms
for i in sorted(PAUSES):
    cut = int(CUTS[i] * SR)
    seg = x[prev:cut].copy()
    seg[-fo:] *= np.linspace(1, 0, fo) ** 2
    if prev:
        seg[:fi] *= np.linspace(0, 1, fi)
    segs += [seg, np.zeros(int(PAUSES[i] * SR), np.float32)]
    prev = cut
last = x[prev:].copy()
last[:fi] *= np.linspace(0, 1, fi)
last[-int(.08 * SR):] *= np.linspace(1, 0, int(.08 * SR)) ** 2
segs.append(last)
wavfile.write(vo_out, SR, np.concatenate(segs))
shift, PAUSE_AT = 0.0, {}
for i, w in enumerate(W):
    w[1] += shift
    w[2] += shift
    if i in PAUSES:
        PAUSE_AT[i] = PRE + CUTS[i] + shift   # inicio de la pausa en la línea de tiempo final
        shift += PAUSES[i]


def S(i):
    return PRE + W[i][1]


def E(i):
    return PRE + W[i][2]


alg, pre, piso = idx("Alguien"), idx("pregunta"), idx("piso")
tu1 = idx("Tu"); due = idx("duerme", tu1)
tu2 = idx("Tu", due); asi = idx("asistente", tu2); no = idx("no", asi)
le = idx("Le", no); mi = idx("minuto", le); prg = idx("preguntas", mi); har = idx("harías", prg); tu_ = idx("tú", har)
A = idx("A", tu_); nue = idx("nueve", A); cua = idx("cuando", nue); ya = idx("ya", cua); qui = idx("quién", ya); lla = idx("llamar", qui); pri = idx("primero", lla)
imp = idx("Imperios", pri)

B = {"h": [S(0), S(alg), S(pre), S(piso)],
     "e": [S(tu1) - .12, S(due)],
     "s": [S(tu2) - .05, S(asi), S(no)],
     "c": [S(le) - .15, S(mi), S(prg), E(prg), S(har), E(tu_)],
     "m": [E(tu_) + .95, S(A), S(nue), S(cua), S(ya), S(qui), S(lla), S(pri)],
     "q": [PAUSE_AT[pri] + .02, E(imp) + .3],   # q[0]: el texto del cierre entra en la pausa · q[1]: la web bajo el logo
     "logo": S(imp) - .04}                      # el logo cae con el arranque real de «Imperios»
B["wt"] = {"h": [round(S(i) - B["h"][1], 3) for i in range(alg, piso + 1)],
           "q": [0, .12, .24, .55, .67, .85, .97]}
c = B["c"]
# burbujas del chat: [tiempo, quién (0 cliente · 1 asistente)]; el cliente ya escribió a las 02:00
t0, t1 = c[2] - .1, c[5] + .55            # 3 preguntas de ejemplo y sus respuestas, repartidas hasta medio segundo después de «tú»
B["chat"] = [[c[0] + .05, 0], [c[1], 1]] + [[t0 + j * (t1 - t0) / 5, j % 2] for j in range(6)]
B["chat"] = [[t, 1 - w if j >= 2 else w] for j, (t, w) in enumerate(B["chat"])]   # pregunta (asistente) → respuesta (cliente)
SUBS = [(tu1, due, {"duerme."}), (tu2, no, {"no."}), (le, mi, {"minuto"}), (mi + 1, tu_, {"tú."}),
        (A, idx("llegas", A), {"nueve,"}), (ya, pri, {"primero."})]
B["sub"] = [{"s": round(S(a) - .08, 3), "e": round(E(b), 3),
             "w": [[W[i][0], round(S(i), 3), 1 if W[i][0] in hl else 0] for i in range(a, b + 1)]}
            for a, b, hl in SUBS]
B["dings"] = [round(B["h"][2], 3)] + [round(t, 3) for t, who in B["chat"][3:] if who == 0]

h, e, s, m, q, lg = B["h"], B["e"], B["s"], B["m"], B["q"], B["logo"]
end = E(len(W) - 1) + TAIL
cues = [(0.0, "hit_soft_03", -12, 0, 0), (.15, "ticks_granular_calendar", -21, 0, 0), (h[2] - .02, "pop_dock_01", -12, 0, 0),
        (e[0] - .1, "whoosh_short_03", -13, 0, 300), (e[1], "suck_reverse", -18, 0, 200),
        (s[0], "glitch_wake", -16, 0, 0), (s[1], "shimmer_glow", -13, 0, 600), (s[2], "hit_soft_02", -10, 0, 0), (s[2] + .02, "pop_dock_03", -11, 0, 0),
        (c[0] - .15, "whoosh_low_wipe", -10, 0, 0),
        *[(t, "pop_dock_02" if j == 1 else "click_ui_0" + str(1 + j % 3), -13, .25 * (1 if who else -1), 0) for j, (t, who) in enumerate(B["chat"]) if who == 1],
        (m[0] - .1, "riser_grid", -15, 0, 300), (m[0] + .05, "ticks_granular_curve", -16, 0, 0), (m[1] - .05, "hit_soft_01", -9, 0, 0),
        (m[1], "shimmer_glow", -14, 0, 600), (m[2] + .25, "whoosh_short_02", -13, 0, 300),
        *[(m[2] + .5 + j * .15, "pop_dock_0" + str(1 + j), -13, 0, 0) for j in range(3)],
        (m[7], "click_mech_dial_2", -9, 0, 0), (m[7] + .05, "hit_soft_01", -12, 0, 0),
        (q[0] - .2, "whoosh_long_02", -14, 0, 300), (lg - .35, "riser_grid", -19, 0, 300), (lg + .02, "sub_drop", -11, 0, 0),
        (lg + .02, "logo_sting", -9, 0, 0)]
B["cues"] = [[round(x[0], 3), *x[1:]] for x in cues]
# música: La menor a 96 BPM (noche); se abre al llegar las 9 y resuelve en Do add9
B["music"] = {"bpm": 96,
              "chords": [["Am", [45, 52, 57, 60, 64]], ["F", [41, 53, 57, 60, 65]], ["C", [48, 55, 60, 64, 67]], ["G", [43, 55, 59, 62, 67]],
                         ["Am", [45, 52, 57, 60, 64]], ["F", [41, 53, 57, 60, 65]], ["Dm", [38, 50, 57, 62, 65]], ["E", [40, 52, 56, 59, 64]]],
              "final": [36, 48, 55, 60, 62, 64, 67, 72]}
B.update({"s1": 0.0, "s2": c[0], "s3": .3, "s5": m[1], "s6": q[0]})

for key in ("h", "e", "s", "c", "m", "q"):
    B[key] = [round(x, 3) for x in B[key]]
B["chat"] = [[round(t, 3), w] for t, w in B["chat"]]
B["logo"] = round(lg, 3)
B["end"] = round(end, 2)
tl = {"fps": 60, "duration": B["end"], "vo_offset": PRE, "beats": B,
      "note": f"build_timeline_r15.py: VO {w_path} con pausas {PAUSES}; offset {PRE} s."}
json.dump(tl, open(out, "w"), ensure_ascii=False, indent=1)
print(json.dumps({k: v for k, v in B.items() if k not in ("wt", "cues", "sub", "music", "dings")}))
