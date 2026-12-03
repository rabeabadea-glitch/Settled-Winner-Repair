"""Explain the outcomes of run_repair_all_orders.py, order by order (same inputs, same thesis code).

usage: py -I -B analyse_repair_orders.py <smt-access-control-conflicts/src> <converted dataset folder> <out folder>

For every priority order it records:
- for the settled checked repair: the step at which it stopped, the pair it was resolving, and (for a contract
  failure) which documented request fails and which policies' rules still apply there;
- for source-order compilation (apply_precedence): which rules it empties (silent retirement, K2) and
  which documented requests it gets wrong;
- for each documented request: whether a policy NOT named in the documentation also applies to it (which makes
  the documented two-policy answer incomplete).
"""
import collections, copy, itertools, json, sys
from pathlib import Path

src = (Path(__file__).parent / 'run_repair_all_orders.py').read_text(encoding='utf-8').split('\ngroups = [')[0]
exec(src)
from pcproof.repair import invariant_checks  # noqa: E402

out_rows = []
for g in [DATA / 'Conflicts' / 'Easy', DATA / 'Conflicts' / 'Medium', DATA / 'Conflicts' / 'Hard', DATA / 'Combined (completeness - conflicts)']:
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
    merged = collections.OrderedDict()
    for w in wits:
        e = merged.setdefault(json.dumps(w['request'], sort_keys=True), {'request': w['request'], 'decisions': {}})
        e['decisions'].update(w['decisions'])
    usable = []
    for e in merged.values():
        named = {'P%02d' % k: d for k, d in e['decisions'].items()}
        if set(named) <= set(parsed):
            atoms, notes = request_atoms(e['request'], base, meta)
            usable.append({**e, 'named': named, 'when': conj(*atoms)})
    v0 = Verifier(base, TIMEOUT_MS)
    # which compiled rules can apply to each documented request (region)?
    for i, e in enumerate(usable):
        e['applying_rules'] = sorted(r['id'] for r in base['rules'] if v0.check(conj(e['when'], r['condition']))['status'] == 'SAT')
        e['unnamed_policies_applying'] = sorted({x.split('::')[0] for x in e['applying_rules']} - set(e['named']))
    gname = g.relative_to(DATA).as_posix()
    for order in itertools.permutations(sorted(parsed)):
        rank = {s: i for i, s in enumerate(order)}
        m = copy.deepcopy(base)
        m['precedence'] = [{'higher': a, 'lower': b, 'approval_id': 'POLIVER_ORDER_' + '>'.join(order)} for a, b in zip(order, order[1:])]
        m['invariants'] = [{'id': f'doc-request-{i + 1}', 'required': e['named'][min(e['named'], key=rank.get)], 'when': e['when']}
                           for i, e in enumerate(usable)]
        m = normalize(m)
        closure = transitive((e['higher'], e['lower']) for e in m['precedence'])
        choices = [{'winner': a['id'], 'loser': b['id']} for a in m['rules'] for b in m['rules']
                   if a['source'] != b['source'] and a['effect'] != b['effect'] and (a['source'], b['source']) in closure]
        common = {'approval_id': 'POLIVER_ORDER_' + '>'.join(order), 'policy_sha256': fingerprint(m)}
        settled = refine_settled(m, {**common, 'operation': 'bounded_refinement', 'choices': choices}, MAX_IT, TIMEOUT_MS)
        prec = workflow.apply_precedence(m, {**common, 'operation': 'apply_precedence', 'edges': copy.deepcopy(m['precedence'])}, TIMEOUT_MS)
        row = {'group': gname, 'order': '>'.join(order), 'settled_status': settled['status'], 'settled_reason': settled.get('reason'),
               'settled_steps_tried': len(settled['iterations'])}
        if settled['iterations']:
            row['settled_last_choice'] = settled['iterations'][-1]['choice']
        if settled.get('reason') == 'FINAL_CONTRACT_VIOLATION_OR_UNRESOLVED':
            row['settled_failing_requirements'] = [c['id'] for c in settled['checks']['contracts'] if not c['passed']]
        if prec.get('committed'):
            p2 = prec['policy']
            row['precedence_retired_rules'] = retired(p2)
            row['precedence_failing_requirements'] = [c['id'] for c in invariant_checks(p2, TIMEOUT_MS) if not c['passed']]
            row['precedence_conflicts_left'] = sum(r['status'] == 'SAT' for r in audit(p2, 'exhaustive', TIMEOUT_MS)['results'])
        out_rows.append(row)
        print(json.dumps(row), flush=True)
    out_rows.append({'group': gname, 'documented_requests': [{'id': f'doc-request-{i + 1}', 'named_decisions': e['named'],
                     'applying_rules': e['applying_rules'], 'unnamed_policies_applying': e['unnamed_policies_applying']} for i, e in enumerate(usable)]})

json.dump(out_rows, open(OUT / 'analysis_rows.json', 'w', encoding='utf-8'), indent=1)
orders = [r for r in out_rows if 'order' in r]
summary = {
    'orders': len(orders),
    'settled_reasons': dict(collections.Counter(r['settled_reason'] for r in orders)),
    'precedence_committed': sum('precedence_retired_rules' in r for r in orders),
    'precedence_orders_retiring_rules': sum(bool(r.get('precedence_retired_rules')) for r in orders),
    'precedence_retired_rules_total': sum(len(r.get('precedence_retired_rules', [])) for r in orders),
    'precedence_orders_failing_a_documented_request': sum(bool(r.get('precedence_failing_requirements')) for r in orders),
    'precedence_orders_with_conflicts_left': sum(bool(r.get('precedence_conflicts_left')) for r in orders),
    'documented_requests_where_an_unnamed_policy_also_applies': sum(len([d for d in r['documented_requests'] if d['unnamed_policies_applying']])
                                                                    for r in out_rows if 'documented_requests' in r),
}
json.dump(summary, open(OUT / 'analysis_summary.json', 'w', encoding='utf-8'), indent=1)
print(json.dumps(summary, indent=1))
