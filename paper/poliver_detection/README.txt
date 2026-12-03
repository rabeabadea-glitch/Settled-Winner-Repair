PoliVer comparison for the settled-winner TDSC manuscript

The public source snapshot and the converted XACML files are in
3_Research_Code_and_Evidence/External_XACML_Dataset_PoliVer_2026.
The original public dataset is available from https://anonymous.4open.science/r/XACML-Project-CE8B/.
The existing results_converted/summary.json uses the author documentation and the single-valued verifier.
Its 14 checkable documented policy pairs consist of 12 positives and 2 negatives. Six additional documented
positive pairs lacked an accepted policy on at least one side. See the original study README for all 27 files.

New detector comparison, 3 December 2026
We ran the unchanged author-distributed XACML-SMT JAR on the 14 pairs of intact converted policies.
For each pair we asked whether the first policy permits and the second denies a request, then swapped them.
The command follows the archived XACML-SMT benchmark, with the original complete converted files as inputs.
All 28 directional queries returned a verdict. A pair is SAT if either direction is SAT and is UNSAT if
both directions are UNSAT. The artifact agreed with all 12 documented positives and returned SAT on both
documented negative pairs. Its saved witnesses for those pairs contain multivalued attributes. The
single-valued verifier found all 12 positives and neither of the two documented negatives.

The separate repair comparison uses the earlier matched-policy runs in
External_XACML_Dataset_PoliVer_2026/results_repair_all_orders. Source-order compilation is a local
baseline. Rosati's published PoliVer success figure concerns separately defined tasks and is cited in
the manuscript with that scope. We executed the historical XACML-SMT detection tool for this comparison.

Files
- compare_poliver.py runs the 28 directional queries and records raw output.
- pairs.csv records the 14 pair-level comparisons.
- summary.json records the tool fingerprint, runtime version and counts.
- run_details.json contains the captured output of each query.
- input_and_witness_checks.json records the converted-file hashes and the multivalued witnesses for the
  two documented negative pairs (three SAT directional results).

To reproduce on this Windows workspace, copy the archived x2s folder from
9_Archive/Thesis_Development_2026-09_to_11-20/Research_Completion/Revision_2026_10_21/prior_comparison/tools/
into a poliver_comparator/x2s subfolder beside compare_poliver.py. Use the same Windows Java distribution
located by the script under Research_Completion/tools/xacml. Run the copied comparison script with
the actual Full thesis path as its sole argument. Its output goes into that working subfolder.
