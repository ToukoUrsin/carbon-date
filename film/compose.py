#!/usr/bin/env python3
"""Edits the Carbon Date film from rendered shots, live captures, the music and the voice. Runs in a sandbox (ffmpeg + Pillow).
Every number in captions comes from numbers.json and the report JSONs (passed through film/edit.json, which build_edit.py writes)."""
import json, os, subprocess, sys
from PIL import Image, ImageDraw, ImageFont
E = json.load(open('edit.json'))
W, H, FPS = 1920, 1080, 24
os.makedirs('/tmp/ov', exist_ok=True)
FONT = 'fonts/HankenGrotesk.ttf'; MONO = 'fonts/IBMPlexMono-Medium.ttf'
def font(path, size, wght=None):
    f = ImageFont.truetype(path, size)
    if wght:
        try: f.set_variation_by_axes([wght])
        except Exception: pass
    return f
INK = (20, 22, 26); PAPER = (251, 251, 248)
def card(text_lines, out, kind='caption', style=None):
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    if kind == 'caption' and style == 'box':
        f = font(FONT, 46, 560); y0 = H - 130 - 60 * (len(text_lines) - 1)
        tw = max(d.textlength(t, font=f) for t in text_lines)
        d.rounded_rectangle(((W - tw) / 2 - 26, y0 - 18, (W + tw) / 2 + 26, y0 + 60 * len(text_lines) + 6), 14, fill=(20, 22, 26, 225))
        for i, t in enumerate(text_lines):
            w_ = d.textlength(t, font=f); d.text(((W - w_) / 2, y0 + i * 60), t, font=f, fill=(246, 244, 238))
    elif kind == 'caption':
        # film subtitles: plain type with a soft shadow, no box over the picture
        from PIL import ImageFilter
        f = font(FONT, 48, 560); y0 = H - 110 - 62 * (len(text_lines) - 1)
        sh = Image.new('RGBA', (W, H), (0, 0, 0, 0)); ds = ImageDraw.Draw(sh)
        for i, t in enumerate(text_lines):
            tw = d.textlength(t, font=f); ds.text(((W - tw) / 2, y0 + i * 62 + 2), t, font=f, fill=(0, 0, 0, 210))
        sh = sh.filter(ImageFilter.GaussianBlur(7)); im = Image.alpha_composite(im, sh); d = ImageDraw.Draw(im)
        for i, t in enumerate(text_lines):
            tw = d.textlength(t, font=f); d.text(((W - tw) / 2, y0 + i * 62), t, font=f, fill=(246, 244, 238, 255))
    elif kind == 'headline':
        f = font(FONT, 112, 680)
        y = 120
        for t in text_lines:
            col = INK
            if t.startswith('!'): t = t[1:]; col = (196, 52, 31)
            tw = d.textlength(t, font=f); d.text(((W - tw) / 2, y), t, font=f, fill=col); y += 130
    elif kind == 'source':
        f = font(FONT, 26, 500); t = text_lines[0]; tw = d.textlength(t, font=f)
        d.text((W - 96 - tw, 64), t, font=f, fill=(170, 176, 186, 200))
    elif kind == 'end':
        f = font(FONT, 64, 600); f2 = font(MONO, 40)
        t = text_lines[0]; tw = d.textlength(t, font=f); d.text(((W - tw) / 2, H - 300), t, font=f, fill=INK)
        t = text_lines[1]; tw = d.textlength(t, font=f2); d.text(((W - tw) / 2, H - 200), t, font=f2, fill=(70, 78, 92))
    im.save(out)
# 1) video segments, all to 1920x1080 @24
segs = []
for i, s in enumerate(E['segments']):
    out = '/tmp/seg_%02d.mp4' % i
    vf = 'scale=%d:%d:flags=lanczos,fps=%d,setsar=1' % (W, H, FPS)
    if s.get('crop'):
        cx, cy, cw, ch = s['crop']
        n = max(1, int(s['dur'] * FPS))
        vf = ('crop=%d:%d:%d:%d,scale=%d:%d:flags=lanczos,fps=%d,' % (cw, ch, cx, cy, W * 2, H * 2, FPS) +
              "zoompan=z='1+0.06*on/%d':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s=%dx%d:fps=%d,setsar=1" % (n, W, H, FPS))
    if s.get('zoom'):
        z = s['zoom']; vf = 'scale=%d:%d:flags=lanczos,zoompan=z=\'min(1+%f*on/(%d),%f)\':x=\'iw/2-(iw/zoom/2)\':y=\'ih/2-(ih/zoom/2)\':d=1:s=%dx%d:fps=%d,setsar=1' % (W * 2, H * 2, z - 1, int(s['dur'] * FPS), z, W, H, FPS)
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-ss', str(s.get('from', 0)), '-i', s['src'], '-t', str(s['dur']), '-vf', vf, '-an', '-c:v', 'libx264', '-crf', '15', '-pix_fmt', 'yuv420p', out], check=True)
    segs.append(out)
open('/tmp/list.txt', 'w').write(''.join("file '%s'\n" % p for p in segs))
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', '/tmp/list.txt', '-c', 'copy', '/tmp/video.mp4'], check=True)
# 2) overlays
inputs = ['-i', '/tmp/video.mp4']; chain = '[0:v]'; filt = []; k = 1
for j, o in enumerate(E['overlays']):
    p = '/tmp/ov/o%02d.png' % j; card(o['lines'], p, o['kind'], o.get('style')); inputs += ['-loop', '1', '-t', str(E['total']), '-i', p]
    nxt = '[v%d]' % k
    filt.append('%s[%d:v]overlay=0:0:enable=\'between(t,%.2f,%.2f)\'%s' % (chain, k, o['from'], o['to'], nxt)); chain = nxt; k += 1
# 3) audio: music bed ducked under the voice, voice lines placed at their times
ai = k; inputs += ['-i', E['music']]
vo_idx = []
for v in E['vo']:
    inputs += ['-i', v['file']]; vo_idx.append((k + 1 + len(vo_idx), v['at']))
amix = []
for idx, at in vo_idx:
    filt.append('[%d:a]adelay=%d|%d,apad[a%d]' % (idx, int(at * 1000), int(at * 1000), idx)); amix.append('[a%d]' % idx)
filt.append('%samix=inputs=%d:normalize=0,atrim=0:%.2f[vo]' % (''.join(amix), len(amix), E['total']))
filt.append('[vo]asplit=2[vo1][vo2]')
filt.append('[%d:a]atrim=0:%.2f,volume=0.55[mus]' % (ai, E['total']))
filt.append('[mus][vo1]sidechaincompress=threshold=0.03:ratio=8:attack=20:release=400[duck]')
filt.append('[duck][vo2]amix=inputs=2:normalize=0,loudnorm=I=-14:TP=-2:LRA=11,alimiter=limit=0.79:level=false[aout]')
cmd = ['ffmpeg', '-y', '-loglevel', 'error'] + inputs + ['-filter_complex', ';'.join(filt), '-map', chain, '-map', '[aout]', '-t', str(E['total']),
       '-c:v', 'libx264', '-crf', '17', '-preset', 'slow', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', E['out']]
subprocess.run(cmd, check=True)
print('wrote', E['out'])
