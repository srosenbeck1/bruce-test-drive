"""Run once on freshly built layers from products.py (not idempotent).
Even out the fabric where the original print was removed, so no edge or speckle shows on dark garments.
Inside the print area the shading becomes a smooth continuation of the surrounding fabric (wide feathered blend)."""
import cv2, numpy as np, re
APP = '/home/claude/ql2/app/'
cat = open(APP + 'data/catalog.js').read()
def nconv(v, keep, sigma):
    k = keep.astype(np.float32); out = None
    for sg in (sigma, sigma * 3, sigma * 9):
        num, den = cv2.GaussianBlur(v * k, (0, 0), sg), cv2.GaussianBlur(k, (0, 0), sg)
        est = num / np.maximum(den, 1e-6); ok = np.clip(den / .15, 0, 1)
        if out is None: out, okp = est, ok
        else: out = out * okp + est * (1 - okp); okp = np.maximum(okp, ok)
    return out
def load(pid):
    sh = cv2.imread(APP + f'img/products/{pid}-shade.webp', cv2.IMREAD_UNCHANGED).astype(np.float32)
    li = cv2.imread(APP + f'img/products/{pid}-light.webp', cv2.IMREAD_UNCHANGED).astype(np.float32)
    return sh[:, :, 3], sh[:, :, 0] / 255 + li[:, :, 0] / (255 * 2.2)
def store(pid, A, s2):
    shade = np.clip(np.minimum(s2, 1) * 255, 0, 255); light = np.clip((s2 - 1) * 255 * 2.2, 0, 255)
    for part, g in (('shade', shade), ('light', light)):
        cv2.imwrite(APP + f'img/products/{pid}-{part}.webp', np.dstack([g, g, g, A]).astype(np.uint8), [cv2.IMWRITE_WEBP_QUALITY, 92])
def region(pid, grow, sig, shape):
    m = re.search(r"id: '%s'.*?print: \{ x: ([\d.]+), y: ([\d.]+), w: ([\d.]+)" % pid, cat, re.S)
    x, y, w = map(float, m.groups()); H, W = shape
    r = np.zeros(shape, np.float32)
    r[max(0, int(y - w * grow)):min(H, int(y + w * (1 + grow))), max(0, int(x - w * grow)):min(W, int(x + w * (1 + grow)))] = 1
    return np.clip(cv2.GaussianBlur(r, (0, 0), sig) * 1.4, 0, 1)
# hoodie (heathered, folded): keep the folds, but level the brightness of the rebuilt chest with the fabric around it
A, s = load('hoodie'); g = A > 200; wgt = region('hoodie', .08, 30, A.shape) * g
broad = nconv(s, g, 45); level = np.median(s[g & (wgt < .05)])
fine = cv2.GaussianBlur(s, (0, 0), 1.5)
lev = level + (s - fine) * .5 + (fine - broad) * .22   # the rebuilt chest: fabric grain kept, its blotches calmed
store('hoodie', A, s * (1 - wgt) + lev * wgt)
# T-shirt: calm the grain left where the print was removed
A, s = load('tee'); g = A > 200; wgt = region('tee', -.05, 18, A.shape) * g
store('tee', A, s * (1 - wgt) + cv2.bilateralFilter(s.astype(np.float32), 9, .05, 6) * wgt)
print('done')
