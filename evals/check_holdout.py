import re, sys, hashlib, pathlib, yaml
ROOT = pathlib.Path('.').resolve()
sys.path.insert(0, str(ROOT / 'src'))
from radar.rules import conclude, FIELDS
def norm(s):
    s = s.replace('“','"').replace('”','"').replace('‘',"'").replace('’',"'")
    return re.sub(r'\s+',' ',s).strip()
H = yaml.safe_load((ROOT/'evals/holdout.yaml').read_text(encoding='utf-8'))
C = yaml.safe_load((ROOT/'evals/cases.yaml').read_text(encoding='utf-8'))
err = 0
for c in H['extraction']:
    body = norm((ROOT/c['notice']).read_text(encoding='utf-8').split('---',2)[2])
    for f, l in c['labels'].items():
        ev = l.get('evidence')
        if ev is not None:
            ok = norm(ev) in body; err += not ok
            print(f"{c['id']}.{f}: evidence {'OK' if ok else 'MISS'}")
    vals = {f: c['labels'][f]['value'] for f in FIELDS}
    vals['deadline'] = str(vals['deadline'])
    amb = [f for f, l in c['labels'].items() if l.get('ambiguous')]
    for p in ('A','B'):
        r = conclude(vals, amb, C['profiles'][p]); ok = r == c['conclusion'][p]; err += not ok
        print(f"{c['id']} {p}: rules={r} label={c['conclusion'][p]} {'OK' if ok else 'MISMATCH'}")
files = sorted([ROOT/'evals/holdout.yaml'] + list((ROOT/'data/holdout/notices').glob('*.md')))
h = hashlib.sha256()
for p in files:
    h.update(p.relative_to(ROOT).as_posix().encode()); h.update(p.read_bytes().replace(b'\r\n', b'\n'))
print('files:', [p.relative_to(ROOT).as_posix() for p in files])
print('SHA-256:', h.hexdigest(), 'errors:', err)
