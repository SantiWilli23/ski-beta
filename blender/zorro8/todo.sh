# hace los cuatro archivos: adulto (z) y de 14 (n), Ultra (u) y liviano (l). Deja todo en $SKI/models
cd "$(dirname "$0")"; SKI=${SKI:-$PWD/../..}
uno() { LV=$2 python3 persona.py $1 >/dev/null 2>$1$2.err && python3 arma.py $2 $SKI/models/$3.wasm $1 2>>$1$2.err | tail -1 | cut -c1-110 || cat $1$2.err; }
uno z u zorro_p & uno n u zorro_n & wait; uno z l zorro_pl & uno n l zorro_nl & wait
