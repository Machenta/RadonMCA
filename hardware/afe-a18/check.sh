set -eu
mkdir -p build
g++ -std=c++17 -O3 router.cpp -o build/router
mkdir -p build/layers
python3 board.py
kicad-cli pcb drc --exit-code-violations --schematic-parity -o drc.txt MCA.kicad_pcb
kicad-cli pcb export pdf --mode-separate --layers F.Silkscreen,B.Silkscreen,F.Mask,B.Mask,F.Cu,In1.Cu,In2.Cu,B.Cu --common-layers Edge.Cuts -o build/layers MCA.kicad_pcb
pdfunite build/layers/MCA-F_Silkscreen.pdf build/layers/MCA-B_Silkscreen.pdf build/layers/MCA-F_Mask.pdf build/layers/MCA-B_Mask.pdf build/layers/MCA-F_Cu.pdf build/layers/MCA-In1_Cu.pdf build/layers/MCA-In2_Cu.pdf build/layers/MCA-B_Cu.pdf layers.pdf
