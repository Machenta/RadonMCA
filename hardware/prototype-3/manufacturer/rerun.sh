#!/usr/bin/env bash
# Requires KiCad 9 with libraries configured, Gerbonara, Shapely and ngspice.
set -euo pipefail
cd "$(dirname "$0")"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
/usr/bin/python3 check.py
python3 reference.py "$@"
for dir in ../A19.3 ../F6.6 ../../slcd-c3.1; do
  cp -r "$dir" "$tmp/"
  (
    cd "$tmp/${dir##*/}"
    echo "${dir##*/}"
    n=MCA
    if [[ -f Carrier.kicad_pcb ]]; then n=Carrier; fi
    kicad-cli sch erc --exit-code-violations -o e.txt "$n.kicad_sch"
    kicad-cli pcb drc --schematic-parity --all-track-errors --exit-code-violations -o d.txt "$n.kicad_pcb"
    if [[ $n == MCA ]]; then /usr/bin/python3 connectivity.py; fi
  )
done
