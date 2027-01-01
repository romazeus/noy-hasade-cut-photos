"""python3 compare.py <name> <folder of Vision's masks made here> : does this machine cut the thirty photos as the Mac does?

Both sides go through the same code from the two masks on: the same fusing, the same judge. Three answers a photo: how alike each engine's mask is, how
much of the finished cut differs, and whether the judge says the same. Writes a table to the run's page and a picture of the six worst."""
import json, os, shutil, sys, tempfile
H = os.path.dirname(os.path.abspath(__file__)); W = os.environ['CUTS_DIR']; NAME, V = sys.argv[1:3]
sys.path.insert(0, H + '/../scripts')
import numpy as np
from PIL import Image
import fuse, evidence
from judge import why
from matte import finish, over
L = json.load(open(H + '/thirty.json'))


def side(root):
    """(alpha, verdict) of every photo, out of root/masks"""
    fuse.W = evidence.W = root; out = {}
    for r in L:
        n = r['id']
        if not all(os.path.exists(f'{root}/masks/{m}/{n}.png') for m in ('vision', 'b768')): out[n] = None; continue
        I, a, _, _ = fuse.cut(n); out[n] = (I, a, why(evidence.evid(n)))
    return out


def room(vision, b768):
    d = tempfile.mkdtemp(); os.makedirs(d + '/masks'); os.symlink(W + '/photos', d + '/photos'); os.symlink(os.path.abspath(vision), d + '/masks/vision'); os.symlink(os.path.abspath(b768), d + '/masks/b768'); return d


def alike(a, b):
    x, y = (np.asarray(Image.open(f).convert('L')) > 127 for f in (a, b)); return 1.0 if not (x | y).any() else float((x & y).sum() / (x | y).sum())


mac, here = side(room(H + '/mac/vision', H + '/mac/b768')), side(room(V, W + '/masks/b768')); rows = []; old = 0
for r in L:
    n = r['id']; m, c = mac[n], here[n]; old += (m[2] is None) == r['passes']
    b = alike(f'{H}/mac/b768/{n}.png', f'{W}/masks/b768/{n}.png') if os.path.exists(f'{W}/masks/b768/{n}.png') else None
    if c is None: rows.append((n, None, b, None, False)); continue
    rows.append((n, alike(f'{H}/mac/vision/{n}.png', f'{V}/{n}.png'), b, float(np.abs(m[1] - c[1]).sum() / max(1., m[1].sum())), (m[2] is None) == (c[2] is None)))
made = [r for r in rows if r[3] is not None]; same = [r for r in made if r[3] < .01]; agree = sum(r[4] for r in made)
say = [f'## {NAME}', '', f'- Vision made a mask for **{len(made)} of {len(L)}**', f'- The finished cut is the same (under 1% of the product differs): **{len(same)} of {len(L)}**' + (f', the worst differs by {max(r[3] for r in made):.1%}' if made else ''),
       f'- The judge says the same as on the Mac: **{agree} of {len(L)}**', f'- Check of the trial itself: the Mac\'s own masks give the verdict we hold for {old} of {len(L)}', '', '| photo | Vision alike | BiRefNet alike | cut differs | judge |', '|---|---|---|---|---|']
pct = lambda x: '-' if x is None else f'{x:.1%}'
say += [f'| {n} | {pct(v)} | {pct(b)} | {pct(d)} | {"same" if j else "**other**"} |' for n, v, b, d, j in sorted(rows, key=lambda r: -(9 if r[3] is None else r[3]))]
ok = len(same) >= 28 and agree == len(L) and old == len(L); say += ['', f'**{"SAME" if ok else "NOT THE SAME"}** (the line, set before the run: 28 of 30 cuts and every verdict)']
open(os.environ.get('GITHUB_STEP_SUMMARY', '/dev/stdout'), 'a').write('\n'.join(say) + '\n'); print(NAME, 'SAME' if ok else 'NOT THE SAME', len(made), len(same), agree, old)
worst = sorted(made, key=lambda r: -r[3])[:6]
if worst:
    s = Image.new('RGB', (len(worst) * 300, 600), 'white')
    for k, (n, *_) in enumerate(worst):
        for j, (I, a, _) in enumerate((mac[n], here[n])): im = Image.fromarray(over(finish(I, a), (233, 196, 106))); im.thumbnail((296, 296)); s.paste(im, (k * 300, j * 300))
    os.makedirs(W + '/out', exist_ok=True); s.save(f'{W}/out/worst-{NAME}.png')
