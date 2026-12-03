from pathlib import Path
from zipfile import ZipFile
import os,sys,json,concurrent.futures,hashlib
stage=Path(__file__).parent
pkg=stage/'Replication_Package'
sys.path.insert(0,str(pkg/'studies'))
def one(cid):
 import chain_study as c
 m=c.read(c.OUT/'cases'/cid/'input.json')
 orders=c.orders(cid,m); rank={r['id']:(int(r['source'][1:]),r['id']) for r in m['rules']}
 canonical={tuple(sorted(order,key=rank.get)) for order in orders.values()}
 assert canonical=={tuple(orders['highest_first'])}
 a=c.job((cid,'highest_first','listed')); b=c.job((cid,'lowest_first','settled'))
 for row in (a,b): assert row['committed'] and not any(row[k] for k in ['target_mismatches','retired_rules','conflict_requests','contract_violations'])
 return {'case':cid,'permutations_normalized':len(orders),'priority_sorted':a,'settled_reverse':b,'same_decisions':a['decision_signature']==b['decision_signature'],'same_output':a['output_canonical_sha256']==b['output_canonical_sha256']}
if __name__=='__main__':
 root=Path(sys.argv[1]); archive=root/'0_PSUT_Submission_2026-12-01_Revised/Replication_Package.zip'
 os.environ.setdefault('Z3_LIBRARY',str(root/'3_Research_Code_and_Evidence/External_Dataset_Study_2026-09/experiments/new_datasets/runtime/python_packages/z3/lib/libz3.dll'))
 with ZipFile(archive) as z:
  for n in z.namelist():
   if n.endswith('.py') and n.startswith(('Replication_Package/studies/','Replication_Package/src/')) or n.startswith('Replication_Package/results/chain_study/cases/') and n.endswith('.json') or n=='Replication_Package/results/chain_study/protocol.json':
    assert '..' not in Path(n).parts;z.extract(n,stage)
 import chain_study as c
 proto=c.read(c.OUT/'protocol.json');assert proto['source_hashes']==c.source_hashes()
 for cid,h in proto['case_sha256'].items(): assert c.sha(c.OUT/'cases'/cid/'input.json')==h
 with concurrent.futures.ProcessPoolExecutor(max_workers=3) as pool: rows=list(pool.map(one,sorted(proto['case_sha256'])))
 (stage/'priority_results.json').write_text(json.dumps(rows,indent=2))
 print(len(rows),sum(r['same_output'] for r in rows),sum(r['same_decisions'] for r in rows))

