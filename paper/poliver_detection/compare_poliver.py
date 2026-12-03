from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from itertools import combinations
import hashlib, csv, json, re, subprocess, sys

project=Path(sys.argv[1])
out=Path(__file__).parent/"poliver_comparator"
out.mkdir(exist_ok=True)
ev=project/"3_Research_Code_and_Evidence/External_XACML_Dataset_PoliVer_2026"
hist=project/"9_Archive/Thesis_Development_2026-09_to_11-20/Research_Completion"
tool=out/"x2s"
java,=hist.glob("tools/xacml/azul_jdk/*/bin/java.exe")
summary=json.loads((ev/"results_converted/summary.json").read_text(encoding="utf-8-sig"))
groups=["Conflicts/Easy","Conflicts/Medium","Conflicts/Hard","Combined (completeness - conflicts)"]
jobs=[]
for group in groups:
    rec=summary[group]
    paths={f"P{re.search(r'_(\d+)\.xml$',p.name)[1]}":p for p in (ev/"converted"/group).glob("*.xml")}
    for a,b in combinations(sorted(rec["accepted"]),2):
        name=f"{a}-{b}"
        expected="SAT" if name in rec["documented_conflicting_pairs"] else "UNSAT"
        if expected=="UNSAT":
            assert group in ("Conflicts/Easy","Conflicts/Medium") and name=="P02-P04"
        assert (name in rec["z3_conflicting_pairs"]) == (expected=="SAT")
        for src,dst in [(a,b),(b,a)]:
            jobs.append((group,name,src,dst,expected,paths[src],paths[dst]))

def run(job):
    group,name,src,dst,expected,p,d=job
    command=[str(java),"-Djava.library.path=.","-jar","bin/XACMLSMT.jar","-xv","3","-p",
             str(p),str(d),"-q",r"P_1 \WEDGE D_2","-m","1","-z3"]
    try:
        r=subprocess.run(command,cwd=tool,capture_output=True,encoding="utf-8",errors="replace",timeout=18)
        error=next((l.strip() for l in (r.stderr+"\n"+r.stdout).splitlines() if "Exception" in l or "Error:" in l),"")
        match=re.search(r"(?<![A-Za-z])(UNSATISFIABLE|SATISFIABLE)(?![A-Za-z])",r.stdout)
        result="ERROR" if r.returncode or error else {"UNSATISFIABLE":"UNSAT","SATISFIABLE":"SAT"}[match[1]] if match else "NO_VERDICT"
        return dict(group=group,pair=name,permit=src,deny=dst,documented_pair=expected,status=result,error=error,
                    stdout=r.stdout,stderr=r.stderr)
    except subprocess.TimeoutExpired:
        return dict(group=group,pair=name,permit=src,deny=dst,documented_pair=expected,status="TIMEOUT",
                    error="18 s",stdout="",stderr="")

with ThreadPoolExecutor(max_workers=4) as e:
    rows=list(e.map(run,jobs))
assert len(rows)==28
pair_rows=[]
for a,b in zip(rows[::2],rows[1::2]):
    aa,bb=a["status"],b["status"]
    result="SAT" if "SAT" in (aa,bb) else "UNSAT" if aa==bb=="UNSAT" else "UNRESOLVED"
    pair_rows.append(dict(group=a["group"],pair=a["pair"],documented_pair=a["documented_pair"],
                          permit_a_deny_b=aa,permit_b_deny_a=bb,earlier_artifact_pair=result))
from collections import Counter
report=dict(directed=Counter(r["status"] for r in rows),
            policy_pairs=Counter((r["documented_pair"]+" -> "+r["earlier_artifact_pair"]) for r in pair_rows),
            jar_sha256=hashlib.sha256((tool/"bin/XACMLSMT.jar").read_bytes()).hexdigest(),
            java=subprocess.run([str(java),"-version"],capture_output=True,text=True,check=True).stderr.splitlines()[0],
            errors=Counter(r["error"][:170] for r in rows if r["error"]))
(out/"run_details.json").write_text(json.dumps(rows,indent=2),encoding="utf-8")
(out/"summary.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
with (out/"pairs.csv").open("w",encoding="utf-8",newline="") as f:
    w=csv.DictWriter(f,fieldnames=list(pair_rows[0]))
    w.writeheader()
    w.writerows(pair_rows)
print(json.dumps(report,indent=2))
