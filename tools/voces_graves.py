#!/usr/bin/env python3
"""Voz del protagonista con el traje oscuro: la misma voz (audio/voces/<id>.mp3 de «TÚ|…») 3 semitonos abajo,
sin cambiar la velocidad, en audio/voces/tu-oscuro/<id>.mp3. Correr desde la raíz después de grabar o regrabar
(necesita ffmpeg con rubberband); --todo rehace las que ya existen."""
import json, os, subprocess, sys
ids = [v for k, v in json.load(open('audio/voces/voces.json', encoding='utf-8')).items() if k.startswith('TÚ')]
os.makedirs('audio/voces/tu-oscuro', exist_ok=True)
for i in ids:
    src, dst = 'audio/voces/%s.mp3' % i, 'audio/voces/tu-oscuro/%s.mp3' % i
    if os.path.exists(dst) and '--todo' not in sys.argv: continue
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', src, '-af', 'rubberband=pitch=%.5f:formant=preserved:pitchq=quality' % (2 ** (-3 / 12)), '-b:a', '96k', dst], check=True)
print(len(ids))
