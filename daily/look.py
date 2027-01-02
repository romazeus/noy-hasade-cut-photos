"""What is new today? Reads the shop's public product feed ONCE and the public list of department tiles, and fetches only the photos and tiles nobody has looked at.

Leaves CUTS_DIR/photos, photos.json, feed.json, tiles.json, and tells the next jobs how many. It writes nowhere else. Anything strange stops the day."""
import io, json, os, sys, time, urllib.parse as q, urllib.request as u
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H); from rules import *
from PIL import Image
W = os.environ['CUTS_DIR']; os.makedirs(W + '/photos', exist_ok=True)


def get(url, body=None, most=16):
    r = u.urlopen(u.Request(url, data=body, headers={'User-Agent': 'cut-photos-daily', 'Content-Type': 'application/json'}), timeout=90); b = r.read(most * 1_000_000 + 1)
    if len(b) > most * 1_000_000: stop(f'{url} is larger than {most} MB')
    return b


items, without = state('list')['items'], state('without'); rows = state('departments'); waiting = state('to-look'); eyed, eye = state('eyed'), decided()
feed = json.loads(get(FEED, b'{}', 40)); P = feed.get('products') or []
if feed.get('status') != 'success' or not 1500 <= len(P) <= 3000: stop(f'the feed is not itself: {feed.get("status")}, {len(P)} products')
first = {}
for p in P:
    url = (p.get('images') or [None])[0]; k = key_of(url)
    if k: first.setdefault(k, (url, p))
here = sum(k in items for k in first)          # of the feed, not of the list: the list keeps what the shop no longer sells, for old orders
if here < .8 * len(first): stop(f'only {here} of the {len(first)} photos in the feed are known')
# A rehearsal may be told to forget some it knows, to see whether it says of them what was said before.
known = (set(items) | set(without)) - set(json.load(open(H + '/../trial/forget.json')) if os.environ.get('REHEARSAL') else [])
again = {k for k, d in eye.items() if k in items and k in first and eyed.get(k) != d}          # somebody has settled it since it was cut
again |= {k for k, w in waiting.items() if w.get('alone') and k in first}          # or one engine was missing that day
new = sorted((k for k in first if k not in known or k in again), key=lambda k: -int(first[k][1]['id']))
if len(new) > STRANGE: stop(f'{len(new)} new photos in one day: somebody moved the shop\'s photos, so a person looks first')
take = []
for k in new[:MOST_A_DAY]:
    url, p = first[k]; f = f'{W}/photos/{p["id"]}.{k.rsplit(".", 1)[-1].lower()}'
    try: b = get(q.quote(url, safe=':/%')); Image.open(io.BytesIO(b)).verify()
    except Exception as e: print('no photo for', p['id'], repr(e)[:80]); continue      # tomorrow again
    open(f, 'wb').write(b); take.append(dict(id=str(p['id']), key=k, url=url, name=p['name'], weight=p.get('weight'), categories=p.get('categories') or [])); time.sleep(.2)
gate = json.loads(get(GATE, most=1)); tiles = {c: (t if isinstance(t, str) else t.get('url')) for c, t in (gate.get('tiles') or {}).items()}
if len(tiles) < 8: stop(f'only {len(tiles)} department tiles are served')
fresh = [c for c, t in tiles.items() if os.environ.get('REHEARSAL') or (rows.get(c, {}).get('of') != t and without.get('tile ' + t.rsplit('/', 1)[-1]) is None)]
if fresh:
    import tiles as T; T.fetch(tiles, get)
nothing = [dict(id=str(p['id']), name=p['name'], key=key_of((p.get('images') or [None])[0])) for p in P]; json.dump(nothing, open(W + '/products.json', 'w'), ensure_ascii=False)
json.dump(take, open(W + '/photos.json', 'w'), ensure_ascii=False); json.dump(dict(all=tiles, fresh=fresh), open(W + '/tiles.json', 'w'))
say('## What is new today', '', f'- The feed: {len(P)} products, of {feed.get("last_update")}. Photos we know: {len(known)}', f'- New photos: **{len(new)}**' + (f', taken today: {len(take)}' if len(new) != len(take) else ''), f'- Department tiles to cut: **{len(fresh)}** of {len(tiles)}', f'- To be made again (settled by an eye since, or one engine was missing): {len(again)}; waiting for one: {len(set(waiting) - again)}')
open(os.environ.get('GITHUB_OUTPUT', '/dev/stdout'), 'a').write(f'photos={len(take)}\ntiles={len(fresh)}\nwork={"yes" if take or fresh else "no"}\n')
# With nothing to cut today the count is made here; otherwise after the cutting (`pack.py`).
if not take and not fresh: count(nothing, items)
