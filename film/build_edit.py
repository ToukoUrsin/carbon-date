#!/usr/bin/env python3
"""Writes film/edit.json: the cut list, captions and cards. Numbers come only from numbers.json and the report JSONs."""
import json, os, datetime
H = os.path.dirname(os.path.abspath(__file__))
NUM = json.load(open(os.path.join(H, '..', 'numbers.json')))
PERS = json.load(open(os.path.join(H, '..', 'carbon', 'reports', 'githubrealfan__ninja-trader-8.json')))
PORT = json.load(open(os.path.join(H, '..', 'carbon', 'reports', 'example__backdated-portfolio.json')))
vo = json.load(open(os.path.join(H, 'audio', 'vo.json'))); tim = json.load(open(os.path.join(H, 'audio', 'vo-timing.json')))
at = {'v1': 0.3, 'v2': 9.6, 'v3': 16.4, 'v4': 23.4, 'v5': 32.0, 'v6': 46.5, 'v7': 55.5, 'v8': 73.9, 'v9a': 90.6, 'v9b': 94.4, 'v10': 99.6}
h = NUM['holdout']['carbon_date']; sit = PERS['summary']['one_sitting']
mins = round((datetime.datetime.fromisoformat(sit['committed_to'].replace('Z', '+00:00')) - datetime.datetime.fromisoformat(sit['committed_from'].replace('Z', '+00:00'))).total_seconds() / 60)
nbad = PORT['summary']['impossible']
S = 'scenes/v2/'
S5 = 'scenes/v5/'   # v5 world (desk, window, lamp, no type in the scene); a shot not rendered there yet falls back to v2
segs = [(S5 + 'a1.mp4', 0, 5), (S5 + 'a2.mp4', 0, 4), (S5 + 'a3.mp4', 0, 6), (S5 + 'b1.mp4', 0, 4), (S5 + 'b2.mp4', 0, 3),
        (S5 + 'l1.mp4', 0, 9), (S5 + 'c1.mp4', 0, 4), (S5 + 'c2.mp4', 0, 4), (S5 + 'd1.mp4', 0, 7), (S5 + 'd2.mp4', 0, 5),
        (S + 'l2.mp4', 0, 4), (S5 + 'e1.mp4', 0, 4), (S + 'l0.mp4', 0, 5), (S5 + 'e2.mp4', 0, 6), (S5 + 'e3.mp4', 0, 4),
        (S5 + 'f1.mp4', 0, 9), (S5 + 'f2.mp4', 0, 7), (S5 + 'g1.mp4', 0, 4), (S + 'l3.mp4', 0, 5), (S5 + 'h1.mp4', 0, 5)]
segs = [((p if not p.startswith(S5) or os.path.exists(os.path.join(H, p)) else p.replace(S5, S)), a, b) for p, a, b in segs]
QUIET = []   # in-world headlines say it; no caption on top
E = {'total': 104.0, 'music': 'audio/music.wav', 'out': 'out/carbon-date-film.mp4', 'segments': [dict({'src': x[0], 'from': x[1], 'dur': x[2]}, **({'crop': x[3]} if len(x) > 3 else {})) for x in segs], 'vo': [], 'overlays': []}
for v in [v for v in vo if v['id'] in at]:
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
        if w['w'] in ('.', ',', ':', ';', '?', '!') and not chunk and E['overlays'] and E['overlays'][-1]['kind'] == 'caption':
            E['overlays'][-1]['lines'][-1] += w['w']; continue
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
    {'kind': 'source', 'lines': ['Source: The Raven File, 28 Aug 2025; github.com'], 'from': 55.5, 'to': 70.0},
    {'kind': 'source', 'lines': ['Test sets: testset3/ and testset4/ in the repository'], 'from': 74.0, 'to': 89.0},
]
heads = [o for o in E['overlays'] if o['kind'] in ('headline', 'end')]
def covered(o): return any(not (o['to'] <= hd['from'] or o['from'] >= hd['to']) for hd in heads)
E['overlays'] = [o for o in E['overlays'] if o['kind'] != 'caption' or not (covered(o) or any(not (o['to'] <= a or o['from'] >= b) for a, b in QUIET))]
json.dump(E, open(os.path.join(H, 'edit.json'), 'w'), indent=1)
# captions over a laptop page keep a box (the page is a page anyway); over pictures they are plain subtitles
t, spans = 0.0, []
for sg in E['segments']:
    if os.path.basename(sg['src']).startswith('l'): spans.append((t, t + sg['dur']))
    t += sg['dur']
for o in E['overlays']:
    if o['kind'] == 'caption' and sum(max(0, min(o['to'], b) - max(o['from'], a)) for a, b in spans) > 0.5 * (o['to'] - o['from']): o['style'] = 'box'
json.dump(E, open(os.path.join(H, 'edit.json'), 'w'), indent=1)
print(len([o for o in E['overlays'] if o['kind'] == 'caption']), 'captions')
