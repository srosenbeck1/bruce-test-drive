"""Blank garment mockups from the commercial's flat-lay photo (img/cc.webp).
Steps: separate the garment from the floor, remove the print and rebuild the fabric (smooth fill + matched grain),
soften the sunlight (T-shirt), mirror the T-shirt's complete half (its right sleeve is under the hoodie).
Output: img/products/<id>.webp — grayscale shading (200 = flat fabric) with the garment as alpha."""
import cv2, numpy as np, json
SRC = '/home/claude/project/img/cc.webp'; OUT = '/home/claude/ql2/app/img/products/'
im = cv2.cvtColor(cv2.imread(SRC)[:, :, :3], cv2.COLOR_BGR2RGB).astype(np.float32)
L = im.mean(2); S = (im.max(2) - im.min(2)) / (im.max(2) + 1)
rng = np.random.default_rng(3)
def nconv(v, keep, sigma):
    """smooth fill from the surrounding fabric; falls back to wider radii where a hole is large"""
    k = keep.astype(np.float32); out = None
    for sg in (sigma, sigma * 3, sigma * 9):
        num, den = cv2.GaussianBlur(v * k, (0, 0), sg), cv2.GaussianBlur(k, (0, 0), sg)
        est = num / np.maximum(den, 1e-6); ok = np.clip(den / .15, 0, 1)
        out = est if out is None else out * okp + est * (1 - okp)
        okp = ok if out is est else np.maximum(okp, ok)
    return out
def largest(m):
    n, lab, st, _ = cv2.connectedComponentsWithStats(m.astype(np.uint8), 8); return (lab == 1 + np.argmax(st[1:, cv2.CC_STAT_AREA])).astype(np.uint8)
def fill_holes(m):
    ff = m.copy(); cv2.floodFill(ff, None, (0, 0), 2); m = m.copy(); m[ff == 0] = 1; return m
EL = lambda k: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))
def smooth(m):   # soften stair-steps along the outline
    return (cv2.GaussianBlur(m.astype(np.float32), (0, 0), 2.2) > .5).astype(np.uint8)
def mask(box, lo, extra=None, open_k=7):
    x0, y0, x1, y1 = box; l, s = L[y0:y1, x0:x1], S[y0:y1, x0:x1]
    m = ((l > lo) & (s < .2)).astype(np.uint8)
    if extra is not None: m |= extra
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, EL(open_k))
    return smooth(fill_holes(largest(cv2.morphologyEx(m, cv2.MORPH_CLOSE, EL(9)))))
def deprint(box, m, pbox, sat):
    x0, y0, x1, y1 = box; l, s = L[y0:y1, x0:x1].copy(), S[y0:y1, x0:x1]
    base = cv2.medianBlur(np.clip(l, 0, 255).astype(np.uint8), 41).astype(np.float32)
    ink = np.zeros_like(m); p = slice(pbox[1] - y0, pbox[3] - y0), slice(pbox[0] - x0, pbox[2] - x0)
    ink[p] = ((s[p] > sat) | (l[p] < base[p] - 14)).astype(np.uint8)
    ink = cv2.dilate(ink, np.ones((9, 9), np.uint8)) & m
    keep = (m == 1) & (ink == 0)
    grain_sd = np.std((l - cv2.GaussianBlur(l, (0, 0), 2.5))[keep])
    grain = cv2.GaussianBlur(rng.standard_normal(l.shape).astype(np.float32), (0, 0), .8); grain *= grain_sd / grain.std()
    fill = nconv(l, keep, 10) + grain
    w = cv2.GaussianBlur(ink.astype(np.float32), (0, 0), 3)
    return l * (1 - w) + fill * w, keep
def save(name, shade, m, scale=1.5, pad=30):
    ys, xs = np.where(m > 0); y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    shade, m = shade[y0:y1, x0:x1], m[y0:y1, x0:x1]; H, W = shade.shape
    cs = np.ones((H + 2 * pad, W + 2 * pad), np.float32); ca = np.zeros_like(cs)
    cs[pad:pad + H, pad:pad + W] = shade; ca[pad:pad + H, pad:pad + W] = cv2.GaussianBlur(m.astype(np.float32), (0, 0), .8)
    bs = cv2.resize(cs, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC); ba = np.clip(cv2.resize(ca, None, fx=scale, fy=scale), 0, 1)
    A = (ba * 255).astype(np.uint8)
    # shadows (multiplied over the garment colour) and highlights (screened on top), garment shape in alpha
    sh = np.clip(np.minimum(bs, 1) * 255, 0, 255).astype(np.uint8)
    li = np.clip((bs - 1) * 255 * 2.2, 0, 255).astype(np.uint8)
    for part, g in (('shade', sh), ('light', li)):
        cv2.imwrite(OUT + f'{name}-{part}.webp', cv2.cvtColor(np.dstack([g, g, g, A]), cv2.COLOR_RGBA2BGRA), [cv2.IMWRITE_WEBP_QUALITY, 92])
    return dict(x0=int(x0) - pad, y0=int(y0) - pad, scale=scale, w=int(bs.shape[1]), h=int(bs.shape[0]))

# ---------------- T-shirt ----------------
TB = (0, 170, 640, 900); AX = 325
pr = np.zeros((TB[3] - TB[1], TB[2] - TB[0]), np.uint8); pr[320 - TB[1]:600 - TB[1], 215 - TB[0]:470 - TB[0]] = 1
mt = mask(TB, 150, pr)
mt[:, AX - TB[0]:] = 0                                   # keep the complete left half
lt, keep = deprint(TB, mt, (210, 320, 470, 605), .13)
broad = nconv(lt, keep & (mt == 1), 40); flat = lt / np.maximum(broad, 1) * np.median(broad[mt == 1]) ** 1 * (broad / np.median(broad[mt == 1])) ** .08
shade = flat / np.median(flat[keep & (mt == 1)])
half = shade[:, :AX - TB[0]]; mh = mt[:, :AX - TB[0]]
tee = np.hstack([half, half[:, ::-1]]); tm = np.hstack([mh, mh[:, ::-1]])
a = half.shape[1]; band = slice(a - 26, a + 26); w8 = (1 - np.abs(np.arange(-26, 26)) / 26)[None, :]
tee[:, band] = tee[:, band] * (1 - w8) + cv2.GaussianBlur(tee, (0, 0), 3.5)[:, band] * w8
# keep the folds but calm the sunlight streaks: gentler detail, smoothed mid-tones
soft = cv2.bilateralFilter(tee.astype(np.float32), 11, .06, 9)
tee = 1 + (cv2.GaussianBlur(soft, (0, 0), 4) - 1) * .46 + (tee - soft) * .32
# a clean hem and outline: close small notches left by the shadow under the hem
from scipy.ndimage import median_filter
cols = np.where(tm.any(0))[0]; Hh = tm.shape[0]
low = np.array([Hh - 1 - np.argmax(tm[::-1, c] > 0) for c in range(tm.shape[1])], np.float32)   # lowest garment pixel per column
row = tm[int(Hh * .82)]; xs = np.where(row > 0)[0]
body = np.zeros(tm.shape[1], bool); body[xs.min() + 2:xs.max() - 1] = True   # the torso's width, measured just above the hem
prof = low.copy(); prof[body] = cv2.GaussianBlur(median_filter(low, 61)[None, :].astype(np.float32), (0, 0), 9)[0][body]
for c in np.where(body)[0]:
    tm[int(prof[c]) + 1:, c] = 0; tm[int(Hh * .7):int(prof[c]) + 1, c] = np.maximum(tm[int(Hh * .7):int(prof[c]) + 1, c], 1)
tm = smooth(fill_holes(largest(tm)))
studio = np.linspace(1.02, .97, tee.shape[0])[:, None]
info = {'tee': {**save('tee', tee * studio, tm), 'src': [TB[0], TB[1]], 'mirrorAxis': AX}}
# ---------------- Hoodie ----------------
HB = (515, 22, 1192, 915)
x0, y0, x1, y1 = HB
l, sat = L[y0:y1, x0:x1], S[y0:y1, x0:x1]
gc = np.full(l.shape, cv2.GC_PR_FGD, np.uint8)
gc[:, :8] = gc[:, -8:] = cv2.GC_BGD; gc[-8:, :] = cv2.GC_BGD; gc[:4, :] = cv2.GC_BGD
gc[(l > 226) & (np.arange(x0, x1)[None, :] < 600)] = cv2.GC_BGD      # the white T-shirt sleeve on the left
gc[sat > .25] = cv2.GC_BGD                                          # the yellow court line
gc[l < 55] = cv2.GC_PR_BGD
gc[300 - y0:820 - y0, 620 - x0:1100 - x0] = cv2.GC_FGD              # the body of the hoodie
b1, f1 = np.zeros((1, 65)), np.zeros((1, 65))
cv2.grabCut(np.clip(im[y0:y1, x0:x1], 0, 255).astype(np.uint8), gc, None, b1, f1, 8, cv2.GC_INIT_WITH_MASK)
mh2 = np.isin(gc, (cv2.GC_FGD, cv2.GC_PR_FGD)).astype(np.uint8)
mh2 = smooth(fill_holes(largest(cv2.morphologyEx(cv2.morphologyEx(mh2, cv2.MORPH_OPEN, EL(7)), cv2.MORPH_CLOSE, EL(11)))))
lh, keep2 = deprint(HB, mh2, (700, 300, 1010, 545), .16)
shade2 = lh / np.median(lh[keep2 & (mh2 == 1)])
shape2 = cv2.bilateralFilter(shade2.astype(np.float32), 9, .08, 5)
shade2 = shape2 + (shade2 - shape2) * .45
info['hoodie'] = {**save('hoodie', shade2, mh2), 'src': [HB[0], HB[1]]}
json.dump(info, open('products.json', 'w'), indent=1); print(info)
