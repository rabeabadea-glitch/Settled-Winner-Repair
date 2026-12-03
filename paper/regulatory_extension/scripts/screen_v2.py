"""C2 on corpus v2: the archived thesis screening code (same code, model and thresholds as the thesis screening run).

usage: py -I -B screen_v2.py <smt root> <corpus_v2.xml> <out folder>
env:   Z3_LIBRARY

Reuses screen() and summarize() of Final_Dataset_Review_2026-11-28/work/screen_check.py, which load the archived
executed_source/screening.py and the all-MiniLM-L6-v2 model. As a control, the same code is run on v1
(the 25 v1 rules, read from the v2 file) so its numbers can be compared with that earlier check (23 kept, 7 of 7).
Labels (SAT/UNSAT) come from the thesis Z3 verifier in exhaustive mode.
"""
import json, os, sys
from pathlib import Path

ROOT, CORPUS, OUT = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
OUT.mkdir(parents=True, exist_ok=True)
HERE = Path(__file__).resolve().parent
SC = HERE.parents[1] / 'Final_Dataset_Review_2026-11-28' / 'work' / 'screen_check.py'
code = SC.read_text(encoding='utf-8').split('\nresults, allrows = {}, []')[0]
g = {'__file__': str(SC), '__name__': 'screen_check_functions'}
exec(compile(code, str(SC), 'exec'), g)
os.environ.setdefault('OPA', 'unused')
os.environ.setdefault('BALANA_CP', 'unused')
sys.argv = [sys.argv[0], str(ROOT), str(CORPUS), str(OUT), 'A2_all_54_rules']
sys.path.insert(0, str(HERE))
import case_study_v2 as v2  # noqa: E402
from pcproof.verify import audit  # noqa: E402
from pcproof.model import normalize  # noqa: E402

model, _ = v2.build_model()
v1_model = json.loads((ROOT / 'results' / 'case_study' / 'model_scenario_A.json').read_text(encoding='utf-8'))
v1_rule_ids = {r['id'] for r in v1_model['rules']}
results, rows_all = {}, []
# Two attribute namings: the case-study names (action, legal_hold, ...) and the AttributeId-tail names used by the
# earlier screen check's input (action_id, under_legal_hold, ...). The screen reads attribute names as text.
desc = json.loads((OUT.parent / 'case_study_v2' / 'attribute_descriptors.json').read_text(encoding='utf-8'))
tail = {n: d['AttributeId'].rsplit(':', 1)[-1].replace('-', '_') for n, d in desc.items()}


def renamed(m):
    def f(e):
        if isinstance(e, bool):
            return e
        if e['op'] in ('and', 'or'):
            return {**e, 'args': [f(x) for x in e['args']]}
        if e['op'] == 'not':
            return {**e, 'arg': f(e['arg'])}
        return {**e, 'attr': tail[e['attr']]}
    return normalize({**m, 'attributes': {tail[a]: d for a, d in m['attributes'].items()},
                      'rules': [{**r, 'condition': f(r['condition'])} for r in m['rules']]})


base_v1 = normalize({**model, 'rules': [r for r in model['rules'] if r['id'] in v1_rule_ids], 'invariants': [], 'precedence': []})
base_v2 = normalize({**model, 'invariants': [], 'precedence': []})
for name, m in [('v1_25_rules_case_study_names', base_v1), ('v1_25_rules_attributeid_names_control', renamed(base_v1)),
                ('v2_54_rules_case_study_names', base_v2), ('v2_54_rules_attributeid_names', renamed(base_v2))]:
    det = audit(m, 'exhaustive', 10000)
    eff = {r['id']: r['effect'] for r in m['rules']}
    labels = {}
    for r in det['results']:
        a, b = r['pair']
        p, d = (a, b) if eff[a] == 'Permit' else (b, a)
        labels[(p, d)] = r['status']
    rows = g['screen'](m, labels)
    results[name] = g['summarize'](rows)
    sat_rows = [r for r in rows if r['status'] == 'SAT']
    results[name]['SAT_pairs_dropped_by_serial'] = [[r['permit'], r['deny']] for r in sat_rows if not (r['E'] and r['N'] and r['G'])]
    rows_all += [dict(part=name, **{k: v for k, v in r.items() if not k.startswith('text_')}) for r in rows]
results['code'] = 'archived executed_source/screening.py via screen_check.py; thresholds %s / %s' % (g['S'].EMBED_THRESHOLD, g['S'].ENTITY_THRESHOLD)
json.dump(results, open(OUT / 'screen_v2_results.json', 'w', encoding='utf-8'), indent=1)
json.dump(rows_all, open(OUT / 'screen_v2_pairs.json', 'w', encoding='utf-8'), indent=1)
print(json.dumps(results, indent=1))
