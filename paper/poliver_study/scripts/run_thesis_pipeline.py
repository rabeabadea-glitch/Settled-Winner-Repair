"""Run the thesis XACML importer (research/xacml.py) and the thesis Z3 verifier (pcproof.verify.audit),
both unchanged, on the PoliVer XACML dataset (Rosati, 2026 MSc thesis, University of Calgary).

usage: py -I -B run_thesis_pipeline.py <smt-access-control-conflicts/src> <xacml_policy_dataset folder> <results folder>

Method
- Each policy file is one source (the thesis convention). research.xacml.parse_file compiles the whole
  file, including its combining algorithms, into one Permit condition and one Deny condition.
- The files of one group (e.g. Conflicts/Easy, 4 files) are composed: attribute domains are merged
  (union of string literals plus one OTHER value; integer bounds widened), and audit() checks every
  cross-source Permit/Deny pair with Z3 in exhaustive mode.
- Ground truth is read from the authors' documentation (*.md): each '## Policy NN' section lists
  '### Conflicts with Policy MM' and, under it, documented conflict requests with each policy's decision.
- Each documented conflict request is also checked: Z3 is asked whether the request's stated attribute
  values are consistent with the Permit policy's Permit condition and the Deny policy's Deny condition.
"""
import collections, csv, itertools, json, re, sys
from pathlib import Path

sys.path.insert(0, sys.argv[1])
from research import xacml
from pcproof.model import normalize, conj, atom
from pcproof.verify import audit, Verifier

data, res = Path(sys.argv[2]), Path(sys.argv[3])
res.mkdir(parents=True, exist_ok=True)
OTHER = '__OTHER__'


def merge(parsed):
    """Compose per-file CPMs into one CPM with one source per file."""
    attrs, sources, rules, meta = {}, {}, [], {}
    for name, x in parsed.items():
        c = x['cpm']
        for a, d in c['attributes'].items():
            meta[a] = x['attributes'].get(a, meta.get(a))
            if a not in attrs:
                attrs[a] = json.loads(json.dumps(d))
                continue
            e = attrs[a]
            if d['type'] != e['type']:
                raise ValueError('type clash on ' + a)
            if d['type'] == 'enum':
                vals = {v for v in e['values'] + d['values'] if not v.startswith(OTHER)}
                e['values'] = sorted(vals) + [OTHER]
            elif d['type'] == 'int':
                e['min'], e['max'] = min(e['min'], d['min']), max(e['max'], d['max'])
        for s, v in c['sources'].items():
            sources[name] = v
        for r in c['rules']:
            rules.append({'id': name + '::' + r['effect'], 'source': name, 'effect': r['effect'], 'condition': r['condition']})
    # every enum keeps exactly one OTHER value
    for d in attrs.values():
        if d['type'] == 'enum':
            d['values'] = sorted(v for v in d['values'] if not v.startswith(OTHER)) + [OTHER]
    return normalize({'schema_version': 'cpm-1', 'attributes': attrs, 'sources': sources, 'rules': rules}), meta


SEC = re.compile(r'^## (?:Policy|PolicySet) (\d+)', re.M)
WITH = re.compile(r'^(?:### Conflicts with (?:Policy|PolicySet) |\*\*Conflict with `[^`]*:)(\d+)', re.M)  # second form: Combined group
CONF = re.compile(r'\*\*Conflict \((\w)\)[^\n]*\n```\n(.*?)```(.*?)(?=\n\*\*Conflict \(|\n### |\n## |\n---|\Z)', re.S)
DEC = re.compile(r'\*\*P(\d+)\*\*[^\n]*?\*\*(Permit|Deny)\*\*')


def ground_truth(md):
    pairs, wits = set(), []
    secs = [(m.start(), m.group(1)) for m in SEC.finditer(md)] + [(len(md), None)]
    for (s, me), (e, _) in zip(secs, secs[1:]):
        body = md[s:e]
        subs = [(m.start(), m.group(1)) for m in WITH.finditer(body)] + [(len(body), None)]
        for (a, other), (b, _) in zip(subs, subs[1:]):
            pairs.add(tuple(sorted((int(me), int(other)))))
            for c in CONF.finditer(body[a:b]):
                req = dict(l.split(' = ', 1) for l in c.group(2).strip().splitlines() if ' = ' in l)
                dec = {int(p): d for p, d in DEC.findall(c.group(3))}
                wits.append({'label': c.group(1), 'policies': (int(me), int(other)), 'request': req, 'decisions': dec})
    return pairs, wits


def attr_for(docname, meta):
    """Map a documentation attribute name (e.g. subject.role) to a CPM attribute."""
    tail = docname.split('.')[-1]
    cands = []
    for a, d in meta.items():
        aid = d['AttributeId']
        if docname == 'subject.type' and aid.endswith(':subject-type'):
            cands.append(a)
        elif docname.startswith('resource.') and aid.endswith(':resource:' + tail):
            cands.append(a)
        elif docname.startswith('subject.') and aid.endswith(':subject:' + tail):
            cands.append(a)
        elif '.' not in docname and aid.endswith(':' + docname):
            cands.append(a)
    return cands[0] if len(cands) == 1 else None


def run_group(folder):
    files = sorted(folder.glob('*.xml'))
    num = {f: int(re.search(r'_(\d+)\.xml$', f.name).group(1)) for f in files}
    parsed, rejected = {}, {}
    for f in files:
        try:
            parsed['P%02d' % num[f]] = xacml.parse_file(f, 'P%02d' % num[f])
        except Exception as e:  # report every rejection with its reason
            rejected['P%02d' % num[f]] = '%s: %s' % (type(e).__name__, e)
    md = '\n'.join(p.read_text(encoding='utf-8') for p in sorted(folder.glob('*.md')))
    truth, wits = ground_truth(md)
    out = {'files': len(files), 'accepted': sorted(parsed), 'rejected': rejected,
           'documented_conflicting_pairs': sorted('P%02d-P%02d' % p for p in truth)}
    if len(parsed) < 2:
        return out, []
    p, meta = merge(parsed)
    rep = audit(p, 'exhaustive')
    found = set()
    rows = []
    for x in rep['results']:
        a, b = (i.split('::')[0] for i in x['pair'])
        key = tuple(sorted((int(a[1:]), int(b[1:]))))
        if x['status'] == 'SAT':
            found.add(key)
        rows.append([folder.relative_to(data).as_posix(), x['pair'][0], x['pair'][1], x['status']])
    pairs_all = {tuple(sorted((int(a[1:]), int(b[1:])))) for a, b in itertools.combinations(sorted(parsed), 2)}
    tp, fp, fn = found & truth, found - truth, (truth & pairs_all) - found
    out.update(label=rep['label'], eligible_rule_pairs=rep['eligible_pairs'],
               rule_pair_status=dict(collections.Counter(r[3] for r in rows)),
               policy_pairs=len(pairs_all), z3_conflicting_pairs=sorted('P%02d-P%02d' % k for k in found),
               agree_conflict=len(tp), z3_only=sorted('P%02d-P%02d' % k for k in fp),
               docs_only=sorted('P%02d-P%02d' % k for k in fn),
               agree_no_conflict=len(pairs_all - truth - found), elapsed_ms=round(rep['elapsed_ms']))
    # documented witness requests
    v = Verifier(p, 2000, 0)
    rules = {r['id']: r for r in p['rules']}
    wres = []
    for w in wits:
        dec = w['decisions']
        if sorted(dec.values()) != ['Deny', 'Permit']:
            wres.append({**w, 'policies': list(w['policies']), 'status': 'UNPARSED_DECISIONS'})
            continue
        pp = next(k for k, d in dec.items() if d == 'Permit')
        dp = next(k for k, d in dec.items() if d == 'Deny')
        atoms, note = [], []
        for n, val in w['request'].items():
            a = attr_for(n, meta)
            if a is None:
                note.append('unmapped ' + n)
                continue
            d = p['attributes'][a]
            if d['type'] == 'enum':
                atoms.append(atom(a, 'eq', val if val in d['values'] else OTHER))
                if val not in d['values']:
                    note.append('%s=%s not in any policy, read as OTHER' % (n, val))
            elif d['type'] == 'int':
                iv = int(val)
                if d['min'] <= iv <= d['max']:
                    atoms.append(atom(a, 'eq', iv))
                else:
                    note.append('%s=%s outside bounded domain, left free' % (n, val))
            else:
                atoms.append(atom(a, 'eq', val.lower() == 'true'))
        pk, dk = 'P%02d' % pp, 'P%02d' % dp
        if pk not in parsed or dk not in parsed:
            wres.append({**w, 'policies': list(w['policies']), 'status': 'POLICY_REJECTED'})
            continue
        r = v.check(conj(*atoms, rules[pk + '::Permit']['condition'], rules[dk + '::Deny']['condition']))
        wres.append({'group': folder.relative_to(data).as_posix(), 'label': w['label'], 'permit_policy': pk, 'deny_policy': dk,
                     'request': w['request'], 'z3': r['status'], 'notes': note})
    out['documented_witnesses'] = len(wres)
    out['witness_status'] = dict(collections.Counter(x.get('z3', x.get('status')) for x in wres))
    return out, rows, wres


summary, allrows, allw = {}, [], []
for cat in ['Conflicts', 'Combined (completeness - conflicts)', 'Completeness']:
    groups = sorted({f.parent for f in (data / cat).rglob('*.xml')})
    for g in groups:
        r = run_group(g)
        name = g.relative_to(data).as_posix()
        summary[name] = r[0]
        if len(r) > 1:
            allrows += r[1]
        if len(r) > 2:
            allw += r[2]

with open(res / 'pairs.csv', 'w', newline='', encoding='utf-8') as fh:
    w = csv.writer(fh)
    w.writerow(['group', 'rule_a', 'rule_b', 'z3_status'])
    w.writerows(allrows)
json.dump(allw, open(res / 'documented_witnesses.json', 'w', encoding='utf-8'), indent=1)
json.dump(summary, open(res / 'summary.json', 'w', encoding='utf-8'), indent=1)
print(json.dumps(summary, indent=1))
