"""The addresses, the limits, and what a served file must be. Every limit here stops the day; none of them is stepped over."""
import hashlib, json, os, re, sys, urllib.parse as q
FEED = 'https://api.noyhasade.co.il/api/products'
GATE = 'https://raw.githubusercontent.com/romazeus/noy-hasade-status/main/gate.json'   # read only: this repo holds no key to it
BASE = 'https://cuts.noyhasade.co.il/'
MOST_A_DAY = 200         # the shop adds about three photos a day. None waits for tomorrow: a product with no cut is an empty place on a phone
STRANGE = 200            # more than so many at once is not a day's work, and a person looks first
MOST_FILES = 19_000      # Cloudflare serves 20,000 in one version
FEWEST_PASS = .4         # four of five pass; under this, of ten or more, something is wrong with the day and not with the photos
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
state = lambda n: json.load(open(f'{ROOT}/state/{n}.json', encoding='utf8'))


def say(*lines): open(os.environ.get('GITHUB_STEP_SUMMARY', '/dev/stdout'), 'a').write('\n'.join(lines) + '\n'); print('\n'.join(lines))
def stop(why): say('', f'## 🔴 STOPPED: {why}', '', 'Nothing was put out. What is served stays as it is.'); sys.exit(1)


def key_of(url):
    """The photo's path under the shop's uploads, its Hebrew unescaped: the name the app looks it up by. None for anything that is not one of the shop's own photos."""
    m = re.match(r'https://(?:images\.|www\.)?noyhasade\.co\.il/wp-content/uploads/([^?#]+\.(?:jpe?g|png|webp))(?:[?#]|$)', url or '', re.I)
    return q.unquote(m[1]) if m else None




def decided():
    """what a person decided about a photo, as a short name (`decided` in scripts/hand.py): beside state/eyed.json it says what was settled since the last run"""
    return {k: hashlib.sha256(json.dumps(e, sort_keys=True).encode()).hexdigest()[:8] for k, e in json.load(open(ROOT + '/scripts/eye.json', encoding='utf8')).items()}


def count(products, items, last=True):
    """🔴 Rom, 2027-01-02: no product without a cut. The day ends on this number, and one that is short ends it in red, with an e-mail."""
    short = [p for p in products if p['key'] not in items]
    say('', f'## Every product in the feed has a cut: {len(products) - len(short)} of {len(products)}', *[f'- 🔴 {p["id"]} {p["name"]}' for p in short[:30]])
    if short and last: sys.exit(1)
    return short


unit = lambda v, a, b: isinstance(v, (int, float)) and not isinstance(v, bool) and a <= v <= b
def row_ok(r):
    """as the app's own reader asks (`parseRow`)"""
    return (isinstance(r, list) and len(r) == 8 and bool(re.fullmatch('[0-9a-f]{12,64}', r[0])) and unit(r[1], .05, 20) and bool(re.fullmatch('[0-9a-f]{96}', r[2])) and bool(re.fullmatch('[0-9a-f]{6}', r[3]))
            and unit(r[4], 0, 1) and unit(r[5], 0, 1) and unit(r[6], .1, 3) and r[7] in (0, 1, 2) and any(int(r[2][i + 2:i + 4], 16) for i in range(0, 96, 4)))
def art_ok(r):
    """as the app reads `nextDepartmentArt`"""
    return (bool(re.fullmatch(r'next-[a-z0-9-]+-[0-9a-f]{8}\.webp', r['file'])) and r['of'].startswith('https://') and bool(re.fullmatch('#[0-9A-F]{6}', r['ground'])) and unit(r['ratio'], .2, 5) and r.get('dots', 'left') == 'left'
            and set(r) <= {'file', 'of', 'ground', 'ratio', 'dots'})
def webp_ok(b): return b[:4] == b'RIFF' and b[8:12] == b'WEBP' and b'EXIF' not in b and b'XMP ' not in b and 300 < len(b) < 250_000
