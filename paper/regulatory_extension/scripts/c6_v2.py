"""C6 on corpus v2: run the C6 scripts written for v1 (Corpus_C5_C6_2026-11-29/scripts) unchanged in logic,
with only the input paths pointed at v2.

usage: py -B c6_v2.py run     <smt root> <prior_comparison folder> <java.exe> <out folder> <case_study_v2 results>
       py -B c6_v2.py analyse <smt root> <out folder> <case_study_v2 results>
env:   Z3_LIBRARY
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
V1 = HERE.parents[1] / 'Corpus_C5_C6_2026-11-29' / 'scripts'
mode = sys.argv.pop(1)
res = Path(sys.argv.pop())  # case_study_v2 results folder
corpus = HERE.parent / 'data' / 'cross_source_corpus_v2.xml'
swap = {
    "ROOT / 'data' / 'policies' / 'cross_source_corpus.xml'": repr(str(corpus)),
    "ROOT / 'results' / 'case_study' / 'A_all_25_rules' / 'detection.json'": f"Path({str(res / 'A2_all_54_rules' / 'detection.json')!r})",
    "ROOT / 'results' / 'case_study' / 'model_scenario_A.json'": f"Path({str(res / 'model_v2_all_rules.json')!r})",
    "ROOT / 'results' / 'case_study' / 'attribute_descriptors.json'": f"Path({str(res / 'attribute_descriptors.json')!r})",
}
src_file = V1 / ('c6_corpus_turkmen.py' if mode == 'run' else 'c6_analyse.py')
code = src_file.read_text(encoding='utf-8')
for a, b in swap.items():
    code = code.replace(a, b)
assert repr(str(corpus)) in code or mode == 'analyse'
exec(compile(code, str(src_file) + ' (v2 paths)', 'exec'), {'__name__': '__main__', '__file__': str(src_file)})
