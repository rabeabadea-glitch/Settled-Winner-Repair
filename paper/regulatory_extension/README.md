# Extended regulatory corpus (v2): 54 rules, 14 sources, run through every contribution

Made on 29 Nov 2026. This is exploratory work done after the thesis. The thesis text, the thesis code, the v1 corpus and `results/case_study` were **not changed**.

## What was added

`data/cross_source_corpus_v2.xml` is written by `scripts/make_extended_corpus.py`.
- **v1 is kept verbatim.** The 25 v1 rules, the 7 policy headers and the file header all appear verbatim in v2, in the same order (checked).
- **New rules are only inserted:**
  - 2 at the end of the GDPR policy;
  - 5 at the end of the INTERNAL policy;
  - 7 new policies (new sources).
- **Every new rule cites its clause** in its `Description` and is marked `<!-- v2 ... -->`.

| | v1 (thesis) | v2 |
|---|---|---|
| Rules | 25 | **54** |
| Sources | 7 (GDPR, AMLD, PCI DSS, NIST 800-63B, SOX, DORA, Internal) | **14**: v1 plus MiFID II, PSD2, RTS on SCA (EU 2018/389), US BSA (31 CFR Chapter X), CCPA, ISO/IEC 27001:2022, NIS2 |
| Planted conflict families | 7 (F1–F7) | **15** (F1–F15) |
| Eligible cross-source pairs | 131 | **654** |
| Conflicting pairs (Z3) | 7 | **15**: exactly one per family, as designed |
| Request space | 31,492,800 | **1,870,672,320** |

**New families.** Each was designed so that its two rules conflict as translated, with a "governed" variant that keeps the legal exception and is provably conflict-free.

| Family | Conflict | Priority used (basis) | Governed variant |
|---|---|---|---|
| F8 | MiFID II Art. 16(7) keep communications 5 years vs GDPR Art. 17(1) erasure | MiFID II > GDPR (GDPR Art. 17(3)(b)) | yes |
| F9 | PSD2 Art. 97 strong customer authentication vs internal one-click payment | PSD2 > Internal | yes (RTS Art. 16 low-value exemption) |
| F10 | 31 CFR 1010.430(d) keep wire records 5 years vs CCPA s.1798.105 delete | BSA > CCPA (s.1798.105(d) exception) | yes |
| F11 | GDPR Art. 5(1)(c) minimisation (v1 rule) vs ISO 27001 A.8.15 logging | GDPR > ISO 27001 (a law over a voluntary standard; assumption) | yes |
| **F12** | Internal blanket ban on self-service reads vs GDPR Art. 15, which is itself overridden by AMLD Art. 39 | GDPR > Internal (Art. 23: only law may restrict) | no: **built to test K1** (a chain where the winner of one conflict loses another) |
| **F13** | Legacy internal rule showing full card numbers vs PCI DSS Req 3.3 masking | PCI DSS > Internal (assumption) | no: **built to test K2** (the internal rule lies wholly inside the PCI rule, so resolving it empties it) |
| F14 | NIS2 Art. 23 incident notification vs GDPR Art. 6 transfer restriction (v1 rule) | NIS2 > GDPR (Art. 6(1)(c)) | yes |
| F15 | RTS 2018/389 Art. 34 TPP identification vs PSD2 Art. 67 account access | RTS > PSD2 (lex specialis; assumption) | yes |

Seven benign rules were also added: one for each new source except RTS, and one internal rule. None of them conflicts with anything.

- **Requirements:** the 9 v1 requirements plus 12 new ones (21 in all, see `results/case_study_v2/resolution_configuration_v2.json`), two per family where both directions matter; F12 adds none (`scripts/case_study_v2.py`, `REQUIREMENTS`).
- **Configuration file:** all precedence edges and requirements are in `results/case_study_v2/resolution_configuration_v2.json`.

**Scenarios**, the same idea as A and B in the thesis:
- **A2:** all 54 rules. F2 has no stated direction.
- **B2:** the two ungoverned F2 rules are removed, as in thesis scenario B. The F13 rule is retired explicitly, standing for a human decision to delete a rule that is illegal outright.
- **C2:** like B2, but the F13 rule is kept.

## Results for each evaluation question

### C1: conflicts found correctly

- **Exhaustive Z3 check:** 654 eligible pairs; 15 SAT and 639 UNSAT, with no UNKNOWN.
  - The SAT pairs are exactly the 15 designed conflicts (`results/case_study_v2/A2_all_54_rules/detection.json`).
  - All 6 new governed pairs are UNSAT.
- **Independent finite oracle** (the thesis `Grid` code, run slice by slice over all 1.87 billion requests):
  - baseline A2: 14,556,672 requests get both Permit and Deny;
  - after the accepted repair in B2: 0 (see C3).
- **Not done:** pair-by-pair enumeration with a second method (as v1's 131/131). On v2 the evidence is Z3, the finite oracle on whole policies, and the earlier tool (C6).

### C2: screening (`results/screen_v2/`)

The thesis screening code was run unchanged: archived `screening.py`, MiniLM model, thresholds 0.65 / 0.25.

| Input | Pairs | Conflicts | Serial screen keeps | Conflicts kept |
|---|---|---|---|---|
| v1, attribute names as in the earlier screening check (**control**) | 131 | 7 | 23 | **7 / 7**, the same as the earlier check |
| v1, case-study attribute names (`action` instead of `action_id`, …) | 131 | 7 | 20 | **5 / 7** |
| v2, earlier-check names | 654 | 15 | 144 | 15 / 15 |
| v2, case-study names | 654 | 15 | 104 | **11 / 15** |

**New finding (K4):** the screen reads attribute *names* as text.
- Renaming attributes, with no change in meaning, changes which conflicts it keeps.
- With one naming it drops PCI-10.2 vs GDPR-5(1)(c), DORA-19 vs GDPR-6, ISO-8.15 vs GDPR-5(1)(c) and NIS2-23 vs GDPR-6. These are the four conflicts against the broad GDPR rules.
- The exhaustive Z3 check does not depend on names.

### C3: checked repair (`results/case_study_v2/*/summary.json`)

The finite oracle covers every request in every row below.

| Scenario | Method | Result | Steps | Conflicting requests after | Requirement violations after | Rules emptied |
|---|---|---|---|---|---|---|
| A2 | no edit | – | – | 14,556,672 | 13,296,960 | 0 |
| A2 | precedence | applied | – | 1,154,736 (F2, no direction) | 0 | **2**, silently |
| A2 | checked (listed / settled) | **refused** | 11 | unchanged | unchanged | 0 |
| **B2** | **checked settled** | **ACCEPTED** | 13 | **0** | **0** | 0 |
| B2 | checked listed (imported order) | accepted | 13 | 0 | 0 | 0 |
| B2 | precedence | applied | – | 0 | 0 | **1**, silently (F12 rule) |
| B2 | unchecked subtraction | output | 13 | 0 | 0 | 0 |
| C2 | checked (listed / settled) | **refused**: the repair would empty a rule | 11 | unchanged | unchanged | 0 |
| C2 | precedence | applied | – | 0 | 0 | **2**, silently |
| C2 | unchecked subtraction | output | 14 | 0 | 0 | 1, silently |

### C4: engines

On each committed output, the sample is the SAT witnesses plus 2,000 seeded random requests. Expected decisions come from the independent evaluator in `studies/common.py`.
- **OPA:** 0 mismatches and 0 Rego round-trip mismatches, in all 15 runs (3 scenarios × 5 methods).
- **Balana:** 0 mismatches on every conflict-free output (all of B2, and precedence and unchecked in C2).
- **Balana export refused:** on outputs that still contain a conflict, the standard XACML export refuses ("possible/unresolved CPM Conflict"). This is the same behaviour as in thesis scenario A.

### C5: cost

The timing in this table is diagnostic, from the main run with three scenarios and the order study running in parallel, so it is slower than the clean timing.

| | Seconds |
|---|---|
| Detection, 654 pairs | 15–16 |
| Checked settled repair (B2, 13 steps) | 352 |
| Precedence | 14–16 |
| Finite oracle, 1.87 billion requests, all 5 outputs | 340–550 |

The clean, sequential timing is in `results/timing_v2/timing_summary.json` (see the section *Clean timing* below).

### C6: the earlier XACML-SMT tool (`results/c6_v2/`)

The C6 scripts written for v1 were run with v2 paths: author jar unchanged, the same query, each pair as two one-rule policies.

| | Pairs |
|---|---|
| Eligible | 654 |
| Earlier tool: SAT / UNSAT / error / timeout | **654 / 0 / 0 / 0** (median 0.84 s per pair) |
| Same answer as the thesis | **15**: all 15 conflicts found by both tools |
| Different | 639: thesis UNSAT, earlier tool SAT, **every one with a multi-valued request** (bag semantics) |

- **Witnesses:** 12 of the 15 single-valued witnesses replay in the thesis model. The other 3 (F1, F8, F10) use retention age 0, outside the declared range 1–8, which is the same pattern as v1.

### K1: settled-winner selection (`results/order_study_v2/`)

Scenario B2 was run with the imported rule order plus 8 seeded shuffles. Rules, directions, requirements and limits were held fixed.

| Pair selection | Accepted | Same decisions as the reference (Z3) |
|---|---|---|
| Listed (first conflicting pair in list order) | **5 of 9**; the 4 refusals all occur at the F12 chain ("repair would empty the internal rule") | 5 of 5 accepted |
| **Settled winner (Proposition 4.6)** | **9 of 9** | **9 of 9** |

**Why the listed order fails:**
- When the list order makes the listed method resolve GDPR-15 vs the internal rule *before* AMLD-39 vs GDPR-15, the internal rule is cut by the full GDPR-15 region and becomes empty, so the repair is refused.
- The settled rule first settles GDPR-15, because AMLD wins against it. Only then does it cut the internal rule, which keeps the requests where a suspicious-transaction report is filed.

**This is the first time the order effect appears on a regulatory corpus;** in the thesis it was shown on the constructed challenge cases.

### K2: retirement accounting

- **Silent deletion by other methods:** source-order compilation empties rules without reporting it.
  - A2 and C2: the F13 and F12 internal rules.
  - B2: the F12 internal rule, even though the checked repair keeps part of it alive.
  - Unchecked subtraction empties the F13 rule in A2 and C2.
- **The checked repair never deletes a rule.**
  - In C2 it refuses and names the reason.
  - In B2 the deletion of F13 is an explicit, separate decision. That is the point of K2.
- **The same pattern on PoliVer:** precedence compilation empties rules in 50 of the 52 priority orders (226 retirements); see `../External_XACML_Dataset_PoliVer_2026/README.md`.

### K3: regulatory case study

- The full workflow (detect, decide by source priority, narrow the loser, prove the result) scales from 7 to 14 sources and from 25 to 54 rules with no change to the code.
- Scenario B2 ends with 0 conflicts and 0 requirement violations over 1.87 billion requests.
- Both external engines agree on the output.

### K4: limits of screening and intake

- **Intake:** all 54 rules were imported; no construct was rejected.
- **Screening:** it depends on attribute naming (see C2), so a screen cannot replace the exhaustive check.

## Clean timing (C5)

The timing script runs sequentially, 2 repeats, with nothing else running. The table is filled from `results/timing_v2/timing_summary.json`.

| Scenario | Pairs | Detection (s) | Checked settled repair (s) | Result | Precedence (s) |
|---|---|---|---|---|---|
| A2 (54 rules) | 654 | 8.65 (8.47–8.83) | 98.5 (95.4–101.7) | refused after 11 steps | 10.2 |
| **B2** (51 rules) | 584 | **7.71** (6.95–8.47) | **109.3** (101.2–117.3) | **accepted, 13 steps** | 8.9 |
| C2 (52 rules) | 603 | 8.36 (6.82–9.90) | 89.2 (83.2–95.3) | refused after 11 steps | 8.9 |

Values are the median of 2 repeats (min–max in brackets).
- **Same answers:** both repeats gave the same results.
- **Import:** 0.07 s.
- **Peak memory:** 61 MB for the whole process. This run has no finite oracle, which is what made v1's 344 MB.

**Compared with v1** (thesis corpus, Corpus_C5_C6 study): detection 1.38 s and checked repair 9.4 s.
- v2 has about 5 times as many pairs.
- Detection is about 6 times slower and checked repair about 12 times slower. Repair grows faster because it reruns the full check after each of its 13 steps (v1: 6 steps).
- The complete checked workflow on 14 regulations still takes **under 2 minutes** on one desktop.

## Caveats

- **Translations:** the new rules were translated from the cited clauses by the AI assistant, at the researcher's request. The researcher has not reviewed them yet, and no lawyer has checked them; they are not legal advice.
  - The "ungoverned" variants drop a legal exception **on purpose**, so that a conflict exists.
  - Four priorities are researcher assumptions: GDPR > ISO 27001, PCI DSS > Internal, RTS > PSD2, and SOX > GDPR from v1.
  - Under DORA, financial entities follow DORA rather than NIS2 for incident reporting (lex specialis), so F14 is illustrative.
- **Families built for a purpose:** F12 and F13 were built to exercise K1 and K2. They show that the mechanisms work on regulatory rules. They do not show how often such chains or fully covered rules occur in real policies.
- **The corpus is still synthetic and hand-written.** Its ground truth is "one designed conflict per family", confirmed by Z3, the finite oracle and the earlier tool.
- **Oracle:** the finite oracle sums the thesis `Grid` over the 270 (action, record type) slices instead of building one array. The arithmetic is the same, and the slice sizes add up to the full request space.
- **Timings:** they are from one desktop. The diagnostic times were measured with other runs in parallel.

## Files and commands

**Scripts** (Git Bash; `source scripts/env.sh` first):

```
py -I -B scripts/make_extended_corpus.py "$SMT/data/policies/cross_source_corpus.xml" data/cross_source_corpus_v2.xml
py -B scripts/case_study_v2.py "$SMT" data/cross_source_corpus_v2.xml results/case_study_v2 <A2_all_54_rules|B2_F2_retranslated_F13_retired|C2_F2_retranslated_F13_kept>
py -B scripts/order_study_v2.py "$SMT" data/cross_source_corpus_v2.xml results/order_study_v2 8 4
<Python 3.12 runtime> -B scripts/screen_v2.py "$SMT" data/cross_source_corpus_v2.xml results/screen_v2   # PYTHONPATH = the z3 python_packages folder
py -B scripts/c6_v2.py run "$SMT" "$ARC/Revision_2026_10_21/prior_comparison" <java.exe> <abs results/c6_v2> <abs results/case_study_v2>
py -B scripts/c6_v2.py analyse "$SMT" <abs results/c6_v2> <abs results/case_study_v2>
py -B scripts/timing_v2.py "$SMT" data/cross_source_corpus_v2.xml results/timing_v2 2
```

**Notes:**
- `case_study_v2.py` accepts `RESUME=1` to reuse saved repair outputs. It was used once, after a bug in the oracle's last line had been fixed; the repairs were not rerun.
- Logs: `results/case_study_v2/log_*.txt` (repairs) and `oracle_log_*.txt` (oracle and engines).
