#!/bin/sh
# Run inside the E2B sandbox: install tools, then build the bundles.
set -e
cd "$(dirname "$0")"
sudo apt-get -qq update >/dev/null 2>&1 || true
sudo DEBIAN_FRONTEND=noninteractive apt-get -qq install -y faketime jq >/dev/null 2>&1
pip install --quiet --break-system-packages git-filter-repo 2>/dev/null || pip install --quiet git-filter-repo
git --version; faketime -f '@2020-01-01 00:00:00' date; command -v git-filter-repo
python3 build_constructed2.py "$@"
