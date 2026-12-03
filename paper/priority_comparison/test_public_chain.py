"""Exact finite quotient of complete three-entry numbered IPv4 ACLs in the pinned ATPG sample."""
import itertools, ipaddress, json, sys, os, hashlib
from pathlib import Path
base=Path(__file__).parent
sys.path.insert(0,str(base/'Replication_Package/studies'))
import common as c
from pcproof.model import normalize,fingerprint
from research.workflow import refine_bounded
from extensions.settled_refinement import refine_settled
def addr(parts):
 t=parts.pop(0)
 if t=='any':return 0,2**32
 if t=='host': a=int(ipaddress.IPv4Address(parts.pop(0)));return a,a+1
 a=int(ipaddress.IPv4Address(t));wild=int(ipaddress.IPv4Address(parts.pop(0)))
 if wild & (wild+1):raise ValueError('non-contiguous wildcard')
 lo=a & ~wild;return lo,lo+wild+1
def parse(t):
 t=t.copy()
 if t.pop(0)!='ip':raise ValueError('protocol')
 a=addr(t);b=addr(t)
 if t:raise ValueError('qualifier')
 return a,b
def cut(i,rr):return sorted({0,2**32}|{v for r in rr for v in r[i]})[:-1]
def eq(i):return dict(op='eq',attr='atom',value=i)
def run(file,key,rows):
 regions=[parse(t[3:]) for _,t in rows]
 effects=[{'permit':'Permit','deny':'Deny'}[t[2]] for _,t in rows]
 patterns=sorted({tuple(lo<=x<hi and a<=y<b for (lo,hi),(a,b) in regions) for x,y in itertools.product(cut(0,regions),cut(1,regions))})
 if (True,True,True) not in patterns:return
 rules=[]; sources={};prec=[]; choices=[]
 for i,e in enumerate(effects):
  rid=f'R{i+1}';sources[rid]={'kind':'internal','citation':f'{file.name} ACL {key}, line {rows[i][0]}','mapping_status':'entry priority represented as a source rank'}
  active=[eq(j) for j,a in enumerate(patterns) if a[i]]
  rules.append(dict(id=rid,source=rid,effect=e,condition={'op':'or','args':active} if len(active)>1 else active[0]))
  for h in range(i):
   prev=f'R{h+1}';prec.append(dict(higher=prev,lower=rid,approval_id='recorded-entry-order'))
   if effects[h]!=e:choices.append(dict(winner=prev,loser=rid))
 targets=[next((e for b,e in zip(pt,effects) if b),'NotApplicable') for pt in patterns]
 truth=[dict(request={'atom':i},expected_final_decision=t,original_union_decision='Conflict' if len({e for e,m in zip(effects,pt) if m})>1 else t) for i,(pt,t) in enumerate(zip(patterns,targets))]
 model=dict(schema_version='cpm-1',attributes={'atom':{'type':'int','min':0,'max':len(patterns)-1}},sources=sources,precedence=prec,invariants=[dict(id=f'D{i}',when=eq(i),required=t) for i,t in enumerate(targets) if t!='NotApplicable'])
 results=[]
 for perm in itertools.permutations(rules):
  for mode in ('listed','sorted','settled'):
   ordered=sorted(perm,key=lambda r:r['id']) if mode=='sorted' else list(perm)
   q=normalize(dict(model,rules=ordered));ap={'approval_id':'offline-order-check','policy_sha256':fingerprint(q),'operation':'bounded_refinement','choices':choices}
   res=(refine_settled if mode=='settled' else refine_bounded)(q,ap,100,10000);output=res['policy'] if res['committed'] else q
   results.append(dict(mode=mode,order=[r['id'] for r in perm],committed=res['committed'],reason=res.get('reason'),steps=len(res.get('iterations',[])),rule_regions={r['id']:[j for j,t in enumerate(truth) if c.ev(r['condition'],t['request'])] for r in output['rules']},score=c.score(output,truth)))
 return dict(file=file.name,sha256=c.sha(file),acl=key,lines=[n for n,t in rows],effects=effects,atoms=patterns,targets=targets,results=results)
if __name__=='__main__':
 root=Path(sys.argv[1])
 os.environ.setdefault('Z3_LIBRARY',str(root/'3_Research_Code_and_Evidence/External_Dataset_Study_2026-09/experiments/new_datasets/runtime/python_packages/z3/lib/libz3.dll'))
 cases=[];eligible=[];skipped=[]
 files=sorted(base.glob('*_rtr_config.txt'));assert len(files)==16
 for f in files:
  groups={}
  for n,l in enumerate(f.read_text(errors='replace').splitlines(),1):
   t=l.split()
   if len(t)>2 and t[0]=='access-list' and t[2]!='remark':groups.setdefault(t[1],[]).append((n,t[1:]))
  for key,rows in groups.items():
   if len(rows)!=3 or [x[1][1] for x in rows] not in (['permit','deny','permit'],['deny','permit','deny']):continue
   rr=[(n,['access-list']+t) for n,t in rows]
   try:a=run(f,key,rr)
   except (ValueError,IndexError) as ex:skipped.append([f.name,key,str(ex)]);continue
   eligible.append([f.name,key]); 
   if a:cases.append(a)
 out={'commit':'9d7a7fe55529326bf4b734f65c3eef07bd707d3f','files_scanned':len(files),'eligible':eligible,'unsupported':skipped,'cases':cases}
 (base/'stanford_results.json').write_text(json.dumps(out,indent=2))
 for a in cases: print(a['file'],a['acl'],len(a['atoms']),{m:sum(x['committed'] for x in a['results'] if x['mode']==m) for m in ('listed','sorted','settled')})
print('done')


