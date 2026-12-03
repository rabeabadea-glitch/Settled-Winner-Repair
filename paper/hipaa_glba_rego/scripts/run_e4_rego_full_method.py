"""HIPAA vs GLBA (E4) in Rego: the complete method of the thesis on every pair, starting from the Rego files.

usage: py -I -B run_e4_rego_full_method.py [workers]

Input (read only): Dataset_v2_2026-11-27/part2_regulatory_extension/E4_privacylfp_rego/{literal,bridged}/<pair>/
  conditions.rego, wrapper.rego, manifest.json   (696 pair folders, one HIPAA Permit and one GLBA Deny rule each;
  the family has 305 attributes, above the 64-attribute cap of the importer, so it is checked pair by pair).
Thesis code, unchanged: research.rego.roundtrip (Rego intake), pcproof.verify.audit (exhaustive Z3),
research.workflow.apply_precedence (source-order compilation), research.workflow.refine_bounded (checked, listed),
extensions.settled_refinement.refine_settled (checked, settled-winner selection), research.rego.generate (Rego output).

For every pair:
 1. intake  : read the Rego back into the common model; it must equal the saved pair model (Dataset v2).
 2. verify  : exhaustive Z3 audit of the one eligible pair.
 3. resolve : for each conflicting pair, under BOTH priority orders (HIPAA over GLBA, GLBA over HIPAA), with two
              requirements that state what that order means, written before the run:
                overlap      : requests both rules govern get the decision of the higher source;
                loser-kept   : requests only the lower rule governs keep the lower rule's decision.
              These requirements follow from the order itself; they are not independent legal requirements.
 4. check   : Z3 audit of the output (no conflict left), rules that apply to no request (retired), and whether the
              checked output and source-order compilation make the same decisions.
 5. output  : the accepted output is written as Rego by the thesis generator, compiled by OPA, and OPA is asked
              for three requests found by Z3 on the input: one in the overlap, one only the higher rule governs and
              one only the lower rule governs. The expected decision is written from the order, and also computed
              by pcproof.model.evaluate on the output model.
 6. cost    : wall time of every step.
Outputs: ../results/rows.json, ../results/summary.json, ../results/repaired_rego/<order>/<variant>/<pair>/.
"""
import collections, copy, json, os, subprocess, sys, time
from multiprocessing import Pool
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
EVID = HERE.parents[1]
DS = EVID / 'Dataset_v2_2026-11-27'
REGO_IN = DS / 'part2_regulatory_extension/E4_privacylfp_rego'
REPO = EVID / 'GitHub_Push_2026-11-21/smt-access-control-conflicts'
DEPS = EVID / 'External_Dataset_Study_2026-09/experiments/new_datasets/runtime/python_packages'
OPA = EVID.parent / '9_Archive/Thesis_Development_2026-09_to_11-20/Research_Completion/tools/opa/opa_windows_amd64.exe'
OUT = HERE.parent / 'results'
os.environ['Z3_LIBRARY'] = str(DEPS / 'z3/lib/libz3.dll')
if os.name == 'nt':
    os.add_dll_directory(str(DEPS / 'z3/lib'))
sys.path.insert(0, str(REPO / 'src'))
from pcproof.model import normalize, fingerprint, conj, neg, evaluate  # noqa: E402
from pcproof.verify import Verifier, audit  # noqa: E402
from research import rego, workflow  # noqa: E402
from extensions.settled_refinement import refine_settled  # noqa: E402

TIMEOUT_MS, MAX_IT = 10000, 20
ORDERS = (('HIPAA', 'GLBA'), ('GLBA', 'HIPAA'))


def opa(args, stdin=None):
    p = subprocess.run([str(OPA)] + args, input=stdin, capture_output=True, text=True)
    return p.returncode, p.stdout, p.stderr


def opa_decision(folder, request):
    code, out, err = opa(['eval', '--format', 'json', '--stdin-input', '-d', str(folder / 'conditions.rego'),
                          '-d', str(folder / 'wrapper.rego'), 'data.thesis.result'], json.dumps(request))
    if code:
        return 'OPA_ERROR: ' + err.strip()[:200]
    return json.loads(out)['result'][0]['expressions'][0]['value']['decision']


def decide(model, req):
    eff = {r['effect'] for r in model['rules'] if evaluate(r['condition'], req)}
    return 'Conflict' if len(eff) == 2 else (eff.pop() if eff else 'NotApplicable')


def same_decisions(a, b):
    v = Verifier(a, TIMEOUT_MS)
    res = {}
    for eff in ('Permit', 'Deny'):
        x = [r['condition'] for r in a['rules'] if r['effect'] == eff]
        y = [r['condition'] for r in b['rules'] if r['effect'] == eff]
        x = x[0] if len(x) == 1 else {'op': 'or', 'args': x} if x else False
        y = y[0] if len(y) == 1 else {'op': 'or', 'args': y} if y else False
        res[eff] = v.check({'op': 'or', 'args': [conj(x, neg(y)), conj(y, neg(x))]})['status']
    return res['Permit'] == 'UNSAT' and res['Deny'] == 'UNSAT'


def brief(res):
    return {'status': res['status'], 'reason': res.get('reason'), 'committed': bool(res.get('committed')),
            'steps': len(res.get('iterations', []))}


def one(job):
    variant, folder = job
    folder = Path(folder)
    row = {'variant': variant, 'pair': folder.name}
    t = time.perf_counter()
    m = rego.roundtrip((folder / 'conditions.rego').read_text(encoding='utf-8'),
                       (folder / 'wrapper.rego').read_text(encoding='utf-8'),
                       json.loads((folder / 'manifest.json').read_text(encoding='utf-8')))
    m = normalize(m)
    row['intake_s'] = round(time.perf_counter() - t, 3)
    row['attributes'] = len(m['attributes'])
    t = time.perf_counter()
    det = audit(m, 'exhaustive', TIMEOUT_MS)
    row['verify_s'] = round(time.perf_counter() - t, 3)
    row['z3'] = det['results'][0]['status']
    row['model_sha256'] = fingerprint(m)
    row['orders'] = {}
    if row['z3'] != 'SAT':
        return row
    by_src = {r['source']: r for r in m['rules']}
    for hi, lo in ORDERS:
        w, l = by_src[hi], by_src[lo]
        o = {}
        mm = copy.deepcopy(m)
        mm['precedence'] = [{'higher': hi, 'lower': lo, 'approval_id': f'E4_ORDER_{hi}_OVER_{lo}'}]
        mm['invariants'] = [
            {'id': 'overlap', 'required': w['effect'], 'when': conj(w['condition'], l['condition'])},
            {'id': 'loser-kept', 'required': l['effect'], 'when': conj(l['condition'], neg(w['condition']))}]
        mm = normalize(mm)
        common = {'approval_id': f'E4_ORDER_{hi}_OVER_{lo}', 'policy_sha256': fingerprint(mm)}
        prec_ap = {**common, 'operation': 'apply_precedence', 'edges': copy.deepcopy(mm['precedence'])}
        ref_ap = {**common, 'operation': 'bounded_refinement', 'choices': [{'winner': w['id'], 'loser': l['id']}]}
        t = time.perf_counter()
        prec = workflow.apply_precedence(mm, prec_ap, TIMEOUT_MS)
        o['precedence_s'] = round(time.perf_counter() - t, 3)
        t = time.perf_counter()
        settled = refine_settled(mm, ref_ap, MAX_IT, TIMEOUT_MS)
        o['settled_s'] = round(time.perf_counter() - t, 3)
        listed = workflow.refine_bounded(mm, ref_ap, MAX_IT, TIMEOUT_MS)
        o['precedence'] = {'status': prec['status'], 'committed': bool(prec.get('committed'))}
        o['settled'], o['listed'] = brief(settled), brief(listed)
        # where are the three probe regions on the INPUT model (Z3 witnesses)
        v = Verifier(m, TIMEOUT_MS)
        regions = {'overlap': conj(w['condition'], l['condition']),
                   'higher_only': conj(w['condition'], neg(l['condition'])),
                   'lower_only': conj(l['condition'], neg(w['condition']))}
        expect = {'overlap': w['effect'], 'higher_only': w['effect'], 'lower_only': l['effect']}
        probes = {}
        for k, e in regions.items():
            c = v.check(e)
            probes[k] = c['witness'] if c['status'] == 'SAT' else None
        o['empty_regions'] = sorted(k for k, p in probes.items() if p is None)
        if prec.get('committed'):
            pv = Verifier(prec['policy'], TIMEOUT_MS)
            o['precedence']['retired'] = sorted(r['id'] for r in prec['policy']['rules']
                                                if pv.check(r['condition'])['status'] == 'UNSAT')
        if settled.get('committed'):
            p = settled['policy']
            t = time.perf_counter()
            post = audit(p, 'exhaustive', TIMEOUT_MS)
            o['post_check_s'] = round(time.perf_counter() - t, 3)
            o['settled']['sat_pairs_after'] = sum(r['status'] == 'SAT' for r in post['results'])
            pv = Verifier(p, TIMEOUT_MS)
            o['settled']['retired'] = sorted(r['id'] for r in p['rules'] if pv.check(r['condition'])['status'] == 'UNSAT')
            o['settled_equals_listed'] = bool(listed.get('committed')) and same_decisions(p, listed['policy'])
            o['settled_equals_precedence'] = bool(prec.get('committed')) and same_decisions(p, prec['policy'])
            # output: Rego from the thesis generator, OPA on the three probes
            t = time.perf_counter()
            cond, wrap, man = rego.generate(normalize({**p, 'precedence': [], 'invariants': []}))
            of = OUT / 'repaired_rego' / f'{hi}_over_{lo}' / variant / folder.name
            of.mkdir(parents=True, exist_ok=True)
            (of / 'conditions.rego').write_text(cond, encoding='utf-8', newline='\n')
            (of / 'wrapper.rego').write_text(wrap, encoding='utf-8', newline='\n')
            (of / 'manifest.json').write_text(json.dumps(man, indent=1, sort_keys=True) + '\n', encoding='utf-8', newline='\n')
            o['opa_compiles'] = opa(['check', str(of / 'conditions.rego'), str(of / 'wrapper.rego')])[0] == 0
            o['opa'] = {}
            for k, req in probes.items():
                if req is None:
                    continue
                o['opa'][k] = {'expected': expect[k], 'model': decide(p, req), 'opa': opa_decision(of, req)}
            o['output_s'] = round(time.perf_counter() - t, 3)
            o['opa_all_agree'] = all(x['expected'] == x['model'] == x['opa'] for x in o['opa'].values())
        else:
            ls = settled.get('checks', {}).get('last_scan')
            if ls:
                o['settled']['sat_pairs_left'] = sum(r['status'] == 'SAT' for r in ls['results'])
        row['orders'][f'{hi}>{lo}'] = o
    return row


if __name__ == '__main__':
    workers = int(sys.argv[1]) if len(sys.argv) > 1 else 4
    OUT.mkdir(parents=True, exist_ok=True)
    jobs = [(v, str(f)) for v in ('literal', 'bridged') for f in sorted((REGO_IN / v).iterdir()) if f.is_dir()]
    saved = json.load(open(DS / 'ground_truth/E4_privacylfp_pair_models_cpm.json', encoding='utf-8'))
    t0 = time.perf_counter()
    rows = []
    with Pool(workers) as pool:
        for n, r in enumerate(pool.imap(one, jobs, chunksize=4)):
            rows.append(r)
            if n % 25 == 0:
                print(n, r['variant'], r['pair'], r['z3'], {k: v['settled']['status'] for k, v in r['orders'].items()},
                      round(time.perf_counter() - t0, 1), flush=True)
    # intake check: model read from Rego equals the saved pair model of Dataset v2
    for r in rows:
        permit, deny = r['pair'].split('__vs__')
        key = f"{r['variant']} {permit} vs {deny}"
        r['intake_equals_saved_model'] = key in saved and fingerprint(normalize(saved[key])) == r['model_sha256']
    S = {'pair_folders': len(rows), 'elapsed_s': round(time.perf_counter() - t0, 1), 'workers': workers,
         'opa': opa(['version'])[1].splitlines()[0]}
    for v in ('literal', 'bridged'):
        rs = [r for r in rows if r['variant'] == v]
        s = {'pairs': len(rs), 'intake_accepted': len(rs),
             'intake_equals_saved_model': sum(r['intake_equals_saved_model'] for r in rs),
             'z3': dict(collections.Counter(r['z3'] for r in rs)),
             'median_intake_s': sorted(r['intake_s'] for r in rs)[len(rs) // 2],
             'median_verify_s': sorted(r['verify_s'] for r in rs)[len(rs) // 2]}
        for hi, lo in ORDERS:
            os_ = [r['orders'][f'{hi}>{lo}'] for r in rs if f'{hi}>{lo}' in r['orders']]
            if not os_:
                continue
            acc = [o for o in os_ if o['settled']['committed']]
            s[f'{hi}>{lo}'] = {
                'conflicting_pairs': len(os_),
                'settled': dict(collections.Counter(f"{o['settled']['status']} / {o['settled']['reason']}" for o in os_)),
                'listed': dict(collections.Counter(f"{o['listed']['status']} / {o['listed']['reason']}" for o in os_)),
                'precedence_committed': sum(o['precedence']['committed'] for o in os_),
                'precedence_retired_a_rule': sum(bool(o['precedence'].get('retired')) for o in os_),
                'lower_rule_wholly_inside_higher': sum('lower_only' in o['empty_regions'] for o in os_),
                'accepted_with_0_conflicts_left': sum(o['settled'].get('sat_pairs_after') == 0 for o in acc),
                'accepted_with_retired_rule': sum(bool(o['settled'].get('retired')) for o in acc),
                'settled_equals_listed': sum(bool(o.get('settled_equals_listed')) for o in acc),
                'settled_equals_precedence': sum(bool(o.get('settled_equals_precedence')) for o in acc),
                'opa_compiles': sum(bool(o.get('opa_compiles')) for o in acc),
                'opa_probes': sum(len(o.get('opa', {})) for o in acc),
                'opa_probes_agree': sum(sum(x['expected'] == x['model'] == x['opa'] for x in o.get('opa', {}).values()) for o in acc),
                'median_settled_s': sorted(o['settled_s'] for o in os_)[len(os_) // 2],
                'max_settled_s': max(o['settled_s'] for o in os_)}
        S[v] = s
    json.dump(rows, open(OUT / 'rows.json', 'w', encoding='utf-8'), indent=1)
    json.dump(S, open(OUT / 'summary.json', 'w', encoding='utf-8'), indent=1)
    print(json.dumps(S, indent=1))
