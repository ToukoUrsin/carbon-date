#!/bin/bash
# development check on repos chosen before the test set existed (spike repos), plus two synthetic fakes
set -u
cd "$(dirname "$0")"
mkdir -p work out
for r in typicode/json-server remy/nodemon pallets/click spf13/cobra BurntSushi/ripgrep; do
  n=$(echo $r | tr / _)
  [ -d work/$n ] || git clone -q --filter=blob:none --no-checkout https://github.com/$r work/$n
  python3 ../analyze.py work/$n --out out/$n.json > out/$n.txt 2>/dev/null; echo "== $r"; python3 -c "import json;s=json.load(open('out/$n.json'))['summary'];print({k:s[k] for k in ('commits','datable','impossible','own_change','rebased_notes','one_sitting','level','pins','pins_dated','toolchain_facts','seconds')})"
done
# synthetic fake 1: today's express app committed with 2019 dates (both dates)
rm -rf work/fake1 && mkdir work/fake1 && cd work/fake1 && git init -q && npm init -y >/dev/null && npm i express@4.21.2 --silent >/dev/null 2>&1 && rm -rf node_modules
git add -A && GIT_AUTHOR_DATE=2019-03-14T10:00:00Z GIT_COMMITTER_DATE=2019-03-14T10:00:00Z git -c user.name=x -c user.email=x@x commit -qm init && cd ../..
python3 ../analyze.py work/fake1 --out out/fake1.json >/dev/null 2>&1; echo "== fake1 (both dates 2019)"; python3 -c "import json;r=json.load(open('out/fake1.json'));print(r['summary']['level'], r['rows'][0].get('floor'))"
# synthetic fake 2: a real faker tool on an empty repo (author dates only)
rm -rf work/fake2 && mkdir work/fake2 && cd work/fake2 && git init -q && git config user.name x && git config user.email x@x && npx --yes fake-git-history@latest --frequency 30 --distribution uniform --startDate 2021/01/01 --endDate 2024/12/31 >/dev/null 2>&1; cd ../..
python3 ../analyze.py work/fake2 --out out/fake2.json >/dev/null 2>&1; echo "== fake2 (fake-git-history)"; python3 -c "import json;s=json.load(open('out/fake2.json'))['summary'];print(s['level'], s['commits'], s['one_sitting'])"
