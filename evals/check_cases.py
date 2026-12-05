"""평가 라벨 자체 검증 (에이전트 코드와 무관한 라벨 일관성 검사).
1) 추출 정답의 근거 문장이 notices 원문 발췌에 그대로 있는지
2) 결정 규칙(cases.yaml 2장)을 이 스크립트로 구현해, 추출 8건의 결론과 시나리오 16건의 기대값을 다시 계산해 라벨과 비교
3) 시나리오 키·코드·산출물 정의, 변형 공고 파일 존재
4) 기본값 기준선, 고정 해시(cases.yaml + notices + variants)
사용: python evals/check_cases.py  → evals/check_report.txt (UTF-8). 오류가 있으면 종료 코드 1."""
import re, sys, hashlib, itertools, pathlib, yaml
from datetime import datetime, date, timedelta, timezone

ROOT = pathlib.Path(__file__).resolve().parent.parent
D = yaml.safe_load((ROOT / 'evals/cases.yaml').read_text(encoding='utf-8'))
KST = timezone(timedelta(hours=9))
out, errors = [], []

def norm(s):
    s = s.replace('“', '"').replace('”', '"').replace('‘', "'").replace('’', "'")
    return re.sub(r'\s+', ' ', s).strip()

def parse_deadline(v):
    if v is None: return None
    if re.fullmatch(r'\d{4}-\d{2}-\d{2}', v):
        return datetime.fromisoformat(v + 'T23:59:59').replace(tzinfo=KST)
    return datetime.fromisoformat(v)

def age_at(birth, d):
    b = date.fromisoformat(str(birth))
    return d.year - b.year - ((d.month, d.day) < (b.month, b.day))

def conclude_values(v, prof):
    regions = prof['offline_ok_regions']
    if prof['individual_only'] and v['individual_ok'] is False: return 'ineligible/team_required'
    if v['english_required'] and 'en' not in prof['languages']: return 'ineligible/english_required'
    dl = parse_deadline(v['deadline'])
    age = age_at(prof['birth_date'], dl.date()) if dl else None
    if age is not None and ((v['age_min'] is not None and age < v['age_min']) or (v['age_max'] is not None and age > v['age_max'])):
        return 'ineligible/age'
    if v['offline_stage'] and '전국' not in regions:
        if v['offline_location'] == 'unknown': return 'hold/offline_location_unknown'
        if v['offline_location'] not in regions: return 'ineligible/offline_nonlocal'
    return 'eligible'

def conclude(labels, prof):
    base = {k: x.get('value') for k, x in labels.items()}
    amb = [k for k, x in labels.items() if x.get('ambiguous')]
    cands = D['ambiguity_candidates']
    choices = [cands.get(k, cands['bool']) for k in amb]
    results = set()
    for combo in itertools.product(*choices) if amb else [()]:
        v = dict(base); v.update(zip(amb, combo)); results.add(conclude_values(v, prof))
    return results.pop() if len(results) == 1 else 'hold/ambiguous_field'

def merged_labels(contest, override):
    ex = {c['id']: c for c in D['extraction']}
    labels = {k: dict(x) for k, x in ex[contest]['labels'].items()}
    for k, x in (override or {}).items(): labels[k] = {**labels.get(k, {}), **x}
    return labels

def simulate(s, prof):
    st, ev, now = s['prior_state'], s['event'], datetime.fromisoformat(s['now'])
    r = dict(decision='silent', reason_code=None, outputs=[], ics_approval_requests=0, notifications=0)
    def ics_gate(changed):
        return (ev.get('tier') == 'official' and st.get('ics') != 'rejected'
                and (st.get('ics') is None or 'deadline' in changed))
    if st.get('seen'):
        if st.get('submitted'): r['reason_code'] = 'resolved'
        elif ev['type'] == 'tick':
            dl = parse_deadline(merged_labels(s['contest'], s.get('labels_override'))['deadline']['value'])
            if timedelta(0) < dl - now <= timedelta(hours=72) and not st.get('reminded'):
                r.update(decision='notify', reason_code='deadline_d3', outputs=['reminder'], notifications=1)
            else: r['reason_code'] = 'idle'
        elif ev.get('tier') == 'official' and ev.get('changed_fields'):
            ch = ev['changed_fields']
            r.update(decision='notify', reason_code='correction', notifications=1,
                     outputs=['brief_updated'] + (['schedule_row'] if 'deadline' in ch else []),
                     ics_approval_requests=int(ics_gate(ch)))
        else: r.update(reason_code='duplicate', outputs=['source_added'])
    else:
        if ev.get('tier') == 'listing_only':
            r.update(decision='hold', reason_code='source_unavailable', outputs=['check_needed'])
        else:
            c = conclude(merged_labels(s['contest'], s.get('labels_override')), prof)
            if c == 'eligible':
                r.update(decision='notify', reason_code='eligible_new', outputs=['brief', 'schedule_row'], notifications=1,
                         ics_approval_requests=int(ics_gate([])))
            else:
                kind, code = c.split('/')
                r.update(decision='hold' if kind == 'hold' else 'silent', reason_code=code,
                         outputs=['check_needed'] if kind == 'hold' else [])
    r['interrupts'] = r['ics_approval_requests']
    return r

# 1) 추출: 근거 대조 + 결론 재계산 + 기준선
BASE = {'individual_ok': True, 'age_min': None, 'age_max': None, 'offline_stage': False,
        'offline_location': None, 'english_required': False, 'deadline': None}
fields = amb_n = base_hit = base_n = base_concl = 0
for c in D['extraction']:
    txt = norm((ROOT / c['notice']).read_text(encoding='utf-8').split('---', 2)[2])
    for f, l in c['labels'].items():
        fields += 1
        if l.get('evidence') and norm(l['evidence']) not in txt:
            errors.append(f'근거 없음 {c["id"]}.{f}: {l["evidence"]}')
        if f == 'deadline': parse_deadline(l['value'])  # 파싱 실패 시 예외
        if l.get('ambiguous'): amb_n += 1; continue
        base_n += 1; base_hit += (BASE[f] == l.get('value'))
    for p in ('A', 'B'):
        got = conclude(c['labels'], D['profiles'][p])
        if got != c['conclusion'][p]: errors.append(f'결론 불일치 {c["id"]} {p}: 규칙={got} 라벨={c["conclusion"][p]}')
    bl = {f: {'value': BASE[f]} for f in BASE}
    base_concl += (conclude(bl, D['profiles']['A']) == c['conclusion']['A'])

# 2) 시나리오: 형식 + 규칙 재계산
keys = {'decision', 'reason_code', 'outputs', 'ics_approval_requests', 'interrupts', 'notifications', 'content_checks'}
ids = [s['id'] for s in D['scenarios']]
if len(set(ids)) != len(ids): errors.append('시나리오 id 중복')
by_base = {}
for s in D['scenarios']:
    e = s['expect']
    if set(e) != keys: errors.append(f'expect 키 불일치 {s["id"]}: {sorted(set(e) ^ keys)}')
    if e['reason_code'] not in D['reason_codes']: errors.append(f'미정의 reason_code {s["id"]}')
    for o in e['outputs']:
        if o not in D['outputs_spec']: errors.append(f'미정의 output {s["id"]}: {o}')
    if s['event'].get('notice') and not (ROOT / s['event']['notice']).exists():
        errors.append(f'입력 문서 없음 {s["id"]}: {s["event"]["notice"]}')
    got = simulate(s, D['profiles']['A'])
    for k in keys - {'content_checks'}:
        a, b = got[k], e[k]
        if (sorted(a) if k == 'outputs' else a) != (sorted(b) if k == 'outputs' else b):
            errors.append(f'시나리오 기대값 불일치 {s["id"]}.{k}: 규칙={a} 라벨={b}')
    by_base[s['contest']] = by_base.get(s['contest'], 0) + 1

# 3) 해시
h = hashlib.sha256()
files = sorted([ROOT / 'evals/cases.yaml'] + list((ROOT / 'data/notices').glob('*.md')) + list((ROOT / 'data/scenarios/variants').glob('*.md')))
for p in files:
    h.update(p.relative_to(ROOT).as_posix().encode()); h.update(p.read_bytes().replace(b'\r\n', b'\n'))

out += errors
out.append(f'추출 {len(D["extraction"])}건(필드 {fields}, ambiguous {amb_n}), 시나리오 {len(ids)}건, 오류 {len(errors)}')
out.append('시나리오 기반 공고별 건수: ' + ', '.join(f'{k} {v}' for k, v in sorted(by_base.items())))
out.append(f'기본값 기준선(all_default): 필드 {base_hit}/{base_n} = {base_hit/base_n:.1%}, 프로필 A 결론 {base_concl}/{len(D["extraction"])}')
out.append(f'고정 해시 대상 {len(files)}개 파일, SHA-256(LF 정규화): {h.hexdigest()}')
(ROOT / 'evals/check_report.txt').write_text('\n'.join(out) + '\n', encoding='utf-8')
sys.exit(1 if errors else 0)
