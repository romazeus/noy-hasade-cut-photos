"""The day's cuts, judged, and the new list beside the old one. Leaves CUTS_DIR/out (public/ and state/) for the publishing job, a picture of every cut, and the run's page. Publishes nothing.

Every new photo leaves with a cut: as the judge passed it, as a person settled it (`scripts/eye.json`), or the safe one, which waits for an eye in `state/to-look.json`.

What can never happen here: a row that is served is changed or taken out, but for one that a person has settled since, or that was made with one engine alone; a file that is served is written again; more than MOST_A_DAY new photos; a row or a file the app would not read."""
import glob, hashlib, json, os, sys, time
H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [H, H + '/../scripts']; from rules import *
import numpy as np
from PIL import Image, ImageDraw
W = os.environ['CUTS_DIR']; import evidence, files, tiles as T
from judge import why
from matte import finish, over
TRY = bool(os.environ.get('REHEARSAL')); OUT = W + '/out'; PUB, ST = OUT + '/public', OUT + '/state'; [os.makedirs(d, exist_ok=True) for d in (PUB, ST, W + '/look')]
REASON = dict(amb_t='the two engines disagree on a part', iou='the two engines disagree', lost='a part of the product may be missing', apart_near='something stands so near it may belong to it', hole_eaten='a hole was made in the product',
              v_cut='too much was taken off', frame='the product is cut by the photo\'s edge')
L, without, rows, day = state('list'), state('without'), state('departments'), time.strftime('%Y-%m-%d', time.gmtime()); old = dict(L['items']); served = dict(old)
if TRY: old = {k: r for k, r in old.items() if k not in set(json.load(open(ROOT + '/trial/forget.json')))}; rows = {}   # as if it had never seen them: the whole road is walked
items = dict(old); was = dict(rows); look_at = {} if TRY else state('to-look'); settled = set(); eye, eyed = decided(), state('eyed'); page = []; looked = []


def put(name, b):
    if not webp_ok(b): stop(f'{name} is not a plain small picture')
    open(f'{PUB}/{name}', 'wb').write(b)


# ── the photos ──
new = json.load(open(W + '/photos.json')); good = 0
for p in new:
    i, k = p['id'], p['key']
    try: e = evidence.evid(i) if os.path.exists(f'{W}/masks/b768/{i}.png') else dict(none=1)
    except Exception as x: e = dict(none=1); print(i, repr(x)[:120])
    bad = why(e)
    try: F, row, who, (I, a) = files.make(i, k, p, bad is None)
    except Exception as x: page.append(f'| {i} | {p["name"].replace("|", " ")} | 🔴 NO CUT: {repr(x)[:80]} | |'); continue
    said = dict(judge='cut', eye='cut as a person settled it', safe='THE SAFE CUT, waiting for an eye: ' + str(REASON.get(bad, bad)))[who]; good += who != 'safe'
    if not row_ok(row): stop(f'the row of {i} is not one the app reads: {row}')
    for f, b in F.items(): put(f'{row[0]}-{f}.webp', b)
    alone = not os.path.exists(f'{W}/masks/vision/{i}.png')
    if k in items and (who == 'eye' or look_at.get(k, {}).get('alone')): settled.add(k)
    look_at.pop(k, None); items[k] = row; eyed.pop(k, None)
    if who == 'eye': eyed[k] = eye[k]
    if who == 'safe': look_at[k] = dict(id=i, name=p['name'], day=day, **(dict(alone=True) if alone else {}), of=hashlib.sha256(open(files.photo(i), 'rb').read()).hexdigest()[:12])
    r = served.get(k) if TRY else None
    if r: said += ', as it is served' + (f' (the shape differs by {abs(r[1] / row[1] - 1):.1%}, the size by {abs(r[6] - row[6]):.3f})' if r != row else ', to the letter')
    im = Image.fromarray(over(finish(I, a), (233, 196, 106)))
    page.append(f'| {i} | {p["name"].replace("|", " ")} | {said} | [photo]({p["url"].replace(" ", "%20")}) |'); im = im.convert('RGB'); im.thumbnail((220, 220)); looked.append((im, i, who != 'safe'))
if len(new) >= 10 and good < FEWEST_PASS * len(new) and glob.glob(W + '/masks/vision/*.png'): stop(f'only {good} of {len(new)} photos passed the judge')

# ── the departments ──
tl = json.load(open(W + '/tiles.json')); dep = []; exam = []
if tl['fresh']:
    Z = T.read()
    for c in tl['fresh']:
        of = tl['all'][c]; m, f, bad = T.one(c, Z); tag = of.rsplit('/', 1)[-1]; line = f'| {c} | {tag} | {"cut" if bad is None else "stays a whole tile: " + T.SAID.get(bad, bad)} | {f} |'
        ref = f'{ROOT}/trial/departments/{c}.png'; d = None
        if TRY and os.path.exists(ref) and m is not None:
            h = np.asarray(Image.open(ref)) > 127; d = float((h ^ (T.trim(m) > .5)).sum() / h.sum()); exam.append((c, d, bad is None)); line = line[:-1] + f'{d:.1%} |'
        elif TRY: line = line[:-1] + 'never cut by hand |'
        dep.append(line)
        if m is not None and m.any():
            b, r = T.picture(c, m, Z); shown = Image.new('RGBA', (SIDE := T.SIDE, SIDE), r['ground']); q_ = Image.open(__import__('io').BytesIO(b)).convert('RGBA'); shown.alpha_composite(q_, ((SIDE - q_.width) // 2, (SIDE - q_.height) // 2)); im = shown.convert('RGB'); im.thumbnail((220, 220)); looked.append((im, 'tile ' + c, bad is None))
        if bad is None:
            r = dict(file=f'next-{c}-{hashlib.sha256(b).hexdigest()[:8]}.webp', of=of, **r)
            if not art_ok(r): stop(f'the row of department {c} is not one the app reads: {r}')
            put(r['file'], b)
            rows[c] = r
        elif not TRY: without['tile ' + tag] = bad

# ── the new list, beside the old one ──
if any(items.get(k) != r for k, r in old.items() if k not in settled): stop('a row that is served would change')
if len(items) - len(old) > MOST_A_DAY: stop('more new rows than a day may bring')
art = {c: dict(url=BASE + r['file'], **{k: r[k] for k in ('of', 'ground', 'ratio', 'dots') if k in r}) for c, r in sorted(rows.items()) if r['of'] == tl['all'].get(c)}
body = json.dumps({**{k: v for k, v in L.items() if k not in ('items', 'nextDepartmentArt')}, 'nextDepartmentArt': art, 'items': items}, ensure_ascii=False, separators=(',', ':')).encode(); name = f'list-{hashlib.sha256(body).hexdigest()[:12]}.json'
if items != old or rows != was:
    open(f'{PUB}/{name}', 'wb').write(body); open(f'{PUB}/now.json', 'w').write(json.dumps(dict(v=1, list=BASE + name)))
    open(f'{ST}/list.json', 'wb').write(body); json.dump(rows, open(f'{ST}/departments.json', 'w'), indent=1)
json.dump(dict(sorted(eyed.items())), open(f'{ST}/eyed.json', 'w'), ensure_ascii=False, indent=0)
json.dump(dict(sorted(look_at.items())), open(f'{ST}/to-look.json', 'w'), ensure_ascii=False, indent=0)
json.dump(dict(sorted(without.items())), open(f'{ST}/without.json', 'w'), ensure_ascii=False, indent=0); json.dump(dict(day=day, new=len(new), cut=good, waiting=len(look_at), departments=len(rows) - len(was)), open(f'{ST}/last-run.json', 'w'))

say('', f'## {"REHEARSAL: nothing is published" if TRY else day}', '', f'**{good} of {len(new)} new photos are cut as they should be.** The others have the safe cut until somebody looks: {len(look_at)} wait.')
if page: say('', '| product | | | |', '|---|---|---|---|', *page)
if dep: say('', f'### Department tiles', '', '| department | tile | | the numbers of the judge |' + (' beside the hand-made |' if TRY else ''), '|---|---|---|---|' + ('---|' if TRY else ''), *dep)
if exam:
    fine = [x for x in exam if x[2] and x[1] < .03]; worst = max((x[1] for x in exam if x[2]), default=1); ok = len(fine) >= 8 and worst < .05
    say('', f'**{"AS BY HAND" if ok else "NOT AS BY HAND"}**: {sum(x[2] for x in exam)} of {len(exam)} pass the judge, {len(fine)} of them within 3% of the hand-made one, the worst of them {worst:.1%} (the line, set before the run: eight within 3%, none that passes over 5%)')
say('', f'The list: {len(old)} photos before, {len(items)} now; {len(art)} departments. Files made: {len(glob.glob(PUB + "/*.webp"))}.')
if looked:
    n = 6; s = Image.new('RGB', (n * 240, ((len(looked) + n - 1) // n) * 260), 'white'); d = ImageDraw.Draw(s)
    for j, (im, i, ok) in enumerate(looked): x, y = j % n * 240 + 10, j // n * 260 + 10; s.paste(im, (x, y)); d.rectangle((x, y + 226, x + 220, y + 231), fill=(95, 169, 44) if ok else (210, 40, 40)); d.text((x, y + 234), str(i), fill='black')
    s.save(W + '/look/day.png')
# One that is short does not hold the others back: they go out first, and the publishing job ends in red (`publish.py`).
P = json.load(open(W + '/products.json')); json.dump(P, open(OUT + '/products.json', 'w'), ensure_ascii=False); count(P, items, last=TRY)
