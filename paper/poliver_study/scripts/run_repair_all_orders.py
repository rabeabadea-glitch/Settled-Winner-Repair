"""Checked repair of the PoliVer conflict groups under EVERY priority order of their policies.

usage: py -I -B run_repair_all_orders.py <smt-access-control-conflicts/src> <converted dataset folder> <out folder>
env:   Z3_LIBRARY

The thesis code is used unchanged:
  research.workflow.apply_precedence      source-order compilation
  research.workflow.refine_bounded        checked repair, listed pair selection
  extensions.settled_refinement.refine_settled   checked repair, settled-winner selection (K1)

For each conflict group (the converted files accepted by the importer; each file is one source):
- every permutation of the accepted policies is one priority order (first = highest);
- the authorized directions come from that order (higher source wins every Permit/Deny pair);
- the requirements (contracts) come from the AUTHORS' documented conflict requests: requests that the
  documentation lists more than once are merged, and the required decision is the documented decision of
  the highest-ranked policy among those the documentation names for that request;
- each repair is also run on the reversed rule list, to test order independence (K1);
- the settled output is compared with source-order compilation by Z3 (same Permit and Deny regions?);
- rules that apply to no request after repair are counted as retired (K2).
Nothing in the dataset or in the earlier results is changed.
"""
import collections, copy, itertools, json, re, sys, time
from pathlib import Path

SRC, DATA, OUT = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3])
OUT.mkdir(parents=True, exist_ok=True)
# reuse merge / ground_truth / attr_for of the detection pipeline (its part before the run loop)
pipeline = (Path(__file__).parent / 'run_thesis_pipeline.py').read_text(encoding='utf-8').split('\nsummary, allrows, allw')[0]
sys.argv = [sys.argv[0], SRC, str(DATA), str(OUT)]
exec(pipeline)
sys.path.insert(0, SRC)
from pcproof.model import normalize, fingerprint, transitive, conj, neg, disj, atom  # noqa: E402
from pcproof.verify import Verifier, audit  # noqa: E402
from research import workflow  # noqa: E402
from extensions.settled_refinement import refine_settled  # noqa: E402

TIMEOUT_MS, MAX_IT = 10000, 100
COMB = re.compile(r'\*\*Conflict with `combined:\w+:(\d+)` \(Pair \d+\):\*\*.*?```\n(.*?)```(.*?)(?=\n\*\*Conflict with|\n## |\n---|\Z)', re.S)
COMB_DEC = re.compile(r'- `combined:\w+:(\d+)`[^\n]*?\*\*(Permit|Deny)\*\*')


def combined_witnesses(md):
    out = []
    for m in COMB.finditer(md):
        req = dict(l.split(' = ', 1) for l in m.group(2).strip().splitlines() if ' = ' in l)
        req = {k.replace('_', '-') if k.startswith('environment.') or k.startswith('resource.') or k.startswith('subject.') else k: v
               for k, v in req.items()}
        dec = {int(p): d for p, d in COMB_DEC.findall(m.group(3))}
        if len(dec) == 2:
            out.append({'label': 'pair', 'request': req, 'decisions': dec})
    return out


def doc_name(n):
    """'environment.time-calendar' -> 'time-calendar'; documentation uses several spellings."""
    return n.split('.', 1)[1] if n.startswith('environment.') else n


def request_atoms(req, p, meta):
    atoms, notes = [], []
    for n, val in req.items():
        a = attr_for(doc_name(n), meta) or attr_for(doc_name(n).replace('_', '-'), meta)
        if a is None:
            notes.append('unmapped ' + n)
            continue
        d = p['attributes'][a]
        if d['type'] == 'enum':
            atoms.append(atom(a, 'eq', val if val in d['values'] else OTHER))
            if val not in d['values']:
                notes.append(f'{n}={val} read as OTHER')
        elif d['type'] == 'int':
            if val.lstrip('-').isdigit() and d['min'] <= int(val) <= d['max']:
                atoms.append(atom(a, 'eq', int(val)))
            else:
                notes.append(f'{n}={val} left free')
        else:
            atoms.append(atom(a, 'eq', val.lower() == 'true'))
    return atoms, notes


def same_decisions(a, b):
    """Z3: do two models give every request the same Permit region and the same Deny region?"""
    v = Verifier(a, TIMEOUT_MS)
    res = {}
    for eff in ('Permit', 'Deny'):
        x = disj(*(r['condition'] for r in a['rules'] if r['effect'] == eff))
        y = disj(*(r['condition'] for r in b['rules'] if r['effect'] == eff))
        res[eff] = v.check(disj(conj(x, neg(y)), conj(y, neg(x))))['status']
    return res['Permit'] == 'UNSAT' and res['Deny'] == 'UNSAT', res


def retired(model):
    v = Verifier(model, TIMEOUT_MS)
    return sorted(r['id'] for r in model['rules'] if v.check(r['condition'])['status'] == 'UNSAT')


def brief(res):
    return {'status': res['status'], 'reason': res.get('reason'), 'committed': bool(res.get('committed')),
            'steps': len(res.get('iterations', [])), 'after_sha256': res.get('after_sha256')}


groups = [DATA / 'Conflicts' / 'Easy', DATA / 'Conflicts' / 'Medium', DATA / 'Conflicts' / 'Hard', DATA / 'Combined (completeness - conflicts)']
rows, summary = [], {}
for g in groups:
    files = sorted(g.glob('*.xml'))
    parsed = {}
    for f in files:
        k = 'P%02d' % int(re.search(r'_(\d+)\.xml$', f.name).group(1))
        try:
            parsed[k] = xacml.parse_file(f, k)
        except Exception:
            pass
    base, meta = merge(parsed)
    md = '\n'.join(p.read_text(encoding='utf-8') for p in sorted(g.glob('*.md')))
    wits = ground_truth(md)[1] + (combined_witnesses(md) if 'Combined' in g.name else [])
    # merge documented requests: one requirement region per distinct request, with every documented decision
    merged = collections.OrderedDict()
    for w in wits:
        key = json.dumps(w['request'], sort_keys=True)
        e = merged.setdefault(key, {'request': w['request'], 'decisions': {}, 'labels': []})
        e['labels'].append(w['label'])
        for pol, d in w['decisions'].items():
            if e['decisions'].get(pol, d) != d:
                raise SystemExit(f'documentation gives {pol} two decisions for one request in {g}')
            e['decisions'][pol] = d
    usable = []
    for e in merged.values():
        named = {'P%02d' % k: d for k, d in e['decisions'].items()}
        if not set(named) <= set(parsed):
            continue  # a documented policy was rejected by the importer
        atoms, notes = request_atoms(e['request'], base, meta)
        usable.append({**e, 'named': named, 'when': conj(*atoms), 'notes': notes})
    gname = g.relative_to(DATA).as_posix()
    gsum = collections.Counter()
    for order in itertools.permutations(sorted(parsed)):
        rank = {s: i for i, s in enumerate(order)}
        m = copy.deepcopy(base)
        m['precedence'] = [{'higher': a, 'lower': b, 'approval_id': 'POLIVER_ORDER_' + '>'.join(order)} for a, b in zip(order, order[1:])]
        m['invariants'] = []
        for i, e in enumerate(usable):
            top = min(e['named'], key=rank.get)
            m['invariants'].append({'id': f'doc-request-{i + 1}', 'required': e['named'][top], 'when': e['when']})
        m = normalize(m)
        closure = transitive((e['higher'], e['lower']) for e in m['precedence'])
        choices = [{'winner': a['id'], 'loser': b['id']} for a in m['rules'] for b in m['rules']
                   if a['source'] != b['source'] and a['effect'] != b['effect'] and (a['source'], b['source']) in closure]
        common = {'approval_id': 'POLIVER_ORDER_' + '>'.join(order), 'policy_sha256': fingerprint(m)}
        prec_ap = {**common, 'operation': 'apply_precedence', 'edges': copy.deepcopy(m['precedence'])}
        ref_ap = {**common, 'operation': 'bounded_refinement', 'choices': choices}
        rev = copy.deepcopy(m)
        rev['rules'] = list(reversed(rev['rules']))
        rev = normalize(rev)
        ref_rev = {**ref_ap, 'policy_sha256': fingerprint(rev)}
        t = time.perf_counter()
        det = audit(m, 'exhaustive', TIMEOUT_MS)
        prec = workflow.apply_precedence(m, prec_ap, TIMEOUT_MS)
        settled = refine_settled(m, ref_ap, MAX_IT, TIMEOUT_MS)
        settled_rev = refine_settled(rev, ref_rev, MAX_IT, TIMEOUT_MS)
        listed = workflow.refine_bounded(m, ref_ap, MAX_IT, TIMEOUT_MS)
        listed_rev = workflow.refine_bounded(rev, ref_rev, MAX_IT, TIMEOUT_MS)
        row = {'group': gname, 'order': '>'.join(order), 'rules': len(m['rules']), 'requirements': len(m['invariants']),
               'requirement_kinds': dict(collections.Counter(i['required'] for i in m['invariants'])),
               'sat_pairs_before': sum(r['status'] == 'SAT' for r in det['results']),
               'precedence': {'status': prec['status'], 'final_label': prec.get('final_scoped_label')},
               'settled': brief(settled), 'settled_reversed_rules': brief(settled_rev),
               'listed': brief(listed), 'listed_reversed_rules': brief(listed_rev)}
        # K1: same outcome for both rule-list orders? (same status and, if committed, same decisions)
        def outcome_same(a, b):
            if a['status'] != b['status']:
                return False
            if not a.get('committed'):
                return True
            return same_decisions(a['policy'], b['policy'])[0]
        row['settled_order_independent'] = outcome_same(settled, settled_rev)
        row['listed_order_independent'] = outcome_same(listed, listed_rev)
        if settled.get('committed'):
            post = audit(settled['policy'], 'exhaustive', TIMEOUT_MS)
            row['settled']['sat_pairs_after'] = sum(r['status'] == 'SAT' for r in post['results'])
            row['settled']['retired_rules'] = retired(settled['policy'])
            if prec.get('committed'):
                eq_, detail = same_decisions(settled['policy'], prec['policy'])
                row['settled_equals_precedence'] = eq_
                row['settled_vs_precedence_z3'] = detail
        else:
            ls = settled.get('checks', {}).get('last_scan')
            if ls:
                row['settled']['sat_pairs_left'] = sum(r['status'] == 'SAT' for r in ls['results'])
            failing = [c['id'] for c in settled.get('checks', {}).get('contracts', []) if not c['passed']]
            if failing:
                row['settled']['failing_requirements'] = failing
        row['seconds'] = round(time.perf_counter() - t, 2)
        rows.append(row)
        gsum[(row['settled']['status'], row['settled']['reason'])] += 1
        print(json.dumps({k: row[k] for k in ('group', 'order', 'sat_pairs_before', 'settled', 'listed', 'settled_order_independent',
                                              'listed_order_independent')} | {'eq_prec': row.get('settled_equals_precedence')}), flush=True)
    summary[gname] = {'accepted_policies': sorted(parsed), 'orders': sum(gsum.values()),
                      'documented_requests_used_as_requirements': len(usable),
                      'requirement_notes': sorted({n for e in usable for n in e['notes']}),
                      'settled_outcomes': {f'{a} / {b}': n for (a, b), n in gsum.items()}}

tot = {
    'orders': len(rows),
    'settled_accepted': sum(r['settled']['status'] == 'ACCEPTED' for r in rows),
    'listed_accepted': sum(r['listed']['status'] == 'ACCEPTED' for r in rows),
    'settled_order_independent': sum(r['settled_order_independent'] for r in rows),
    'listed_order_independent': sum(r['listed_order_independent'] for r in rows),
    'settled_accepted_with_0_conflicts_left': sum(r['settled'].get('sat_pairs_after') == 0 for r in rows),
    'settled_equals_precedence_when_both_committed': sum(r.get('settled_equals_precedence') is True for r in rows),
    'settled_differs_from_precedence': sum(r.get('settled_equals_precedence') is False for r in rows),
    'orders_with_retired_rules': sum(bool(r['settled'].get('retired_rules')) for r in rows),
}
summary['TOTAL'] = tot
json.dump(rows, open(OUT / 'repair_rows.json', 'w', encoding='utf-8'), indent=1)
json.dump(summary, open(OUT / 'repair_summary.json', 'w', encoding='utf-8'), indent=1)
print(json.dumps(summary, indent=1))
