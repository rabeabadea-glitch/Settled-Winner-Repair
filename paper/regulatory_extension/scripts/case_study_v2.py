"""The thesis case study (studies/case_study.py) run on the extended corpus v2 (54 rules, 14 sources).

usage: py -B case_study_v2.py <smt-access-control-conflicts root> <corpus_v2.xml> <out folder> <scenario>
env:   Z3_LIBRARY, OPA, BALANA_CP, and java on PATH

Everything the thesis case study does is reused by import, unchanged: the five methods (no edit, configured
precedence, unchecked subtraction, checked listed, checked settled), the OPA and Balana engine checks, and the
finite-oracle code (class Grid). Two things differ, both stated in the README:
  1. the precedence edges and requirements are those of v1 plus one entry per new family (below);
  2. the request space (1,870,672,320 requests) is too large for one dense array, so the same Grid code is run
     on every (action, record type) slice and the counts are summed. Every request is still checked.
Engine expectations come from the independent evaluator in studies/common.py.
"""
import copy, json, os, random, sys, time
from pathlib import Path

ROOT, CORPUS, OUT, SCEN = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]), sys.argv[4]
sys.path.insert(0, str(ROOT / 'studies'))
import case_study as cs  # noqa: E402  (module import only; its main() is not run and it writes nothing)
import common  # noqa: E402
from pcproof.model import normalize  # noqa: E402
from pcproof.verify import audit  # noqa: E402
from research import xacml, workflow  # noqa: E402
from extensions.settled_refinement import refine_settled  # noqa: E402

eq, lt, ge, AND = cs.eq, cs.lt, cs.ge, cs.AND
def ne(a, v): return {'op': 'ne', 'attr': a, 'value': v}


READABLE = dict(cs.READABLE)
READABLE.update({'urn:corp:env:sca-exemption': 'sca_exemption', 'urn:corp:subject:qualified-certificate-valid': 'qwac_valid'})
PRECEDENCE = cs.PRECEDENCE + [
    {'higher': 'MIFID2', 'lower': 'GDPR', 'basis': 'F8 GDPR Art. 17(3)(b): erasure does not apply where retention is a legal obligation'},
    {'higher': 'PSD2', 'lower': 'INTERNAL', 'basis': 'F9 statutory SCA duty (PSD2 Art. 97) over an internal product rule'},
    {'higher': 'BSA', 'lower': 'CCPA', 'basis': 'F10 CCPA s.1798.105(d) legal-obligation exception'},
    {'higher': 'GDPR', 'lower': 'ISO27001', 'basis': 'F11 a law over a voluntary standard (researcher assumption)'},
    {'higher': 'GDPR', 'lower': 'INTERNAL', 'basis': 'F12 the right of access may be restricted only by law (GDPR Art. 23), not by an internal rule'},
    {'higher': 'PCI_DSS', 'lower': 'INTERNAL', 'basis': 'F13 card-scheme contractual standard over a legacy internal rule (researcher assumption)'},
    {'higher': 'NIS2', 'lower': 'GDPR', 'basis': 'F14 GDPR Art. 6(1)(c) legal-obligation basis for incident notification'},
    {'higher': 'RTS_SCA', 'lower': 'PSD2', 'basis': 'F15 the RTS specifies the PSD2 access conditions (researcher assumption, lex specialis)'},
]
REQUIREMENTS = cs.REQUIREMENTS + [
    {'id': 'F8-retain-communications', 'required': 'Deny',
     'when': AND(eq('action', 'erase'), eq('record_type', 'trade-communication'), lt('retention_age_years', 5)), 'basis': 'MiFID II Art. 16(7)'},
    {'id': 'F8-erase-communications-after-retention', 'required': 'Permit',
     'when': AND(eq('action', 'erase'), eq('record_type', 'trade-communication'), eq('contains_pii', 'true'), ge('retention_age_years', 5)), 'basis': 'GDPR Art. 17(1) after the retention period'},
    {'id': 'F9-sca-required', 'required': 'Deny',
     'when': AND(eq('action', 'initiate-payment'), eq('record_type', 'payment-order'), eq('sole_factor', 'true')), 'basis': 'PSD2 Art. 97(1)(b)'},
    {'id': 'F9-authenticated-payment', 'required': 'Permit',
     'when': AND(eq('role', 'customer'), eq('action', 'initiate-payment'), eq('record_type', 'payment-order'), eq('sole_factor', 'false')), 'basis': 'internal rule where SCA is met'},
    {'id': 'F10-retain-wire-records', 'required': 'Deny',
     'when': AND(eq('action', 'erase'), eq('record_type', 'wire-transfer-record'), lt('retention_age_years', 5)), 'basis': '31 CFR 1010.430(d)'},
    {'id': 'F10-delete-after-retention', 'required': 'Permit',
     'when': AND(eq('action', 'erase'), eq('record_type', 'wire-transfer-record'), eq('contains_pii', 'true'), ge('retention_age_years', 5)), 'basis': 'CCPA s.1798.105(a) after retention'},
    {'id': 'F11-minimise-admin-logs', 'required': 'Deny',
     'when': AND(eq('action', 'log'), eq('record_type', 'admin-activity'), eq('contains_pii', 'true'), eq('documented_purpose', 'false')), 'basis': 'GDPR Art. 5(1)(c)'},
    {'id': 'F11-log-admin-activity', 'required': 'Permit',
     'when': AND(eq('action', 'log'), eq('record_type', 'admin-activity'), ne('documented_purpose', 'false')), 'basis': 'ISO/IEC 27001:2022 A.8.15'},
    {'id': 'F13-mask-pan-for-support', 'required': 'Deny',
     'when': AND(eq('role', 'support-agent'), eq('action', 'display-full-pan'), eq('record_type', 'cardholder-data')), 'basis': 'PCI DSS Req 3.3'},
    {'id': 'F14-notify-significant-incident', 'required': 'Permit',
     'when': AND(eq('action', 'transmit'), eq('record_type', 'significant-incident-notification')), 'basis': 'NIS2 Art. 23(1)'},
    {'id': 'F15-identify-tpp', 'required': 'Deny',
     'when': AND(eq('role', 'tpp'), eq('action', 'read'), eq('record_type', 'account-data'), eq('qwac_valid', 'false')), 'basis': 'RTS Art. 34'},
    {'id': 'F15-ais-access', 'required': 'Permit',
     'when': AND(eq('role', 'tpp'), eq('action', 'read'), eq('record_type', 'account-data'), eq('legal_basis', 'true'), eq('qwac_valid', 'true')), 'basis': 'PSD2 Art. 67'},
]
F2_UNGOVERNED = cs.F2_UNGOVERNED
F13_RULE = 'INT-support-full-pan'
SCENARIOS = {
    'A2_all_54_rules': set(),
    'B2_F2_retranslated_F13_retired': F2_UNGOVERNED | {F13_RULE},
    'C2_F2_retranslated_F13_kept': set(F2_UNGOVERNED),
}


def save(name, value):
    p = OUT / name
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(value, indent=2), encoding='utf-8')


def build_model():
    imported = xacml.parse_file(str(CORPUS), 'corpus')
    mapping = {h: READABLE[d['AttributeId']] for h, d in imported['attributes'].items()}
    descriptors = {READABLE[d['AttributeId']]: {k: d[k] for k in ('Category', 'AttributeId', 'DataType', 'Issuer') if k in d}
                   for d in imported['attributes'].values()}
    sources, rules = {}, []
    for raw in imported['raw_rules']:
        _, _, policy, rule_id = raw['id'].split('/')
        sources.setdefault(policy, {'kind': 'internal', 'citation': 'cross_source_corpus_v2.xml Policy ' + policy,
                                    'mapping_status': 'researcher-written clause translation; see README'})
        rules.append({'id': rule_id, 'source': policy, 'effect': raw['effect'], 'condition': xacml.remap_expr(raw['local_condition'], mapping)})
    model = {'schema_version': 'cpm-1', 'attributes': {mapping[h]: d for h, d in imported['domains'].items()}, 'sources': sources,
             'rules': rules,
             'precedence': [{'higher': e['higher'], 'lower': e['lower'], 'approval_id': 'CASE_STUDY_CONFIGURATION_NOT_AN_APPROVAL'} for e in PRECEDENCE],
             'invariants': [{k: r[k] for k in ('id', 'required', 'when')} for r in REQUIREMENTS]}
    return normalize(model), descriptors


def scenario(model, name):
    m = copy.deepcopy(model)
    m['rules'] = [r for r in m['rules'] if r['id'] not in SCENARIOS[name]]
    return normalize(m)


def sliced_oracle(base, outputs):
    """Run cs.Grid on every (action, record_type) slice; sum what cs.oracle_report would report."""
    acts, recs = base['attributes']['action']['values'], base['attributes']['record_type']['values']
    rep = {k: {'decision_counts': dict.fromkeys(cs.LABEL.values(), 0), 'contract_violation_requests': dict.fromkeys([i['id'] for i in base['invariants']], 0),
               'changed_requests': 0, 'changed_from_conflict': 0, 'pure_decisions_changed': 0, 'nonempty': set()} for k in outputs}
    size = 0
    for a in acts:
        for rt in recs:
            sub = copy.deepcopy(base['attributes'])
            sub['action'] = {'type': 'enum', 'values': [a]}
            sub['record_type'] = {'type': 'enum', 'values': [rt]}
            g = cs.Grid({'attributes': sub})
            size += g.size

            def codes_of(model, k=None):
                import numpy as np
                permit = np.zeros(g.shape, dtype=bool)
                deny = np.zeros(g.shape, dtype=bool)
                for r in model['rules']:
                    small = g.ev(r['condition'])
                    if not small.any():
                        continue
                    if k is not None:
                        rep[k]['nonempty'].add(r['id'])
                    if r['effect'] == 'Permit':
                        permit |= g.full(small)
                    else:
                        deny |= g.full(small)
                return permit.astype('int8') + 2 * deny.astype('int8')
            base_codes = codes_of(base)
            for k, out in outputs.items():
                codes = codes_of(out, k)
                r = rep[k]
                for c, lab in cs.LABEL.items():
                    r['decision_counts'][lab] += int((codes == c).sum())
                for inv in out['invariants']:
                    region = g.ev(inv['when'])
                    if not region.any():
                        continue
                    want = 1 if inv['required'] == 'Permit' else 2
                    r['contract_violation_requests'][inv['id']] += int((g.full(region) & (codes != want)).sum())
                changed = codes != base_codes
                r['changed_requests'] += int(changed.sum())
                r['changed_from_conflict'] += int((changed & (base_codes == 3)).sum())
                r['pure_decisions_changed'] += int((changed & ((base_codes == 1) | (base_codes == 2))).sum())
    for k, out in outputs.items():
        nonempty = rep[k].pop('nonempty')
        rep[k]['retired_rules'] = sorted(r['id'] for r in out['rules'] if r['id'] not in nonempty)
    return rep, size


def random_request(m, rng):
    r = {}
    for a, d in m['attributes'].items():
        r[a] = rng.choice(d['values']) if d['type'] == 'enum' else (rng.choice([False, True]) if d['type'] == 'bool' else rng.randint(d['min'], d['max']))
    return r


def main():
    model, descriptors = build_model()
    if SCEN == 'A2_all_54_rules':
        save('model_v2_all_rules.json', model)
        save('attribute_descriptors.json', descriptors)
        save('resolution_configuration_v2.json', {'precedence': PRECEDENCE, 'requirements': REQUIREMENTS,
                                                  'scenarios_removed_rules': {k: sorted(v) for k, v in SCENARIOS.items()},
                                                  'note': 'v1 entries unchanged; v2 entries written by the researcher for the new families; not legal advice; not an approval.'})
    m = scenario(model, SCEN)
    t = time.perf_counter()
    detection = audit(m, 'exhaustive', cs.TIMEOUT_MS)
    t_det = time.perf_counter() - t
    sat = [r for r in detection['results'] if r['status'] == 'SAT']
    save(f'{SCEN}/detection.json', detection)
    prec_auth, ref_auth = cs.authorization(m)
    runs = {
        'no_edit': lambda: {'status': 'BASELINE_UNCHANGED', 'committed': False},
        'configured_precedence': lambda: workflow.apply_precedence(m, prec_auth, cs.TIMEOUT_MS),
        'unchecked_subtraction': lambda: cs.unchecked(m, ref_auth),
        'checked_listed': lambda: workflow.refine_bounded(m, ref_auth, cs.MAX_ITERATIONS, cs.TIMEOUT_MS),
        'checked_settled': lambda: refine_settled(m, ref_auth, cs.MAX_ITERATIONS, cs.TIMEOUT_MS),
    }
    results, outputs = {}, {}
    resume = os.environ.get('RESUME') == '1'   # reuse the repair outputs saved by an earlier run of this script
    for method, call in runs.items():
        if resume:
            res = json.loads((OUT / SCEN / method / 'result.json').read_text(encoding='utf-8'))
            res['policy'] = json.loads((OUT / SCEN / method / 'output_model.json').read_text(encoding='utf-8'))
            el = float(next(l for l in (OUT / f'log_{SCEN}.txt').read_text(encoding='utf-8').splitlines()
                            if l.startswith(f'{SCEN} {method} {{')).split("'seconds': ")[1].rstrip('}'))
        else:
            t = time.perf_counter()
            res = call()
            el = time.perf_counter() - t
        out = res['policy'] if method == 'unchecked_subtraction' or res.get('committed') else m
        outputs[method] = out
        results[method] = {'status': res['status'], 'reason': res.get('reason'), 'committed': bool(res.get('committed')),
                           'steps': res.get('steps', len(res.get('iterations', []))), 'seconds': round(el, 2)}
        if not resume:
            save(f'{SCEN}/{method}/output_model.json', out)
            save(f'{SCEN}/{method}/result.json', {k: v for k, v in res.items() if k != 'policy'})
        print(SCEN, method, results[method], flush=True)
    t = time.perf_counter()
    rep, size = sliced_oracle(m, outputs)
    t_or = time.perf_counter() - t
    rng = random.Random(cs.SAMPLE_SEED)
    sample = [r['witness'] for r in sat] + [random_request(m, rng) for _ in range(2000)]
    for method, out in outputs.items():
        results[method].update(rep[method])
        folder = OUT / SCEN / method / 'native'
        folder.mkdir(parents=True, exist_ok=True)
        expected = [common.decide(out, r) for r in sample]
        try:
            opa, rt, rc = cs.run_opa(folder, out, sample)
            results[method]['opa'] = {'requests': len(sample), 'returncode': rc, 'rego_roundtrip_mismatches': rt,
                                      'mismatches': sum(x['decision'] != y for x, y in zip(opa, expected)) + abs(len(opa) - len(expected))}
        except Exception as exc:
            results[method]['opa'] = {'error': type(exc).__name__ + ': ' + str(exc)[:300]}
        try:
            bal, rt = cs.run_balana(folder, out, sample)
            results[method]['balana'] = {'requests': len(sample), 'xacml_roundtrip_mismatches': rt,
                                         'mismatches': sum(x != y for x, y in zip(bal, expected))}
        except Exception as exc:
            results[method]['balana'] = {'export': 'REJECTED', 'reason': type(exc).__name__ + ': ' + str(exc)[:300]}
        r = results[method]
        print(SCEN, method, r['status'], r['decision_counts']['Conflict'], sum(r['contract_violation_requests'].values()),
              r['retired_rules'], r.get('opa'), r.get('balana'), flush=True)
    save(f'{SCEN}/summary.json', {'rules': len(m['rules']), 'sources': len(m['sources']), 'request_space': size,
                                  'eligible_pairs': detection['eligible_pairs'], 'sat_pairs': [r['pair'] for r in sat],
                                  'detection_seconds': round(t_det, 2), 'oracle_seconds': round(t_or, 1),
                                  'authorized_choices': len(ref_auth['choices']), 'methods': results})


if __name__ == '__main__':
    main()
