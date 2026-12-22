# todo.sh "ids" "vistas"
for i in $1; do (python3 cabeza.py $i | grep -v '^$' >/dev/null && python3 pinta.py $i && python3 arma.py $i $2 2>&1 | grep -E "Error|error|line|GLB") & done; wait
