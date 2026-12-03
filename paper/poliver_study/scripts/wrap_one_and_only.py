"""Mechanical rewrite: inside <Condition>, wrap every bare AttributeDesignator that is a direct argument of a
scalar function (string-equal, integer-greater-than, ...) in <type>-one-and-only.

XACML 3.0 functions such as string-equal take single values, while an AttributeDesignator returns a bag.
The PoliVer files pass the bag directly (a common shortcut that some PDPs accept). Under the thesis importer's
total-singleton profile (every attribute present with exactly one value) the wrapped form has the same meaning.
Originals are untouched; every rewrite is logged.

usage: py -I -B wrap_one_and_only.py <xacml_policy_dataset folder> <output folder>
"""
import json, sys
import xml.etree.ElementTree as ET
from pathlib import Path

NS = 'urn:oasis:names:tc:xacml:3.0:core:schema:wd-17'
FN = 'urn:oasis:names:tc:xacml:1.0:function:'
ET.register_namespace('', NS)
SKIP = {FN + 'and', FN + 'or', FN + 'not'}

src, out = Path(sys.argv[1]), Path(sys.argv[2])
log = []
for f in sorted(src.rglob('*.xml')):
    tree = ET.parse(f)
    n = 0
    for cond in tree.getroot().iter('{%s}Condition' % NS):
        for ap in cond.iter('{%s}Apply' % NS):
            fid = ap.get('FunctionId', '')
            if fid in SKIP or fid.endswith('-one-and-only') or fid.endswith('-bag'):
                continue
            for i, ch in enumerate(list(ap)):
                if ch.tag == '{%s}AttributeDesignator' % NS:
                    typ = ch.get('DataType').rsplit('#', 1)[-1]
                    w = ET.Element('{%s}Apply' % NS, {'FunctionId': FN + typ + '-one-and-only'})
                    ap.remove(ch)
                    w.append(ch)
                    ap.insert(i, w)
                    n += 1
                    log.append({'file': f.relative_to(src).as_posix(), 'function': fid.rsplit(':', 1)[-1],
                                'attribute': ch.get('AttributeId').rsplit(':', 1)[-1], 'wrapped_with': typ + '-one-and-only'})
    dst = out / f.relative_to(src)
    dst.parent.mkdir(parents=True, exist_ok=True)
    tree.write(dst, encoding='utf-8', xml_declaration=True)
    for md in f.parent.glob('*.md'):
        (dst.parent / md.name).write_bytes(md.read_bytes())
json.dump(log, open(out / 'conversion_log.json', 'w', encoding='utf-8'), indent=1)
print(len(log), 'designators wrapped in', len({x['file'] for x in log}), 'files')
