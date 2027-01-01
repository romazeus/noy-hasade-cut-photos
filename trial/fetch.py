"""python3 fetch.py photos : the thirty photos from the shop's own picture address. python3 fetch.py model : BiRefNet (MIT) from its authors' page, one commit, every file's sha256 checked."""
import hashlib, json, os, sys, time, urllib.parse as q, urllib.request as u
H = os.path.dirname(os.path.abspath(__file__)); W = os.environ['CUTS_DIR']
COMMIT = 'ee8863f3d5a45cee9a24359528309b5b8b8ced06'
MODEL = {'BiRefNet_config.py': 'e7b8c2a74f6cea6a59553d517f71d47f2c1d90e670a13416af17c25fe2f3dc52', 'birefnet.py': '208771ae626f653d64128fbf2d6ac9f8e645c5cc5e286258a73ec3322bbfe5ef',
         'config.json': 'c97ea21569daf66b205491a4635147dd3bc42c7c168b89d7d75b53f67ef548ae', 'model.safetensors': '9ab37426bf4de0567af6b5d21b16151357149139362e6e8992021b8ce356a154'}


def get(url, to):
    if os.path.exists(to): return
    for n in range(3):
        try:
            with u.urlopen(u.Request(url, headers={'User-Agent': 'cut-photos-trial'}), timeout=60) as r, open(to + '.part', 'wb') as w:
                while b := r.read(1 << 20): w.write(b)
            return os.rename(to + '.part', to)
        except OSError as e: print('again:', url[-40:], e); time.sleep(5)
    sys.exit(f'could not fetch {url}')


if sys.argv[1] == 'photos':
    os.makedirs(W + '/photos', exist_ok=True); L = json.load(open(H + '/thirty.json'))
    for r in L: get(q.quote(r['url'], safe=':/%'), f"{W}/photos/{r['id']}.{r['url'].rsplit('.', 1)[1]}"); time.sleep(.2)
    print(len(L), 'photos')
else:
    D = W + '/models/BiRefNet'; os.makedirs(D, exist_ok=True)
    for f, want in MODEL.items():
        get(f'https://huggingface.co/ZhengPeng7/BiRefNet/resolve/{COMMIT}/{f}', f'{D}/{f}'); h = hashlib.sha256()
        with open(f'{D}/{f}', 'rb') as r:
            while b := r.read(1 << 20): h.update(b)
        assert h.hexdigest() == want, f'{f} is not the file we know'
    print('the model is the one we know')
