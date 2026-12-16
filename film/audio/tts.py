import json, numpy as np, soundfile as sf
from kokoro import KPipeline
vo = json.load(open('vo.json'))
p = KPipeline(lang_code='a', repo_id='hexgrad/Kokoro-82M')
out = {}
for v in vo:
    audio, words, off = [], [], 0.0
    for r in p(v['text'], voice='am_michael', speed=1.05):
        a = r.audio.numpy() if hasattr(r.audio, 'numpy') else np.asarray(r.audio)
        for t in (r.tokens or []):
            if t.start_ts is not None and t.text.strip():
                words.append({'w': t.text, 's': round(off + t.start_ts, 3), 'e': round(off + (t.end_ts or t.start_ts), 3)})
        audio.append(a); off += len(a) / 24000
    audio = np.concatenate(audio)
    sf.write('vo-%s.wav' % v['id'], audio, 24000)
    out[v['id']] = {'dur': round(len(audio) / 24000, 2), 'words': words}
    print(v['id'], out[v['id']]['dur'], len(words), flush=True)
json.dump(out, open('vo-timing.json', 'w'), indent=1)
