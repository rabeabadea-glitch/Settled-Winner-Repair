"""Rebuild the archive that paper/priority_comparison/run_priority.py reads.

usage: python make_replication_zip.py <work folder>

Writes <work folder>/0_PSUT_Submission_2026-12-01_Revised/Replication_Package.zip from ../implementation, with the
top folder name Replication_Package/ that run_priority.py expects. Then run, from a copy of
paper/priority_comparison:  python run_priority.py <work folder>
(set Z3_LIBRARY to a Z3 4.15 library first).
"""
import sys, zipfile
from pathlib import Path

impl = Path(__file__).resolve().parents[1] / 'implementation'
out = Path(sys.argv[1]).resolve() / '0_PSUT_Submission_2026-12-01_Revised' / 'Replication_Package.zip'
out.parent.mkdir(parents=True, exist_ok=True)
with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as z:
    for p in sorted(impl.rglob('*')):
        if p.is_file() and '__pycache__' not in p.parts:
            z.write(p, 'Replication_Package/' + p.relative_to(impl).as_posix())
print('written', out)
