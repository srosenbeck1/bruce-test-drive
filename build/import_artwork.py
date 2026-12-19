"""Import the supplied artwork (FileQuickLook.zip): one vector PDF per design plus transparent PNGs of it in its main
colours and in alternative colourways. Matches each PNG to its PDF by shape, takes the PNG whose colours match the PDF
as the main one, orders designs per school and sport, and writes app/img/art, app/downloads and the catalog data.
Usage: python3 import_artwork.py <folder with the unzipped files>"""
import sys, os, re, glob, json, shutil, subprocess, collections
import numpy as np
from PIL import Image
SRC = sys.argv[1]; APP = '/home/claude/ql3/app/'; TMP = '/tmp/qlimport/'
os.makedirs(TMP, exist_ok=True)
ts = lambda f: re.search(r'(\d{8}-\d{6})', os.path.basename(f)).group(1)
S = 256
def load(p):
    return np.asarray(Image.open(p).convert('RGBA').resize((S, S), Image.LANCZOS)).astype(np.float32) / 255
def comp(x): a = x[:, :, 3:]; return x[:, :, :3] * a + (239 / 255) * (1 - a)
def iou(a, b): A = a > .35; B = b > .35; return (A & B).sum() / max(1, (A | B).sum())

pdfs = sorted(glob.glob(SRC + '/*.pdf'), key=ts)
R = {}
for f in pdfs:
    out = TMP + os.path.basename(f)[:-4]
    if not os.path.exists(out + '.png'): subprocess.run(['pdftocairo', '-png', '-transp', '-singlefile', '-scale-to', str(S), f, out], check=True)
    R[f] = load(out + '.png')
# the same design exported twice: keep one
uniq = []
for f in pdfs:
    if any(np.abs(R[f] - R[g]).mean() < .004 for g in uniq): continue
    uniq.append(f)
pngs = sorted(glob.glob(SRC + '/*.png'), key=ts)
groups = collections.defaultdict(list)
for p in pngs:
    x = load(p); best = max(uniq, key=lambda f: iou(x[:, :, 3], R[f][:, :, 3]))
    groups[best].append((float(np.abs(comp(x) - comp(R[best])).mean()), p))
# school by export session, sport by order (11 per sport)
def school_of(f):
    t = ts(f)[9:]
    return 'colfax' if t < '130000' else ('moscow' if t < '151000' else 'grand-oaks')
EXCLUDE = {'white-20261218-122027'}   # Colfax's 12th baseball design (plate burst): the other schools don't have it
designs = collections.defaultdict(list)
for f in uniq:
    if os.path.basename(f)[:-4] in EXCLUDE: continue
    designs[school_of(f)].append(f)
SPORTS = [('basketball', 'bb'), ('football', 'fb'), ('baseball', 'bs')]
os.makedirs(APP + 'img/art', exist_ok=True)   # delete img/art first to rebuild every image
shutil.rmtree(APP + 'img/ink', ignore_errors=True)
for s in designs: shutil.rmtree(APP + 'downloads/' + s, ignore_errors=True); os.makedirs(APP + 'downloads/' + s)
def palette(im):   # the colours printed, with their share of the ink
    a = np.asarray(im.convert('RGBA')).reshape(-1, 4).astype(np.float64)
    w = a[:, 3] / 255; keep = w > .5; px = a[keep, :3]; w = w[keep]
    q = (px // 16).astype(np.int64); key = q[:, 0] * 256 + q[:, 1] * 16 + q[:, 2]
    uk, inv = np.unique(key, return_inverse=True)
    tot = np.bincount(inv, w); col = np.stack([np.bincount(inv, w * px[:, c]) for c in range(3)], 1) / tot[:, None]
    T = tot.sum(); out = []
    for k in np.argsort(-tot):
        if tot[k] / T < .01: break
        out.append(['#%02x%02x%02x' % tuple(int(round(x)) for x in col[k]), round(float(tot[k] / T), 3)])
    return out
templates = collections.OrderedDict(); report = []
for school, fs in designs.items():
    assert len(fs) == 33, (school, len(fs))
    for i, f in enumerate(fs):
        sport, code = SPORTS[i // 11]; tid = f'{code}{i % 11 + 1:02d}'
        g = sorted(groups[f])
        variants = []
        for n, (d, p) in enumerate(g):
            base = f'{school}-{tid}-{n}'
            # One 1000px image per colourway (an artifact holds at most 512 files, so no separate small/large copies).
            out = APP + f'img/art/{base}.webp'
            if not os.path.exists(out):
                Image.open(p).convert('RGBA').resize((1000, 1000), Image.LANCZOS).save(out, quality=86, method=4)
            sm = Image.open(out).resize((480, 480), Image.LANCZOS)
            variants.append({'sm': f'img/art/{base}.webp', 'lg': f'img/art/{base}.webp', 'colors': palette(sm), 'source': os.path.basename(p)})
        shutil.copy(f, APP + f'downloads/{school}/{tid}.pdf')
        t = templates.setdefault(tid, {'id': tid, 'sport': sport, 'art': {}})
        t['art'][school] = {'pdf': f'{school}/{tid}.pdf', 'source': os.path.basename(f), 'variants': variants}
        report.append([school, sport, tid, os.path.basename(f), g[0][1].split('/')[-1], len(g) - 1])
json.dump(list(templates.values()), open(TMP + 'templates.json', 'w'))
with open('/home/claude/ql3/ARTWORK-IMPORT.csv', 'w') as fh:
    fh.write('school,sport,template,vector file (PDF),main PNG,alternative colourways\n')
    for r in report: fh.write(','.join(map(str, r)) + '\n')
print(len(templates), 'templates;', sum(len(t['art']) for t in templates.values()), 'designs')
