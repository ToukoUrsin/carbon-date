#!/bin/sh
# Clone candidate faker tools and dump their small source files for reading (exploration step).
out=tools_dump.txt; : > $out
for t in fenrir2608/goGreen rixx/git-backdate Almas-Ali/fake-git-history TangoMan75/commitator jameskaois/hack-github-contribution-graph TomerRon/git-committee liamarguedas/GitHub-Filler esjeon/github-fake-contrib mappum/gitbanner aljazst/github-contributions-generator lordofwizard/fakehub VishalChavan7/commit-activity-generator; do
  d=/tmp/tools/$(echo $t | tr / _); git clone -q https://github.com/$t.git $d || { echo "=== $t CLONE FAILED" >> $out; continue; }
  echo "=== TOOL $t HEAD $(git -C $d rev-parse HEAD) commits $(git -C $d rev-list --count HEAD)" >> $out
  git -C $d ls-files >> $out
  for f in $(git -C $d ls-files | grep -Ev '\.(png|jpg|gif|svg|lock|ico)$|package-lock|data.json'); do
    s=$(wc -c < $d/$f); if [ $s -lt 12000 ]; then echo "--- FILE $t/$f" >> $out; cat $d/$f >> $out; echo >> $out; fi
  done
done
