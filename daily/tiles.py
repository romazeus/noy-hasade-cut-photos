"""THE FOOD OFF A DEPARTMENT'S TILE, with nobody choosing. Every tile is one template: a pastel squircle and white dots, and the food over them. By hand it was cut two ways and a
person said which was better (`scripts/next-department-art/` in the app). Here there are three, and TWO OF THREE decide every pixel:

  ground   the template is known to the pixel, and what differs from it is the food. Loses a white plate
  lift     Apple's Vision. Keeps the plate, sometimes with a piece of the ground
  net      BiRefNet. Fails in other places than either

The judge asks whether two of them each agree closely with the outcome, and that no large piece stands on two against one. A tile they quarrel over is not cut, and the app
shows the tile itself, as it does today. Its limits were taken from the ten tiles that were cut by hand (the least of them .967, .16 and .077)."""
import glob, hashlib, io, json, os, sys, warnings
import numpy as np
from PIL import Image
from scipy import ndimage as nd
warnings.filterwarnings('ignore'); W = os.environ['CUTS_DIR']; SIDE = 320; PAGE = (242, 242, 247, 255)
TEMPLATE = ('16', '17', '240', '266', '276', '288', '301', '344', '805', '806')   # the ten that were looked at: the template is their middle, whatever comes later
LIMITS = dict(two=('<', .95), lump=('>', .2), fit=('>', .15), share=('<', .06), frame=('>', .2))
SAID = dict(two='the ways do not agree', lump='one way saw a large piece otherwise', fit='another make of tile', share='almost nothing was found', frame='the food is cut by the edge')


def fetch(tiles, get):
    os.makedirs(W + '/tiles', exist_ok=True)
    for c, t in tiles.items():
        b = get(t, most=2); open(f'{W}/tiles/{c}', 'wb').write(b); a = Image.open(io.BytesIO(b)).convert('RGBA').resize((SIDE, SIDE), Image.LANCZOS)
        g = Image.new('RGBA', a.size, PAGE); g.alpha_composite(a); g.convert('RGB').resize((1280, 1280), Image.LANCZOS).save(f'{W}/photos/tile-{c}.png')


def read():
    px = {c: np.asarray(Image.open(f'{W}/tiles/{c}').convert('RGBA').resize((SIDE, SIDE), Image.LANCZOS)).astype(float) for c in sorted(os.listdir(W + '/tiles'))}; pastel, white, left = {}, {}, {}
    for c, a in px.items():
        r = a[36:130, 40:112]; v = r[(r[..., 3] > 170) & (r[..., :3].min(2) < 240) & (r[..., :3].max(2) > 190)][:, :3]
        if len(v) < 50: continue
        k = (v // 4).astype(int); k = k[:, 0] * 65536 + k[:, 1] * 256 + k[:, 2]; kinds, n = np.unique(k, return_counts=True); g = pastel[c] = np.median(v[k == kinds[n.argmax()]], 0)
        white[c] = np.where(a[..., 3] > 170, ((a[..., :3] - g) @ (255 - g)) / ((255 - g) @ (255 - g)), np.nan)
        left[c] = bool(np.nanmean(np.clip(white[c][20:110, 30:150], 0, 1)) > np.nanmean(np.clip(white[c][20:110, 170:290], 0, 1)))
    base = [c for c in TEMPLATE if c in white]
    dots = np.clip(np.nan_to_num(np.nanmedian(np.stack([white[c][:, ::-1] if left[c] else white[c] for c in base]), 0)), 0, 1); inside = np.median(np.stack([px[c][..., 3] for c in base]), 0) > 200
    return px, pastel, left, dots, inside


def big(m, least):
    l, n = nd.label(m); s = nd.sum(m, l, range(1, n + 1)); return np.isin(l, [i + 1 for i in range(n) if s[i] > least])


def by_ground(a, g, dots, inside):
    d = np.abs(a[..., :3] - (g * (1 - dots[..., None]) + 255 * dots[..., None])).max(2); hi = a[..., :3].max(2); sat = hi - a[..., :3].min(2)
    food = np.where(inside, d > 20, (a[..., 3] > 140) & ((sat > 26) | (hi < 190))); return big(nd.binary_opening(nd.binary_fill_holes(nd.binary_closing(food, iterations=2)), iterations=2), 400), d


def engine(which, c):
    f = f'{W}/masks/{which}/tile-{c}.png'; return np.asarray(Image.open(f).convert('L').resize((SIDE, SIDE), Image.LANCZOS)) > 127 if os.path.exists(f) else None


iou = lambda a, b: float((a & b).sum() / max(1, (a | b).sum()))


def one(c, T):
    """(mask, numbers, the reason it is not good enough or None)"""
    px, pastel, left, dots, inside = T
    if c not in pastel: return None, {}, 'no pastel ground: another make of tile'
    a = px[c]; w = dots[:, ::-1] if left[c] else dots; G, d = by_ground(a, pastel[c], w, inside); L, B = engine('vision', c), engine('b768', c)
    if L is None or B is None: return None, {}, 'an engine found nothing'
    m = (G.astype(int) + L + B) >= 2
    m = big(nd.binary_opening(m, iterations=1), 400)
    out = inside & ~nd.binary_dilation(G | L | B, iterations=4)
    lump = 0.
    for x in (G, L, B):
        q = nd.binary_opening(x ^ m, iterations=3); l, n = nd.label(q); lump = max(lump, float(max(nd.sum(q, l, range(1, n + 1)), default=0) / max(1, m.sum())) if n else 0.)
    f = dict(two=sorted(iou(m, x) for x in (G, L, B))[1], lump=lump, fit=float((d[out] > 20).mean()) if out.sum() > 500 else 1., share=float(m.mean()), frame=float(max(m[:2].any(0).mean(), m[-2:].any(0).mean(), m[:, :2].any(1).mean(), m[:, -2:].any(1).mean())))
    bad = next((k for k, (op, v) in LIMITS.items() if (f[k] < v if op == '<' else f[k] > v)), None); return m, {k: round(v, 3) for k, v in f.items()}, bad


def trim(m): return nd.gaussian_filter(nd.binary_erosion(m, iterations=1).astype(float), .7)


def picture(c, m, T):
    px, pastel, left = T[:3]; soft = trim(m)
    im = Image.fromarray(np.dstack([px[c][..., :3], np.minimum(soft * 255, px[c][..., 3])]).clip(0, 255).astype('uint8')); im = im.crop(im.getbbox()); b = io.BytesIO(); im.save(b, 'WEBP', quality=90, method=6); b = b.getvalue()
    return b, dict(ground='#%02X%02X%02X' % tuple(int(v) for v in pastel[c]), ratio=round(im.width / im.height, 3), **({'dots': 'left'} if left[c] else {}))
