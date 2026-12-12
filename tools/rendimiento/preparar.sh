#!/usr/bin/env bash
# Baja three@0.128.0 y meshoptimizer@1.3.0 (los CDN no se alcanzan en la nube) a ~/.cache/ski-bench (o $SKI_DEPS).
set -e
D="${SKI_DEPS:-$HOME/.cache/ski-bench}"; mkdir -p "$D"; cd "$D"
[ -d three/package ] || { npm pack three@0.128.0 >/dev/null 2>&1; mkdir -p three; tar xzf three-0.128.0.tgz -C three; }
[ -d mo/package ] || { npm pack meshoptimizer@1.3.0 >/dev/null 2>&1; mkdir -p mo; tar xzf meshoptimizer-1.3.0.tgz -C mo; }
echo "dependencias en $D"
