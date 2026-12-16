#!/bin/bash
set -e
cd "$(dirname "$0")/.."
[ -f reports/examples.json ] || python3 make_seeds.py
cd ../web && npm install --silent --no-audit --no-fund && npm run build 2>&1 | tail -8 && cd ../carbon
mkdir -p dev/shots
CARBON_WEB=../web/dist python3 server.py > /tmp/server.log 2>&1 &
SP=$!
sleep 2
python3 dev/shots.py http://localhost:8080 || cat /tmp/server.log
kill $SP
rm -rf ../web/node_modules
