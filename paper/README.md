# Settled-winner selection for checked repair: code and records

This folder holds the code and run records added for the paper
"Settled-Winner Selection for Checked Repair of Access-Control Policies"
(R. Badei, M. Al-Dala'ien and M. Alhajeid; submitted to IEEE Transactions on Dependable and Secure Computing).
The implementation and the earlier study results are in `../implementation/`.

## Where each result of the paper is recorded (first version of the manuscript)

| Paper | Files |
|---|---|
| Fig. 1, Table I: the 12-case benchmark (121 rules), case C04 under 21 orders | `../implementation/results/order_study/`, `../implementation/results/retirement/`, `../implementation/data/challenge/` |
| Generated chain benchmark: listed order 223 of 240 runs, settled winner 240 of 240 | `../implementation/results/chain_study/` (`summary.json`, `protocol.json`, `cases/`) |
| Priority sorting vs settled-winner selection (20 cases, 40 fresh runs) | `priority_comparison/priority_results.json`, `run_priority.py` |
| Table IV: Stanford backbone chain (8 lists, 1 distinct chain, 144 runs) | `priority_comparison/stanford_results.json`, `test_public_chain.py`, `verification_summary.json` |
| Table II: detection on 14 PoliVer pairs, 28 directional XACML-SMT queries | `poliver_detection/` |
| Table III: repair under 52 PoliVer priority orders | `poliver_study/results_repair_all_orders/`, `poliver_study/scripts/` |
| Section V-C: 25-rule corpus (131 pairs, 7 conflicts) | `../implementation/results/case_study/summary.json`, `../implementation/data/policies/cross_source_corpus.xml` |
| Section V-C: 54-rule extension, configuration B2 (654 pairs, 15 conflicts; 5 of 9 listed orders) | `regulatory_extension/` |
| Section V-C: HIPAA against GLBA in Rego (696 policies, 1,160 repairs, 3,480 OPA decisions) | `hipaa_glba_rego/results/` |
| Proposition 1 in Isabelle/HOL | `isabelle/` (`Settled.thy`: `winner_never_changes`, `closed_form`, `eq_4_10_unique`, `run_order_independent`) |

## Revised manuscript

The revised manuscript renumbers the tables and adds an exhaustive analysis of input orders (Section V-D, Table III),
recorded in `order_analysis/`. Its tables and sections map to the files as follows:

| Revised manuscript | Files |
|---|---|
| Section IV-A, Table I: the three-rule chain | `isabelle/Settled.thy` (`three_rules_result`, `three_rules_any_order`) |
| Section V-B, Table II: the frozen challenge (12 cases, 121 rules) and the rules each method retires | `../implementation/results/retirement/`, `../implementation/data/challenge/` |
| Section V-C, Fig. 1: C04 under 21 orders, the chained-priority benchmark (240 runs per selection rule) and B2 under 9 orders | `../implementation/results/order_study/`, `../implementation/results/chain_study/`, `regulatory_extension/results/order_study_v2_log.txt` |
| Section V-C: priority sorting against settled-winner selection (20 cases, 40 further runs) | `priority_comparison/priority_results.json` |
| Section V-D, Table III: subtraction under the listed order over all 481,608 input orders of the 20 generated policies | `order_analysis/` |
| Section V-E, Table IV: the Stanford backbone chain | `priority_comparison/stanford_results.json`, `test_public_chain.py`, `verification_summary.json` |
| Section V-F, Tables V and VI: detection and repair on the PoliVer policies | `poliver_detection/`, `poliver_study/results_repair_all_orders/` |

## Rerunning

- **Isabelle:** with Isabelle2026, run `isabelle build -v -c -D .` in `isabelle/`. The session in
  `negative_control/` must fail.
- **Priority comparison:** `run_priority.py` takes a root folder and reads
  `<root>/0_PSUT_Submission_2026-12-01_Revised/Replication_Package.zip`, the archived implementation whose code
  hashes are fixed in `../implementation/results/chain_study/protocol.json`. Build it with
  `python ../tools/make_replication_zip.py <root>`, then run `python run_priority.py <root>` from a copy of this
  folder. Set `Z3_LIBRARY` to a Z3 4.15 library first.
- **Order analysis:** see `order_analysis/README.txt`. It needs only the Python standard library and the ZIP that
  `../tools/make_replication_zip.py` builds.
- **Stanford chain:** `test_public_chain.py` needs the 16 `*_rtr_config.txt` files of the ATPG archive beside it.
  They are not redistributed here; `verification_summary.json` gives the source revision and the SHA-256 of each file.
- **PoliVer:** see `poliver_detection/README.txt` and `poliver_study/README.md`. The PoliVer dataset is MIT-licensed
  (`poliver_study/LICENSE_PoliVer_dataset_MIT.txt`); `poliver_study/converted/` holds the policies with the
  one-and-only wrappers, and every change is listed in `converted/conversion_log.json`.

Some notes and file names refer to the first author's master's thesis, where the implementation was developed;
"Chapter 4" in `isabelle/README.md` corresponds to Section IV of the paper. Some READMEs give folder paths of the
authors' working copy; the files they name are the ones in this folder.
