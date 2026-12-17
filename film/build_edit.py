#!/usr/bin/env python3
"""Writes film/edit.json: the cut list, captions and cards. Numbers come only from numbers.json and the report JSONs."""
import json, os, datetime
H = os.path.dirname(os.path.abspath(__file__))
NUM = json.load(open(os.path.join(H, '..', 'numbers.json')))
PERS = json.load(open(os.path.join(H, '..', 'carbon', 'reports', 'githubrealfan__ninja-trader-8.json')))
PORT = json.load(open(os.path.join(H, '..', 'carbon', 'reports', 'example__backdated-portfolio.json')))
vo = json.load(open(os.path.join(H, 'audio', 'vo.json'))); tim = json.load(open(os.path.join(H, 'audio', 'vo-timing.json')))
at = {'v1': 0.3, 'v2': 9.5, 'v3': 16.4, 'v4': 24.1, 'v5': 32.6, 'v6': 52.2, 'v7': 56.6, 'v8': 71.2, 'v8b': 82.0, 'v9a': 88.4, 'v9b': 92.9, 'v10': 97.2}
h = NUM['holdout']['carbon_date']; sit = PERS['summary']['one_sitting']
mins = round((datetime.datetime.fromisoformat(sit['committed_to'].replace('Z', '+00:00')) - datetime.datetime.fromisoformat(sit['committed_from'].replace('Z', '+00:00'))).total_seconds() / 60)
nbad = PORT['summary']['impossible']
segs = [('scenes/shots_out/s1.mp4', 0, 8), ('scenes/shots_out/s2.mp4', 0, 8), ('scenes/shots_out/s3.mp4', 0, 8), ('capture/out/home.mp4', 0.8, 8), ('scenes/shots_out/s5.mp4', 0, 8), ('scenes/shots_out/s6.mp4', 0, 16),
        ('scenes/shots_out/s7.mp4', 0, 15), ('scenes/shots_out/s9.mp4', 0, 9), ('capture/out/portfolio.mp4', 3.2, 8), ('scenes/shots_out/s8.mp4', 0, 5), ('capture/out/candidate.mp4', 1.0, 3), ('scenes/shots_out/s11.mp4', 0, 8)]
E = {'total': 104.0, 'music': 'audio/music.wav', 'out': 'out/carbon-date-film.mp4', 'segments': [{'src': s, 'from': f, 'dur': d} for s, f, d in segs], 'vo': [], 'overlays': []}
for v in vo:
    E['vo'].append({'file': 'audio/vo-%s.wav' % v['id'], 'at': at[v['id']]})
    words = tim[v['id']]['words']; chunk = []
    def flush():
        if not chunk: return
        text = ' '.join(w['w'] for w in chunk).replace(' ,', ',').replace(' .', '.').replace(' :', ':').replace(" '", "'")
        lines, cur = [], ''
        for wd in text.split(' '):
            if len(cur) + len(wd) + 1 > 34 and cur: lines.append(cur); cur = wd
            else: cur = (cur + ' ' + wd).strip()
        lines.append(cur)
        E['overlays'].append({'kind': 'caption', 'lines': lines, 'from': round(at[v['id']] + chunk[0]['s'], 2), 'to': round(at[v['id']] + chunk[-1]['e'] + 0.25, 2)})
    nw = lambda ch: len([c for c in ch if c['w'][0].isalnum()])
    for i, w in enumerate(words):
        chunk.append(w)
        rest = nw(words[i + 1:])
        end_sentence = w['w'] in ('.', ':', '?')
        if (end_sentence and nw(chunk) >= 3) or (w['w'] == ',' and nw(chunk) >= 6 and rest >= 3) or (nw(chunk) >= 11 and rest >= 3):
            flush(); chunk = []
    flush()
# make caption chunks hand over cleanly
caps = [o for o in E['overlays'] if o['kind'] == 'caption']
for a, b in zip(caps, caps[1:]):
    if a['to'] > b['from']: a['to'] = b['from']
E['overlays'] += [
    {'kind': 'source', 'lines': ['Source: KnowBe4 blog, 23 July 2024'], 'from': 0.5, 'to': 15.8},
    {'kind': 'headline', 'lines': ['%d commits.' % nbad, '!One day.'], 'from': 51.6, 'to': 55.9},
    {'kind': 'source', 'lines': ['Source: The Raven File, 28 Aug 2025'], 'from': 56.8, 'to': 70.8},
    {'kind': 'headline', 'lines': ['%d commits.' % sit['commits'], '!%d minutes.' % mins], 'from': 66.4, 'to': 70.9},
    {'kind': 'headline', 'lines': ['%d of %d fakes caught' % (h['caught'], h['faked']), '%d of %d honest flagged' % (h['false_flags'], h['honest'])], 'from': 73.6, 'to': 79.9},
    {'kind': 'end', 'lines': ['Is this history as old as it looks?', 'hk-hackthehalls.fly.dev'], 'from': 99.0, 'to': 104.0},
]
heads = [o for o in E['overlays'] if o['kind'] in ('headline', 'end')]
def covered(o): return any(not (o['to'] <= hd['from'] or o['from'] >= hd['to']) for hd in heads)
E['overlays'] = [o for o in E['overlays'] if o['kind'] != 'caption' or not covered(o)]
json.dump(E, open(os.path.join(H, 'edit.json'), 'w'), indent=1)
print(len([o for o in E['overlays'] if o['kind'] == 'caption']), 'captions')
