#!/usr/bin/env python3
"""Hace las tres versiones graves (baja de a poco) de la voz del protagonista («TÚ|…» en audio/voces/voces.json):
audio/voces/tu/<id>.mp3 (capítulos 1 y 2), tu-medio (capítulos 3 y 4) y tu-final (desde el día de la Copa y la helada).
Baja el tono sin frenar el habla. Correr desde la raíz después de grabar o regrabar; --todo rehace las que ya existen."""
import json, os, subprocess, sys
VERSIONES = {'tu': (-2.0, 'shifted'), 'tu-medio': (-3.5, 'shifted'), 'tu-final': (-5.0, 'preserved')}   # semitonos, formantes
ids = [v for k, v in json.load(open('audio/voces/voces.json', encoding='utf-8')).items() if k.startswith('TÚ|')]
for carpeta, (st, formantes) in VERSIONES.items():
    os.makedirs('audio/voces/' + carpeta, exist_ok=True)
    for i in ids:
        src, dst = 'audio/voces/%s.mp3' % i, 'audio/voces/%s/%s.mp3' % (carpeta, i)
        if os.path.exists(dst) and '--todo' not in sys.argv: continue
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', src, '-af', 'rubberband=pitch=%.5f:formant=%s:pitchq=quality' % (2 ** (st / 12), formantes), '-b:a', '96k', dst], check=True)
    print(carpeta, len(ids))
