"""Turns the rendered frames into the pictures of the site.
python3 making/pack.py FRAMES [only names ...]      needs pillow (with avif) and numpy

FRAMES holds site/ and dark/ (one folder of PNGs per object, plus lampbeam/) and hero17/ and heron/.
Shadows fade out before the edge, the empty border is cut off, and the place of each cut is written into walk.js."""
import base64
import glob
import io
import json
import os
import re
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(HERE, '..', 'site')
ART = os.path.join(SITE, 'art', '1')
SETS = {'l': dict(size=840, hero=1920, q=47, step=1), 's': dict(size=600, hero=1200, q=42, step=1.5)}
POSTER = dict(beads=.5, sandglass=.5, tin=1, specimen=1, lamp=1, rooms=.8, year=1, hero=.31)
QUALITY = dict(sandglass=-5, hero=1)


def ease(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def mask(w, h, left, right, top, bottom):
    x, y = np.arange(w) / w, np.arange(h) / h
    f = lambda v, a, b: np.minimum(ease(v / a) if a else np.ones_like(v), ease((1 - v) / b) if b else np.ones_like(v))
    return (np.ones((h, w)) * f(x, left, right)[None, :]) * (np.ones((h, w)) * f(y, top, bottom)[:, None])


def load(path, beam, name):
    a = np.asarray(Image.open(path).convert('RGBA')).astype(np.float32) / 255
    rgb, al = a[..., :3], a[..., 3]
    if '/heron/' in path:
        rgb = rgb * 1.2            # the wide picture is lit from far away; bring it up to the single ones
    if beam and os.path.exists(beam):
        # the lamp's light lies on the table, over the shadow; the object has cut itself out of it
        b = np.asarray(Image.open(beam).convert('RGB')).astype(np.float32).max(-1) / 255
        l = np.minimum(1 - np.exp(-b * 1.7), .8)
        if name == 'lamp' and l.sum() > 1:
            # let the pool of light end in a soft oval, well inside the picture
            yy, xx = np.mgrid[0:l.shape[0], 0:l.shape[1]] / l.shape[0]
            cx, cy = (l * xx).sum() / l.sum() - .03, (l * yy).sum() / l.sum() - .02
            l = l * np.exp(-(((xx - cx) / .235) ** 2 + ((yy - cy) / .125) ** 2) ** 1.5)
        o = l + al * (1 - l)
        rgb = (np.array([1, .80, .50], np.float32) * l[..., None] + rgb * (al * (1 - l))[..., None]) / np.maximum(o, 1e-6)[..., None]
        al = o
    h, w = al.shape
    al = al * (mask(w, h, 0, 0, .02, .12) if name == 'hero' else mask(w, h, .04, dict(lamp=.10, year=.05).get(name, .30), .04, .14 if name != 'lamp' else .06))
    # very faint shadow turns into visible contour lines: bend it down to nothing
    lo = al * 255
    al = np.where(lo < 47, lo * np.clip((lo - 5) / 42, 0, 1) ** .8, lo) / 255
    rgb = rgb * np.clip(al / .06, 0, 1)[..., None]          # no noise hiding where nothing is seen
    return Image.fromarray((np.dstack([np.clip(rgb, 0, 1), al]) * 255).round().astype('uint8'))


def small(im, width):
    if im.width == width:
        return im
    # premultiplied, so that no dark fringe appears at the edges
    return im.convert('RGBa').resize((width, round(im.height * width / im.width)), Image.LANCZOS).convert('RGBA')


def save(job):
    path, beam, name, width, box, out, q = job
    im = small(load(path, beam, name), width)
    if box is None:
        a = np.asarray(im)[..., 3] > 2
        ys, xs = np.where(a.any(1))[0], np.where(a.any(0))[0]
        return int(xs[0]), int(ys[0]), int(xs[-1]) + 1, int(ys[-1]) + 1, im.width, im.height
    im = im.crop(box)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    if out.endswith('.avif'):
        im.save(out, 'AVIF', quality=q, speed=4)
    else:
        im.save(out, 'WEBP', quality=q, alpha_quality=90, method=6)
    return os.path.getsize(out)


def main(frames, only):
    js = open(os.path.join(SITE, 'walk.js'), encoding='utf-8').read()
    css = open(os.path.join(SITE, 'style.css'), encoding='utf-8').read()
    place = json.loads(re.search(r'/\*box\*/const BOX = (.*?);/\*end\*/', js, re.S).group(1))
    glimpse = dict(re.findall(r'^(.*\.blank)\{background-image:(.*?)\}$', css, re.M))
    pool = ProcessPoolExecutor(4)
    for name in only or POSTER:
        src = {'day': 'hero17' if name == 'hero' else 'site/' + name, 'night': 'heron' if name == 'hero' else 'dark/' + name}
        files = {t: sorted(f for f in glob.glob(f'{frames}/{d}/*.png') if 'beam' not in f) for t, d in src.items()}

        def beam(t, f):
            if name == 'hero':
                return f'{os.path.dirname(f)}/beam.png'
            return f'{frames}/{"site" if t == "day" else "dark"}/lampbeam/{os.path.basename(f)}' if name == 'lamp' else None
        for s, o in SETS.items():
            width = o['hero'] if name == 'hero' else o['size']
            n = len(files['day'])
            m = n if s == 'l' or name in ('hero', 'beads') else round(n / o['step'])
            pick = [round(i * (n - 1) / (m - 1)) for i in range(m)]
            q = o['q'] + QUALITY.get(name, 0)
            # one box for day and night, so that they fade into each other exactly
            boxes = list(pool.map(save, [(files[t][i], beam(t, files[t][i]), name, width, None, None, 0) for t in files for i in pick], chunksize=4))
            W, H = boxes[0][4:]
            box = (min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes))
            place.setdefault(s, {})[name] = dict(n=m, W=W, H=H, x=box[0], y=box[1])
            jobs = []
            for t in files:
                for k, i in enumerate(pick):
                    f = files[t][i]
                    jobs.append((f, beam(t, f), name, width, box, f'{ART}/{t}/{s}/{name}/{k:02d}.avif', q))
                still = files[t][round(POSTER[name] * (n - 1))]
                jobs.append((still, beam(t, still), name, width, (0, 0, W, H), f'{ART}/{t}/{s}/{name}.webp', 74))
                if name == 'lamp':
                    jobs.append((files[t][0], None, name, width, (0, 0, W, H), f'{ART}/{t}/{s}/dark-lamp.webp', 74))
            sizes = list(pool.map(save, jobs, chunksize=2))
            strip = sum(z for z, j in zip(sizes, jobs) if j[5].endswith('avif')) // 2
            print(f'{name:10} {s}  {m} frames  {strip // 1024} KB a strip, day or night', flush=True)
        if name != 'hero':
            for t in files:
                b = io.BytesIO()
                small(load(files[t][0], None, name), 30).save(b, 'WEBP', quality=30, alpha_quality=40, method=6)
                sel = f'{"[data-lights=off] " if t == "night" else ""}.thing[data-art={name}].blank'
                glimpse[sel] = f'url(data:image/webp;base64,{base64.b64encode(b.getvalue()).decode()})'
    js = re.sub(r'/\*box\*/.*?/\*end\*/', lambda _: '/*box*/const BOX = ' + json.dumps(place, separators=(',', ':')) + ';/*end*/', js, flags=re.S)
    css = css[:css.index('/*blanks*/')] + '/*blanks*/\n' + '\n'.join(f'{k}{{background-image:{v}}}' for k, v in sorted(glimpse.items(), key=lambda kv: 'lights' in kv[0])) + '\n'
    open(os.path.join(SITE, 'walk.js'), 'w', encoding='utf-8').write(js)
    open(os.path.join(SITE, 'style.css'), 'w', encoding='utf-8').write(css)


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2:])
