# PoliVer XACML dataset (Rosati, 2026) through the thesis pipeline

This check was run on 29 Nov 2026. It is exploratory work done after the thesis. The thesis text and results are not changed. The thesis code was run **unchanged**: the importer `research/xacml.py` and the Z3 verifier `pcproof.verify.audit` (exhaustive mode).

## Source

- **Thesis:** Rosati, *PoliVer: Hybrid Access Control Policy Repair* (MSc thesis, University of Calgary, 2026). The PDF is in `5_References_and_PSUT_Templates/References/Recent_Papers_2022-2026/`.
- **Package:** `https://anonymous.4open.science/r/XACML-Project-CE8B/`.
  - Downloaded as a zip from the site's API: `download/repo.zip`.
  - SHA-256 `8371094f888b45bd70c9ab651471e950272d39ba88515576ae812039096b0234`.
  - Extracted to `download/repo/`.
- **Licence:** MIT. The copyright holder is anonymised as "XXXX-9".
- **Dataset:** `xacml_policy_dataset/` holds **27 XACML 3.0 policies** for a university smart building, each with the authors' documentation (`*.md`):

  | Category | Files |
  |---|---|
  | Conflicts | 12 (Easy, Medium and Hard, 4 each) |
  | Completeness | 12 |
  | Combined | 3 |

- **What a conflict means here:** the authors define it as two independent policies that return Permit and Deny for the same request. This is close to the thesis definition, where the two policies come from two sources.
- **Ground truth:** for each conflict, the documentation lists the conflicting policy pairs and concrete conflict requests, with each policy's decision.

## Method

1. **Stage 1: original files.** `scripts/run_thesis_pipeline.py` runs on the files as published.
   - Each file is one source, as in the thesis.
   - The importer compiles the whole file, including its combining algorithms (all six appear), into one Permit condition and one Deny condition.
   - The files of each group, for example Conflicts/Easy, are composed: attribute domains are merged, and every cross-source Permit/Deny pair is checked with Z3.
2. **Mechanical rewrite** (`scripts/wrap_one_and_only.py`, output in `converted/`, every change in `converted/conversion_log.json`).
   - PoliVer conditions pass a bare `AttributeDesignator`, which is a *bag*, straight to scalar functions such as `string-equal`. Strict XACML 3.0 requires `string-one-and-only(...)` around it.
   - The script wraps 113 designators in 21 files and changes nothing else.
   - Under the importer's single-value profile, where every attribute has exactly one value, the meaning is the same. This is the same approach as the Fedora check.
3. **Stage 2: converted files.** The same pipeline runs on `converted/`.
4. **Ground-truth comparison.**
   - The script reads the documented conflicting pairs from the authors' `*.md` files and compares them with the pairs Z3 finds.
   - For each documented conflict request, Z3 checks that the stated attribute values are consistent with the Permit condition of the policy said to Permit and the Deny condition of the policy said to Deny.

Run (Python 3.14, Z3 4.15.4 via `Z3_LIBRARY`, as in the CloudFix study):

```
py -I -B scripts/wrap_one_and_only.py download/repo/xacml_policy_dataset converted
py -I -B scripts/run_thesis_pipeline.py <smt-access-control-conflicts/src> download/repo/xacml_policy_dataset results_original
py -I -B scripts/run_thesis_pipeline.py <smt-access-control-conflicts/src> converted results_converted
```

Outputs: `results_*/summary.json`, `results_*/pairs.csv` (each Z3 rule pair) and `results_*/documented_witnesses.json`.

## Results

### Importer coverage

| Group | Original files accepted | Converted files accepted | Reasons for rejection after conversion |
|---|---|---|---|
| Conflicts/Easy | 0 / 4 | **4 / 4** | – |
| Conflicts/Medium | 0 / 4 | **4 / 4** | – |
| Conflicts/Hard | 0 / 4 | 2 / 4 | comparison of two attributes (P01); 3-argument `time-in-range` (P03) |
| Combined | 1 / 3 | 2 / 3 | `integer-divide` in a condition (P03) |
| Completeness/Easy | 4 / 4 | 4 / 4 | – |
| Completeness/Medium | 1 / 4 | 2 / 4 | `time-in-range` (P02, P04) |
| Completeness/Hard | 0 / 4 | 1 / 4 | `date` value without a timezone (P01); `integer-add`/`integer-divide` (P02); `date` type with `date-one-and-only`, as only `dateTime` is supported (P03) |
| **Total** | **6 / 27** | **19 / 27** | |

In the original files, 19 of the 21 rejections are "Condition uses bag without one-and-only". The other 2 are "Comparison arity", from the 3-argument `time-in-range` (Conflicts/Hard P03, Completeness/Medium P04).

### Conflict detection against the authors' ground truth (converted files)

| Group | Documented conflicting pairs | Pairs checkable (both files accepted) | Found by Z3 | Extra pairs found by Z3 | Documented pairs missed |
|---|---|---|---|---|---|
| Conflicts/Easy | 5 of 6 | 5 | **5** | 0 | 0 |
| Conflicts/Medium | 5 of 6 | 5 | **5** | 0 | 0 |
| Conflicts/Hard | 5 of 6 | 1 (P02–P04) | **1** | 0 | 0 |
| Combined | 3 of 3 | 1 (P01–P02) | **1** | 0 | 0 |
| **Total** | **18** | **12** | **12 / 12** | **0** | **0** |

- **Pairs with no conflict:** the two policy pairs documented as conflict-free and checkable (Easy P02–P04, Medium P02–P04) were UNSAT, so Z3 agrees there too.
- **Completeness groups:** composing their accepted files gave no conflicts (all pairs UNSAT). The authors document none for these groups. Note that composing these files is our choice, not the authors'.
- **Z3 status:** every rule pair was SAT or UNSAT, with no UNKNOWN and no timeout. Each group took under 0.2 s.

### Documented conflict requests

| Group | Documented requests | Checkable | Confirmed by Z3 (SAT) |
|---|---|---|---|
| Conflicts/Easy | 7 | 7 | **7** |
| Conflicts/Medium | 9 | 9 | **9** |
| Conflicts/Hard | 9 | 2 | **2** (7 involve a rejected policy) |
| **Total** | **25** | **18** | **18 / 18** |

The Combined group's documentation uses a different layout, so its example requests were not parsed. Its conflicting pairs were parsed.

## What this shows

- **C1 (decisions agree):** on an independent, labelled XACML dataset from another thesis, the thesis verifier finds exactly the documented conflicting policy pairs in every case it can check (12/12, with no false positives). It also confirms every documented conflict request it can check (18/18).
- **C6 (coverage):** the importer reads 6 of 27 files as published and 19 of 27 after a one-construct mechanical rewrite. The remaining gaps are `time-in-range`, arithmetic, comparisons between two attributes, and the XML `date` type. These match the gaps named in Section 8.4.
- **Strict XACML:** the importer's rejection of bare bags is correct by the standard. The rejected construct is a non-standard shortcut in the source files, not an importer error.
- **Comparison with PoliVer itself:** PoliVer detects and repairs these policies with an LLM plus formal verification. The thesis workflow detects them with Z3 alone, with a concrete witness per pair, and would repair them by source priority. Repair (C3) was **not** run here, because the dataset gives no source priority between policies. Any priority would be ours.

## Caveats

- **Synthetic data:** the policies are synthetic and from one domain, written by the PoliVer authors as test cases. They are not real deployed policies or legal sources.
- **The rewrite is our own code.** It is checked only by its log and by the importer accepting the output, not against a real XACML PDP.
- **Single-value profile:**
  - **Missing attributes:** the importer assumes every attribute is present with one value. Two documented requests contain an attribute marked "(absent)" (Easy f; Medium a). These were read as a value not used by any policy (`OTHER`), which is not the same as a missing attribute in a real PDP.
  - **Values used by no policy:** some request values (for example `subject.type = regular_user`) appear in no accepted policy and were also read as `OTHER`. This is exact under the importer's semantics.
- **Pair-level checks:** pairs are checked at policy level, using each file's whole decision. A documented pair counts as found if at least one Permit/Deny direction is SAT.
- **Parsing of the documentation:** the ground truth comes from regular expressions over the authors' Markdown. The parsed lists (18 pairs, 25 requests) match the section headings, the "five out of six pairs" statement in the Easy documentation, and the Combined documentation's Pairs 1–4, which cover the 3 policy pairs.

## Repair under every priority order (C3, K1, K2), added 29 Nov 2026

The dataset gives no priority between policies, so **every** order was tried. Each order is one assumption, and none of them comes from the authors.

**Method** (`scripts/run_repair_all_orders.py`, `scripts/analyse_repair_orders.py`; outputs in `results_repair_all_orders/`)
- **Inputs:** the converted files the importer accepts. Each file is one source with one compiled Permit rule and one compiled Deny rule.
- **Orders:** every permutation of a group's accepted policies is one order, with the first policy highest.
  - Easy: 4 policies, 24 orders.
  - Medium: 4 policies, 24 orders.
  - Hard: 2 accepted, 2 orders.
  - Combined: 2 accepted, 2 orders.
  - **Total: 52 orders.**
- **Directions:** in every Permit/Deny pair, the rule from the higher policy wins.
- **Requirements (contracts):** these come from the authors' documented conflict requests.
  - A request documented for several pairs is merged into one requirement.
  - Its required decision is the documented decision of the highest-ranked policy that the documentation names for that request.
  - The Combined documentation has its own layout, so a small parser was added for it.
- **Thesis code, unchanged:**
  - `apply_precedence` (source-order compilation);
  - `refine_bounded` (checked, listed);
  - `refine_settled` (checked, settled winner, K1).
- **Extra checks:**
  - each checked repair was also run on the reversed rule list;
  - Z3 compared the settled output with the precedence output;
  - Z3 counted the rules that apply to no request after the edit (retired, K2).

**Results (52 orders)**

| Method | Committed | 0 conflicts left | Rules emptied (retired) | Documented requests answered as required |
|---|---|---|---|---|
| Source-order compilation (precedence) | 52 / 52 | 52 / 52 | **226 rule retirements in 50 of 52 orders**, done silently: whole policies disappear | fails at least one in 44 of 52 orders |
| Checked repair, settled winner | **2 / 52** (Hard, both orders) | 2 / 2 | 0 | all, in the 2 accepted orders |
| Checked repair, listed | 2 / 52 (the same 2) | 2 / 2 | 0 | all, in the 2 accepted orders |

**Why the checked repair refused 50 orders** (one reason each; every refusal leaves the policies unchanged)

| Refusal | Orders | Meaning |
|---|---|---|
| `REPAIR_REMOVES_ALL_LOSER_BEHAVIOR` | 30 (Easy 20, Medium 10) | Resolving a conflict would empty a whole policy. Here a whole compiled rule of the lower-ranked policy lies inside the rule of a higher-ranked policy, so nothing of it would be left. The thesis refuses to delete a rule silently (K2). Precedence compilation deletes it without a word. |
| `FINAL_CONTRACT_VIOLATION` | 18 (Easy 4, Medium 14) | After every conflict was resolved, a documented request still got another decision. For 12 of the 17 documented requests, a policy that the documentation does not name **also** applies to that request. The two-policy answer in the documentation is then incomplete for the whole group. So these refusals show a gap in the requirements taken from the documentation, not a repair error. Precedence fails the same requests in these orders. |
| `BOTH_RESTRICTION_AND_ACCESS_CONTRACTS_REQUIRED` | 2 (Combined) | Only one documented request is parsable, so there is only one kind of requirement. The thesis needs at least one Permit and one Deny requirement before it repairs. |

**K1:**
- Every one of the 52 checked runs gave the same result for both rule-list orders, in both the settled and listed modes.
- These groups have only 4 to 8 rules and no conflict chains, so they cannot show the order effect. The larger corpus does show it (see `../Extended_Corpus_2026-11-29/`).

**Where both committed** (the 2 Hard orders), the settled output and precedence compilation give every request the same decision (Z3).

**Reading**
- On an external dataset, the safety checks of the thesis do what Chapter 4 claims.
- They refuse to delete a policy silently. Under 30 of the 52 possible priority orders, resolving a conflict means one PoliVer policy disappears completely, and source-order compilation deletes 226 rules this way without reporting it.
- They also refuse to commit when a stated requirement still fails.
- Repair is accepted only where the priority order and the requirements leave each policy something to do (Hard).
- This is not a repair benchmark. The priorities are ours, and the requirements are taken from documentation that names only two policies per request.

**Caveat:** "(absent)" attributes and values used by no policy were read as `OTHER`, as in the detection run. Requirement regions with an unmapped attribute (`occupancy`, `capacity`) leave that attribute free.
