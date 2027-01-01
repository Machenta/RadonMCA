set -eu
cd "$(dirname "$0")"
python3 audit.py >audit.txt
