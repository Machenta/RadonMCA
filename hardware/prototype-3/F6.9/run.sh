set -e
cd "$(dirname "$0")"
/usr/bin/python3 build.py
/usr/bin/python3 release.py
python3 test.py
python3 hold.py
python3 power.py
python3 compare.py
sha256sum ../A19.3/A19.3-candidate.zip F6.9-candidate.zip ../../SLCD-C3.1-trial-Gerbers.zip Mouser-F6.9.csv > quote-files.sha256
