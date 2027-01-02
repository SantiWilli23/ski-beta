# todo.sh "a b c d" "u l" : arma y deja los modelos en el juego
cd /home/claude/r; export THREE_DIR=/home/claude/hb/node_modules/three
for i in $1; do for l in $2; do (python3 -W ignore build.py $l $i && python3 equipo.py $i $l >/dev/null && python3 -c "
from PIL import Image; im=Image.open('sal/${i}_$l/map.png'); im=im if '$l'=='u' else im.resize((1536,1024),Image.LANCZOS); im.save('sal/${i}_$l/map.webp',quality=86,method=4)" && node enc2.cjs sal/${i}_$l /home/claude/ski-beta/models/rival_$i$([ $l = l ] && echo l).wasm $([ $l = l ] && echo 9000) 2>&1 | tail -6) & done; done; wait
