"""python3 publish.py <the cut job's artifact> : puts the day's files into this repository, and nothing else. Runs on `main` alone, and only while PUBLISH says yes.

Before it commits it asks git what would change: new files under public/, the one pointer now.json, and the six files of state/. Anything else, and nothing goes."""
import glob, os, re, shutil, subprocess as sp, sys
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H); from rules import *
D = sys.argv[1] + '/out'; git = lambda *a: sp.run(['git', '-C', ROOT, *a], check=True, capture_output=True, text=True).stdout
os.makedirs(ROOT + '/public', exist_ok=True)
for f in sorted(glob.glob(D + '/public/*')):
    to = f'{ROOT}/public/{os.path.basename(f)}'
    if os.path.exists(to) and not to.endswith('now.json'):
        if open(to, 'rb').read() != open(f, 'rb').read(): stop(f'{os.path.basename(f)} is served already, and is another')
        continue
    shutil.copy(f, to)
for f in glob.glob(D + '/state/*.json'): shutil.copy(f, ROOT + '/state/')
git('add', '-A', 'public', 'state'); changes = [l.split('\t') for l in git('diff', '--cached', '--name-status').splitlines()]
OK = (r'A\tpublic/(?:[0-9a-f]{12}-(?:row|page|fly)|next-[a-z0-9-]+-[0-9a-f]{8})\.webp', r'A\tpublic/list-[0-9a-f]{12}\.json', r'[AM]\tpublic/now\.json', r'[AM]\tstate/(?:list|without|departments|to-look|eyed|last-run)\.json')
odd = ['\t'.join(c) for c in changes if not any(re.fullmatch(o, '\t'.join(c)) for o in OK)]
if odd: stop(f'this would change what it may not: {odd[:5]}')
if sum(c[0] == 'A' and c[1].endswith('.webp') for c in changes) > 3 * MOST_A_DAY + 20: stop('more files than a day may bring')
if len(os.listdir(ROOT + '/public')) > MOST_FILES: stop('the folder is nearly as large as one version may be')
# 🔴 What is served is this folder AS IT IS: a file that is not here is gone for every phone. So everything the newest list names must stand here, old and new.
L = state('list'); carton = L.get('carton'); there = set(os.listdir(ROOT + '/public'))
named = {f'{r[0]}-{k}.webp' for r in L['items'].values() for k in ('row', 'page', 'fly')} | ({f"{carton['file']}-{k}.webp" for k in ('back', 'front')} if carton else set()) | {f'{b[w]}-{k}.webp' for b in L.get('cartonFront', {}).values() for w in ('full', 'plain') for k in ('back', 'front')} | {a['url'].rsplit('/', 1)[-1] for a in L.get('nextDepartmentArt', {}).values()}
if named - there: stop(f'{len(named - there)} files that the list names are not in the folder')
git('-c', 'user.name=the day', '-c', 'user.email=41898282+github-actions[bot]@users.noreply.github.com', 'commit', '-q', '-m', 'The day\'s cuts'); git('push', 'origin', 'HEAD:main'); say(f'Put out: {len(changes)} files.')
count(__import__('json').load(open(D + '/products.json', encoding='utf8')), L['items'])
