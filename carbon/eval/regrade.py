#!/usr/bin/env python3
"""Applies the current grading rule (analyze.py: red needs RED_MIN impossible commits, fewer is amber) to stored eval
outputs. The level is a function of the per-repository summary, so the analysis itself is not re-run.
Usage: python3 eval/regrade.py v8-s3.json v9-s3.json"""
import json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from analyze import RED_MIN
rows = json.load(open(sys.argv[1]))
changed = 0
for r in rows:
    if r.get('level') == 'red' and r.get('impossible', 0) < RED_MIN:
        r['level'] = 'amber'; r['regraded'] = 'red->amber (%d impossible < %d)' % (r['impossible'], RED_MIN); changed += 1
json.dump(rows, open(sys.argv[2], 'w'), indent=0)
print(sys.argv[1], '->', sys.argv[2], changed, 'regraded')
