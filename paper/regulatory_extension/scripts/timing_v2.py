"""C5 on corpus v2: time detection, checked settled repair and precedence on each scenario, repeated, with
nothing else running. Peak working set of the process is read at the end (whole process).

usage: py -B timing_v2.py <smt root> <corpus_v2.xml> <out folder> <repeats>
env:   Z3_LIBRARY (OPA and BALANA_CP only read at import)
"""
import ctypes, json, os, platform, statistics, sys, time
from ctypes import wintypes
from pathlib import Path

ROOT, CORPUS, OUT, REP = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]), int(sys.argv[4])
os.environ.setdefault('OPA', 'unused')
os.environ.setdefault('BALANA_CP', 'unused')
sys.argv = [sys.argv[0], str(ROOT), str(CORPUS), str(OUT), 'A2_all_54_rules']
sys.path.insert(0, str(Path(__file__).parent))
import case_study_v2 as v2  # noqa: E402
from pcproof.verify import audit  # noqa: E402
from research import workflow  # noqa: E402
cs = v2.cs
OUT.mkdir(parents=True, exist_ok=True)


def peak_mb():
    class PMC(ctypes.Structure):
        _fields_ = [('cb', wintypes.DWORD), ('PageFaultCount', wintypes.DWORD), ('PeakWorkingSetSize', ctypes.c_size_t),
                    ('WorkingSetSize', ctypes.c_size_t), ('a', ctypes.c_size_t), ('b', ctypes.c_size_t), ('c', ctypes.c_size_t),
                    ('d', ctypes.c_size_t), ('e', ctypes.c_size_t), ('f', ctypes.c_size_t)]
    c = PMC(); c.cb = ctypes.sizeof(PMC)
    k = ctypes.windll.kernel32
    k.GetCurrentProcess.restype = wintypes.HANDLE
    k.K32GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.POINTER(PMC), wintypes.DWORD]
    return round(c.PeakWorkingSetSize / 2 ** 20, 1) if k.K32GetProcessMemoryInfo(k.GetCurrentProcess(), ctypes.byref(c), c.cb) else None


rows = []
for rep in range(REP):
    t = time.perf_counter(); model, _ = v2.build_model(); t_imp = time.perf_counter() - t
    for name in v2.SCENARIOS:
        m = v2.scenario(model, name)
        t = time.perf_counter(); det = audit(m, 'exhaustive', cs.TIMEOUT_MS); t_det = time.perf_counter() - t
        prec, ref = cs.authorization(m)
        t = time.perf_counter(); s = v2.refine_settled(m, ref, cs.MAX_ITERATIONS, cs.TIMEOUT_MS); t_set = time.perf_counter() - t
        t = time.perf_counter(); p = workflow.apply_precedence(m, prec, cs.TIMEOUT_MS); t_prec = time.perf_counter() - t
        row = {'repeat': rep + 1, 'scenario': name, 'import_s': t_imp, 'pairs': det['eligible_pairs'],
               'sat': sum(r['status'] == 'SAT' for r in det['results']), 'detect_s': t_det,
               'settled_status': s['status'], 'settled_reason': s.get('reason'), 'settled_steps': len(s['iterations']), 'settled_s': t_set,
               'precedence_status': p['status'], 'precedence_s': t_prec}
        rows.append(row)
        print(json.dumps({k: round(v, 2) if isinstance(v, float) else v for k, v in row.items()}), flush=True)
summary = {'repeats': REP, 'machine': {'platform': platform.platform(), 'processor': platform.processor(), 'python': platform.python_version()},
           'peak_working_set_mb_whole_process': peak_mb(), 'scenarios': {}}
for name in v2.SCENARIOS:
    rs = [r for r in rows if r['scenario'] == name]
    st = {k: {'median': round(statistics.median(r[k] for r in rs), 2), 'min': round(min(r[k] for r in rs), 2), 'max': round(max(r[k] for r in rs), 2)}
          for k in ('import_s', 'detect_s', 'settled_s', 'precedence_s')}
    st.update({k: rs[-1][k] for k in ('pairs', 'sat', 'settled_status', 'settled_reason', 'settled_steps', 'precedence_status')})
    st['identical_every_repeat'] = len({(r['sat'], r['settled_status'], r['settled_steps']) for r in rs}) == 1
    summary['scenarios'][name] = st
json.dump(rows, open(OUT / 'timing_rows.json', 'w'), indent=1)
json.dump(summary, open(OUT / 'timing_summary.json', 'w'), indent=1)
print(json.dumps(summary, indent=1))
