#!/usr/bin/env python3
"""Sincroniza las bocas con las voces: para cada línea de audio/voces/voces.json escucha el mp3, reparte los sonidos del texto
sobre lo que de verdad suena y guarda la forma de la boca 30 veces por segundo en audio/voces/labios.json.
Formato: {id: "A7E5M0-0…"}, dos caracteres por cuadro: forma (A E I O U, M labios juntos, F dientes en el labio,
C consonante, - silencio) y cuánto abre (0 a 9). Las versiones graves de TÚ duran lo mismo y usan la misma pista.
Correr desde la raíz después de grabar o regrabar: python3 tools/labios.py   (pide ffmpeg y numpy)."""
import json, subprocess, sys, unicodedata
import numpy as np

FPS, SR = 30, 16000
VOC = {'a': 'A', 'e': 'E', 'i': 'I', 'o': 'O', 'u': 'U'}


def fonemas(texto):
    """[(forma, peso, clase)] · clase: v vocal, c consonante, s soplada (s, f, ch, j), m labios juntos, p pausa"""
    t = texto.lower()
    t = ''.join(c for c in unicodedata.normalize('NFD', t.replace('ñ', 'n').replace('ü', 'w')) if unicodedata.category(c) != 'Mn' or c == '\u0301')
    out, i, n = [], 0, len(t)
    while i < n:
        c, sig = t[i], t[i + 1] if i + 1 < n else ''
        tilde = sig == '\u0301'
        if tilde:
            sig = t[i + 2] if i + 2 < n else ''
        if c in VOC:
            out.append((VOC[c], 1.5 if tilde else 1.0, 'v'))
        elif c == 'y':
            out.append(('I', 0.8, 'v') if not sig.isalpha() else ('I', 0.5, 'c'))
        elif c == 'w':
            out.append(('U', 0.8, 'v'))
        elif c == 'q' or (c == 'g' and sig == 'u' and i + 2 < n and t[i + 2] in 'ei\u0301'):
            out.append(('C', 0.55, 'c'))
            if sig == 'u':
                i += 1
        elif c == 'c' and sig == 'h':
            out.append(('U', 0.7, 's'))
            i += 1
        elif c == 'l' and sig == 'l':
            out.append(('I', 0.6, 'c'))
            i += 1
        elif c in 'mpbv':
            out.append(('M', 0.65, 'm'))
        elif c == 'f':
            out.append(('F', 0.7, 's'))
        elif c in 'sjzx':
            out.append(('C', 0.7, 's'))
        elif c == 'h':
            pass
        elif c.isalpha():
            out.append(('C', 0.5, 'c'))
        elif c in '.,;:!?…—':
            if out and out[-1][2] != 'p':
                out.append(('-', 2.0, 'p'))
        i += 1
    while out and out[-1][2] == 'p':
        out.pop()
    return out


def audio(ruta):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', ruta, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout
    x = np.frombuffer(raw, np.float32)
    paso, ven = SR / FPS, int(SR * 0.04)
    n = max(1, int(np.ceil(len(x) / paso)))
    e, z = np.zeros(n), np.zeros(n)
    for i in range(n):
        a = max(0, int((i + 0.5) * paso) - ven // 2)
        s = x[a:a + ven]
        if len(s) > 1:
            e[i] = np.sqrt(np.mean(s * s))
            z[i] = np.mean(np.abs(np.diff(np.signbit(s).astype(np.int8))))
    db = 20 * np.log10(e + 1e-6)
    tope = np.percentile(db, 95)
    return np.clip((db - (tope - 32)) / 32, 0, 1), z


def alinea(fon, e, z):
    """Reparte los fonemas sobre los cuadros (programación dinámica): las vocales caen donde hay volumen, las s donde hay soplido,
    las pausas donde hay silencio. Devuelve el índice de fonema de cada cuadro."""
    n = len(e)
    fon = [('-', 1.0, 'p')] + fon + [('-', 1.0, 'p')]
    base = {'v': 3.0, 'c': 1.8, 's': 2.6, 'm': 2.0, 'p': 4.0}
    habla = max(1, int((e > 0.22).sum()))
    esc = habla / max(1e-6, sum(base[c] * (w if c == 'v' else 1) for _, w, c in fon if c != 'p'))
    coste = {
        'v': np.maximum(0, 0.78 - e) * 2.2,
        'c': np.abs(e - 0.55) * 1.1,
        's': np.maximum(0, 0.3 - z) * 2.5 + np.maximum(0, 0.25 - e),
        'm': np.abs(e - 0.38) * 1.4,
        'p': np.maximum(0, e - 0.12) * 5.0,
    }
    acum = {k: np.concatenate([[0], np.cumsum(v)]) for k, v in coste.items()}
    INF = 1e18
    D = np.full(n + 1, INF)
    D[0] = 0
    atras = []
    for _, w, c in fon:
        esp = max(1.0, base[c] * (w if c == 'v' else 1) * esc) if c != 'p' else base[c]
        kmin = 0 if c == 'p' else 1
        kmax = n if c == 'p' else int(min(n, max(3, esp * 3.5)))
        mejor, cual = np.full(n + 1, INF), np.zeros(n + 1, int)
        for k in range(kmin, kmax + 1):
            pen = (0.02 * k if k else 0.3) if c == 'p' else 0.35 * (k - esp) ** 2 / esp
            cand = np.full(n + 1, INF)
            if k == 0:
                cand = D + pen
            else:
                cand[k:] = D[:n + 1 - k] + (acum[c][k:] - acum[c][:n + 1 - k]) + pen
            m = cand < mejor
            mejor[m], cual[m] = cand[m], k
        D = mejor
        atras.append(cual)
    idx = np.zeros(n, int)
    t = n
    if D[n] >= INF:   # más fonemas que cuadros: reparto parejo
        return fon, (np.arange(n) * len(fon) // n)
    for j in range(len(fon) - 1, -1, -1):
        k = atras[j][t]
        idx[t - k:t] = j
        t -= k
    return fon, idx


def pista(texto, ruta):
    e, z = audio(ruta)
    fon = fonemas(texto)
    if not fon:
        fon = [('A', 1.0, 'v')]
    fon, idx = alinea(fon, e, z)
    s = []
    for i, j in enumerate(idx):
        forma, _, clase = fon[j]
        v = float(e[i])
        if clase == 'p' and v > 0.35:   # suena algo que el texto no dice (risa, suspiro): boca según el volumen
            forma, ab = 'A', v * 0.7
        elif clase == 'p' or v < 0.08:
            forma, ab = '-', 0.0
        elif clase == 'v':
            ab = 0.35 + 0.65 * v
        elif clase == 'm':
            ab = 0.0
        else:
            ab = 0.25 + 0.5 * v
        s.append(forma + str(int(round(min(1, ab) * 9))))
    return ''.join(s)


def main():
    voces = json.load(open('audio/voces/voces.json', encoding='utf-8'))
    try:
        antes = json.load(open('audio/voces/labios.json'))
    except (OSError, ValueError):
        antes = {}
    out = {}
    for n, (clave, vid) in enumerate(voces.items()):
        texto = clave.split('|', 1)[1]
        if vid in antes and '--todo' not in sys.argv:
            out[vid] = antes[vid]
            continue
        out[vid] = pista(texto, 'audio/voces/%s.mp3' % vid)
        if n % 100 == 0:
            print(n, len(voces))
    json.dump(out, open('audio/voces/labios.json', 'w'), separators=(',', ':'), sort_keys=True)
    print('listo', len(out))


if __name__ == '__main__':
    main()
