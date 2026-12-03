"""K1 on corpus v2: does the checked repair give the same result whatever order the rules are listed in?

usage: py -B order_study_v2.py <smt root> <corpus_v2.xml> <out folder> <permutations> <workers> [scenario]
env:   Z3_LIBRARY (OPA and BALANA_CP are only read at import; any value works)

Same design as studies/order_study.py: the rules, authorized directions, requirements, iteration limit and solver
timeout stay fixed; only the list order of the rules changes ('frozen' = imported order, then N seeded shuffles
random.Random(f'{seed}:{scenario}:{k}')). Both pair-selection rules are run:
  listed  - research.workflow.refine_bounded (first conflicting authorized pair in list order)
  settled - extensions.settled_refinement.refine_settled (settled winner, ties by rule identifier)
Every committed output is compared with the frozen-order settled output by Z3 (same Permit and Deny regions).
"""
import copy, json, multiprocessing as mp, os, random, sys, time
from pathlib import Path

ROOT, CORPUS, OUT = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
N, WORKERS = int(sys.argv[4]), int(sys.argv[5])
SCEN = sys.argv[6] if len(sys.argv) > 6 else 'B2_F2_retranslated_F13_retired'
SEED = 20261027
os.environ.setdefault('OPA', 'unused')
os.environ.setdefault('BALANA_CP', 'unused')


def load():
    sys.argv = [sys.argv[0], str(ROOT), str(CORPUS), str(OUT), SCEN]
    sys.path.insert(0, str(Path(__file__).parent))
    import case_study_v2 as v2
    model, _ = v2.build_model()
    return v2, v2.scenario(model, SCEN)


def job(args):
    k, mode = args
    v2, m = load()
    from pcproof.model import normalize
    from research import workflow
    from extensions.settled_refinement import refine_settled
    cs = v2.cs
    m = copy.deepcopy(m)
    if k != 'frozen':
        random.Random(f'{SEED}:{SCEN}:{k}').shuffle(m['rules'])
    m = normalize(m)
    _, ref = cs.authorization(m)
    t = time.perf_counter()
    fn = workflow.refine_bounded if mode == 'listed' else refine_settled
    res = fn(m, ref, cs.MAX_ITERATIONS, cs.TIMEOUT_MS)
    row = {'order': k, 'mode': mode, 'status': res['status'], 'reason': res.get('reason'), 'steps': len(res['iterations']),
           'seconds': round(time.perf_counter() - t, 1), 'first_rule_ids': [r['id'] for r in m['rules'][:3]]}
    if res['iterations']:
        row['last_choice'] = res['iterations'][-1]['choice']
    if res.get('committed'):
        (OUT / 'outputs').mkdir(parents=True, exist_ok=True)
        (OUT / 'outputs' / f'{mode}_{k}.json').write_text(json.dumps(res['policy']), encoding='utf-8')
    print(json.dumps(row), flush=True)
    return row


def same(a, b):
    from pcproof.model import conj, neg, disj
    from pcproof.verify import Verifier
    v = Verifier(a, 10000)
    for eff in ('Permit', 'Deny'):
        x = disj(*(r['condition'] for r in a['rules'] if r['effect'] == eff))
        y = disj(*(r['condition'] for r in b['rules'] if r['effect'] == eff))
        if v.check(disj(conj(x, neg(y)), conj(y, neg(x))))['status'] != 'UNSAT':
            return False
    return True


if __name__ == '__main__':
    OUT.mkdir(parents=True, exist_ok=True)
    jobs = [(k, mode) for k in ['frozen'] + list(range(N)) for mode in ('settled', 'listed')]
    with mp.Pool(WORKERS) as pool:
        rows = pool.map(job, jobs, chunksize=1)
    load()
    ref_path = OUT / 'outputs' / 'settled_frozen.json'
    ref = json.loads(ref_path.read_text(encoding='utf-8')) if ref_path.exists() else None
    for r in rows:
        p = OUT / 'outputs' / f"{r['mode']}_{r['order']}.json"
        if ref is not None and p.exists():
            r['same_decisions_as_frozen_settled'] = same(ref, json.loads(p.read_text(encoding='utf-8')))
    summary = {'scenario': SCEN, 'orders': N + 1, 'seed': SEED}
    for mode in ('listed', 'settled'):
        rs = [r for r in rows if r['mode'] == mode]
        summary[mode] = {'accepted': sum(r['status'] == 'ACCEPTED' for r in rs), 'runs': len(rs),
                         'reasons': {x: sum(r['reason'] == x for r in rs) for x in {r['reason'] for r in rs}},
                         'same_decisions_as_frozen_settled': sum(r.get('same_decisions_as_frozen_settled') is True for r in rs),
                         'median_seconds': sorted(r['seconds'] for r in rs)[len(rs) // 2]}
    json.dump(rows, open(OUT / 'order_rows.json', 'w', encoding='utf-8'), indent=1)
    json.dump(summary, open(OUT / 'order_summary.json', 'w', encoding='utf-8'), indent=1)
    print(json.dumps(summary, indent=1))
