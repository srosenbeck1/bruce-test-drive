"""Make the T-shirt and sweatshirt bases from the supplied layered Photoshop TIFFs.

Each TIFF is a colour-change mockup: a garment shape (PARTS MERGED), a 'shadows' layer (Linear Burn) and a
'highlights' layer (Screen) over a solid colour. We keep those three layers, crop to the garment, scale down,
and write per product:
    img/products/<id>-shade.webp   RGB = the shadows layer, alpha = the garment shape
    img/products/<id>-light.webp   RGB = the highlights layer, alpha = the garment shape
The page recolours them as Photoshop does: colour, Linear Burn shadows, Screen highlights.

The print square keeps the approved T-shirt print size: the same share of the torso's width and the same drop
below the collar as on the earlier, approved T-shirt base, for both garments. The torso is the narrowest run
through the garment's centre in the lower body (75-90% of its height), where the sleeves no longer join it.

Run:  python3 -I build/garments.py <tshirt.tif> <sweatshirt.tif>     (needs: pip install tifffile psdtags imagecodecs)
"""
import sys, json, numpy as np, tifffile, psdtags
from PIL import Image

APP = __file__.rsplit('/build/', 1)[0] + '/app/'
# Approved T-shirt print, measured on the earlier T-shirt base: print width = 0.7271 x torso width,
# print top = 0.2154 x torso width below the top of the collar.
PRINT_W_OF_TORSO = 0.7271
PRINT_DROP_OF_TORSO = 0.2154


def layers(path):
    d = psdtags.TiffImageSourceData.frombytes(tifffile.TiffFile(path).pages[0].tags[37724].value)
    return d.layers.layers


def pick(ls, name, kind=None):
    for l in ls:
        if l.name.strip() == name and (kind is None or kind(l)):
            return l
    raise SystemExit(f'layer {name!r} not found')


def chans(l):
    return {c.channelid.name: c.data for c in l.channels if c.data is not None and getattr(c.data, 'size', 0)}


def make(path, pid, width):
    ls = layers(path)
    has_px = lambda l: l.rectangle.bottom > l.rectangle.top
    parts, sh, hi = pick(ls, 'PARTS MERGED'), pick(ls, 'shadows', has_px), pick(ls, 'highlights', has_px)
    r = parts.rectangle
    for l in (sh, hi):
        assert (l.rectangle.top, l.rectangle.left) == (r.top, r.left), 'layers are not aligned'
    A = chans(parts)['TRANSPARENCY_MASK']
    S = chans(sh)['CHANNEL0']; Sa = chans(sh)['TRANSPARENCY_MASK'].astype(np.float32) / 255
    H = chans(hi)['CHANNEL0']; Ha = chans(hi)['TRANSPARENCY_MASK'].astype(np.float32) / 255
    S = (S * Sa + 255 * (1 - Sa)).astype(np.uint8)    # no shadow where the shadow layer is clear
    H = (H * Ha).astype(np.uint8)                      # no light where the highlight layer is clear
    ys, xs = np.where(A > 0)
    m = 24
    t, b, L, R = max(ys.min() - m, 0), ys.max() + m + 1, max(xs.min() - m, 0), xs.max() + m + 1
    crop = lambda a: a[t:b, L:R]
    scale = width / (R - L); size = (width, round((b - t) * scale))
    def save(rgb, name):
        im = Image.fromarray(np.dstack([crop(rgb)] * 3 + [crop(A)]), 'RGBA').resize(size, Image.LANCZOS)
        im.save(APP + f'img/products/{pid}-{name}.webp', quality=88, method=6)
    save(S, 'shade'); save(H, 'light')
    # print square, measured on the scaled garment shape
    a = np.array(Image.open(APP + f'img/products/{pid}-shade.webp'))[..., 3] > 128
    Hh, Ww = a.shape; cx = Ww // 2; runs = []
    for fr in np.linspace(.75, .9, 16):
        row = a[int(Hh * fr)]; l = r_ = cx
        while l > 0 and row[l - 1]: l -= 1
        while r_ < Ww - 1 and row[r_ + 1]: r_ += 1
        runs.append((r_ - l, l, r_))
    torso, l, r_ = min(runs)
    mid = (l + r_) / 2; top = int(np.argmax(a[:, int(mid)]))
    w = PRINT_W_OF_TORSO * torso
    return {'size': list(size), 'print': {'x': round(mid - w / 2, 1), 'y': round(top + PRINT_DROP_OF_TORSO * torso, 1), 'w': round(w, 1)}}

if __name__ == '__main__':
    out = {'tee': make(sys.argv[1], 'tee', 1000), 'sweatshirt': make(sys.argv[2], 'sweatshirt', 1100)}
    print(json.dumps(out, indent=1))
