"""Finite, exact reanalysis of the 20 archived generated chain cases (Python 3.10+).
Use "python audit_orders.py" from the extracted Order_Analysis folder.
Only Python's standard library is used. No external programs are executed.
"""
import csv
import hashlib
import io
import itertools
import json
import math
import operator
import sys
from collections import Counter
from functools import reduce
from pathlib import Path
from zipfile import ZipFile

if not __debug__:
    raise SystemExit("Run without Python optimization so that validation checks are enabled.")
HERE = Path(__file__).resolve().parent
archive = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE.parent/'Implementation'/'Replication_Package.zip'
pack = ZipFile(archive)
root = 'Replication_Package/results/chain_study/'

def raw(name):
    return pack.read(root + name)

def load(name):
    return json.loads(raw(name))

def applies(expr, q):
    op = expr['op']
    if op == 'and':
        return all(applies(x,q) for x in expr['args'])
    if op == 'not':
        return not applies(expr['arg'],q)
    compare = {'eq':operator.eq, 'le':operator.le, 'ge':operator.ge}[op]
    return compare(q[expr['attr']],expr['value'])

def region(expr, requests):
    return sum(1 << j for j,q in enumerate(requests) if applies(expr,q))

def union(items):
    return reduce(operator.or_, items, 0)

def analyze(cid, digest, archived):
    folder = 'cases/' + cid + '/'
    assert hashlib.sha256(raw(folder+'input.json')).hexdigest() == digest
    source = load(folder+'input.json')
    truth = load(folder+'expected_truth_table.json')
    requests = [row['request'] for row in truth]
    assert len(requests) == 72
    assert set((q['x'], q['y'], q['f']) for q in requests) == set(itertools.product(range(6),range(6),(False,True)))
    rules = sorted(source['rules'], key=lambda r:(int(r['source'][1:]),r['id']))
    ids = [r['id'] for r in rules]
    n = len(ids)
    indices = tuple(range(n))
    assert len(set(ids)) == n
    rank = [int(r['source'][1:]) for r in rules]
    effect = [r['effect'] for r in rules]
    assert {(int(x['higher'][1:]), int(x['lower'][1:])) for x in source['precedence']} == {(s,s+1) for s in range(1,max(rank))}
    D = tuple(region(r['condition'],requests) for r in rules)
    assert all(D)
    edges = {(ids.index(c['winner']),ids.index(c['loser'])) for c in load(folder+'authorized_choices.json')}
    assert edges == {(w,l) for w in indices for l in indices if rank[w]<rank[l] and effect[w]!=effect[l]}
    assert all((D[i]&D[j])==0 for i,j in itertools.combinations(indices,2)
               if rank[i]==rank[j] and effect[i]!=effect[j])
    target = {e:sum(1<<i for i,row in enumerate(truth) if row['expected_final_decision']==e) for e in ('Permit','Deny')}
    assert all(target.values())
    assert {(region(c['when'],requests),c['required']) for c in source['invariants']} == {
        (1<<i,t['expected_final_decision']) for i,t in enumerate(truth) if t['expected_final_decision']!='NotApplicable'}
    for j,row in enumerate(truth):
        assert row['expected_final_decision']==next((effect[i] for i in indices if D[i] & (1<<j)), 'NotApplicable')
    fixed = []
    vulnerable = []
    for l in indices:
        higher = [w for w,v in edges if v==l]
        fixed.append(D[l] & ~union(fixed[w] for w in higher))
        if not (D[l] & ~union(D[w] for w in higher)):
            vulnerable.append(ids[l])
    fixed = tuple(fixed)
    assert all(fixed)
    assert fixed == tuple(D[i] & target[effect[i]] for i in indices)
    # Precompute oriented, initially active pairs. A pair can only disappear.
    pair = [[None]*n for _ in indices]
    for w,l in edges:
        if D[w] & D[l]:
            pair[w][l] = pair[l][w] = (w,l)

    def listed(order):
        """One scan suffices. Each processed pair is disjoint forever."""
        S = list(D)
        steps = 0
        for a,b in itertools.combinations(order,2):
            edge = pair[a][b]
            if edge and S[a] & S[b]:
                w,l = edge
                steps += 1
                S[l] &= ~S[w]
                if not S[l]:
                    return None, steps
        return tuple(S), steps

    def rescan(order, settled):
        """Literal rescanning, for cross-checking the solver archive."""
        S = list(D)
        steps = 0
        while True:
            active = [pair[a][b] for a,b in itertools.combinations(order,2) if pair[a][b] and S[a]&S[b]]
            if not active:
                return tuple(S), steps
            if settled:
                losers = {l for w,l in active}
                w,l = min((p for p in active if p[0] not in losers),key=lambda p:(ids[p[0]],ids[p[1]]))
            else:
                w,l = active[0]
            steps += 1
            S[l] &= ~S[w]
            if not S[l]:
                return None, steps

    assert listed(indices)[0] == fixed
    assert rescan(indices,True)[0] == fixed
    records = [r for r in archived if r['case_id']==cid]
    assert Counter(r['mode'] for r in records)=={'listed':12,'settled':12}
    cache = {}
    for row in records:
        order = tuple(ids.index(r) for r in row['rule_order'])
        assert sorted(order) == list(indices)
        answer, steps = rescan(order, row['mode']=='settled')
        if row['mode']=='listed':
            assert (answer,steps)==listed(order)
        else:
            assert answer==fixed
        assert (answer is not None)==row['committed'] and steps==row['steps']
        if answer is None:
            assert row['reason']=='REPAIR_REMOVES_ALL_LOSER_BEHAVIOR_OR_UNRESOLVED'
        else:
            path = 'outputs/'+cid+'/'+row['mode']+'_'+row['output_canonical_sha256'][:16]+'.json'
            if path not in cache:
                by_id = {r['id']:r for r in load(path)['rules']}
                cache[path] = tuple(region(by_id[i]['condition'],requests) for i in ids)
            assert cache[path]==answer
    # Preserve a frequency distribution for every distinct tuple of per-rule sets.
    freq = Counter()
    example = {}
    for order in itertools.permutations(indices):
        result,_ = listed(order)
        freq[result] += 1
        example.setdefault(result, [ids[i] for i in order])
    total = sum(freq.values())
    assert total==math.factorial(n)
    assert bool(vulnerable)==bool(freq[None])
    for answer in freq:
        if answer is not None:
            assert all(answer) and all((answer[i] & ~fixed[i])==0 for i in indices)
            assert all(union(answer[i] for i in indices if effect[i]==e)==target[e] for e in target)
    info = [{'count':k, 'example_order':example[x],
             'outcome':('empty' if x is None else 'canonical' if x==fixed else 'different'),
             'regions_hex':None if x is None else {ids[i]:format(x[i],'018x') for i in indices}} for x,k in freq.items()]
    return dict(case=cid,rules=n,orders=total,empty=freq[None],canonical=freq[fixed],
                different=total-freq[None]-freq[fixed],distinct_complete=sum(x is not None for x in freq),
                covered_losers=' '.join(vulnerable),archive_rows=len(records),
                archived_outputs=len(cache)),info

def main():
    rows = [json.loads(x) for x in raw('rows.jsonl').splitlines() if x.strip()]
    assert len(rows)==480
    cases = load('protocol.json')['case_sha256']
    assert len(cases)==20
    stats,detail = [],{}
    for cid,sha in sorted(cases.items()):
        entry,patterns = analyze(cid,sha,rows)
        stats.append(entry)
        detail[cid] = patterns
    out = HERE/'recomputed'
    out.mkdir(exist_ok=True)
    with (out/'orders.csv').open('w',encoding='utf-8',newline='') as f:
        writer = csv.DictWriter(f,fieldnames=list(stats[0]),lineterminator='\n')
        writer.writeheader()
        writer.writerows(stats)
    (out/'patterns.json').write_bytes((json.dumps(detail,sort_keys=True,indent=2)+'\n').encode('utf-8'))
    print('Validated all archive comparisons and decision checks.')
    print({key:sum(row[key] for row in stats) for key in
           ('orders','empty','canonical','different','archive_rows','archived_outputs')})
    print('Cases with at least one empty rule:',[r['case'] for r in stats if r['empty']])
    print('Cases with different complete regions:',[r['case'] for r in stats if r['different']])
    for name in ('orders.csv','patterns.json'):
        original = HERE/'results'/name
        if original.is_file():
            assert original.read_text(encoding='utf-8')==(out/name).read_text(encoding='utf-8')
            print('Matched',name)

if __name__=='__main__':
    main()
