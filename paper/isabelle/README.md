# Isabelle/HOL proofs of the Chapter 4 propositions

Machine-checked versions of the Chapter 4 propositions of the thesis.

- **Checked with:** Isabelle2026 (HOL session), on 20 Nov 2026.
- **Result:** all three theories pass, with no `sorry`, no `oops` and no new axioms.
- **Build time:** about 15 seconds.
- **Log:** `build_output_2026-11-20.txt`.

The thesis files were not changed. Section 4.13 of the thesis still says the proofs were *not* done in a proof assistant, which was true when it was written.

## How to run

Isabelle2026 is installed in `C:\Isabelle2026` (change the path in `check.ps1` to your install). From PowerShell:

```powershell
& ".\isabelle_proofs\check.ps1"
```

The script runs `isabelle build -v -c -D .`, and the last line should read `Finished PCProof_Thesis`.

**Negative control.** `negative_control/` holds a session with two deliberately bad entries:

- Proposition 4.4 without the disjointness assumption;
- a `sorry`.

The build rejects both. A "Finished" result therefore means that every proof was really checked.

## What is proved

| Thesis | Isabelle theorem | File |
|---|---|---|
| Equation 4.7: loser gains nothing; pair becomes disjoint; removed part lies inside the winner; no new overlap with a third rule | `loser_gains_nothing`, `narrowed_pair_disjoint`, `removed_part_inside_winner`, `no_new_overlap_with_third_rule` | Regions.thy |
| Proposition 4.4: least removal | `least_removal`, `least_removal_greatest` | Regions.thy |
| Proposition 4.5: violations never grow | `violations_never_grow` | Regions.thy |
| Proposition 4.7: forced retirement blocks checked repair | `forced_retirement_blocks_checked_repair` | Regions.thy |
| Proposition 4.1: expression preservation | `expression_preservation` | Expr.thy |
| Proposition 4.2: witness decoding | `witness_decoding`, `model_decodes_to_witness` | Expr.thy |
| Theorem 4.1: conflict iff satisfiable | `conflict_iff_sat` | Expr.thy |
| Proposition 4.3: sound pruning | `sound_pruning` | Expr.thy |
| Proposition 4.6 (a): a winner is never changed again | `winner_never_changes` | Settled.thy |
| Proposition 4.6 (b): accepted regions satisfy Equation 4.10 | `closed_form`, `run_accepted_closed_form` | Settled.thy |
| Proposition 4.6 (b): Equation 4.10 has exactly one solution | `eq_4_10_unique`, `accepted_regions_unique`, `accepted_outcomes_agree` | Settled.thy |
| Proposition 4.6 (c): the same edits and the same outcome or refusal reason for every rule-list order | `run_order_independent`, `order_independence` | Settled.thy |
| Wording fix C: a settled winner always exists, so line 15 of Algorithm 2 never refuses | `settled_pair_exists`, `never_cyclic` | Settled.thy |
| Three-rule example of Section 4.10 | `three_rules_result`, `three_rules_any_order` | Settled.thy |

**The assumptions can be met.** Each locale is instantiated with a concrete example, so the theorems are not vacuous:

- **Expr.thy:** a request space with role, flag and age;
- **Settled.thy:** the three-rule example, with Algorithm 2 instantiated.

## What the model covers, and what it leaves out

**Requests and conditions (Expr.thy)**

- A request gives every attribute a value from its domain.
- Proposition 4.1 is proved for every such request, admissible or not. This matches wording fix A.
- k-ary *and*/*or* are written as nested binary connectives.
- The coding of an attribute may be any injective map whose image is an integer interval. This covers:
  - false and true coded as 0 and 1;
  - enumerations coded as consecutive integers;
  - unchanged integers.
- The date profile is not modelled.

**Solver**

- "SAT" is modelled as "the two regions overlap", which is what Theorem 4.1 justifies.
- Timeouts and UNKNOWN answers are not modelled, as part (c) of Proposition 4.6 assumes.

**Edits (Settled.thy)**

- An edit is the set difference of Equation 4.7. A state is the region of every rule; condition syntax is not modelled.
- `auth` is only assumed to agree with a strict partial order on sources. The results therefore also hold when Auth is a subset of the order-induced choices.
- Parts (a) and (b) are proved for every sequence of settled-winner steps, with any tie-break.
- So every accepted settled run ends in the same regions, whatever the tie-break. This is slightly stronger than the thesis claims.

**Algorithm 2 (Settled.thy)**

- `run` follows lines 2 to 21 in settled mode, on a rule list. The repeated-state check is explicit.
- These checks are abstract functions of the rule set, the edit history and the states:
  - the step checks of lines 18 to 20;
  - the final check of line 6.

  This is the thesis's own assumption that the solver decides the same queries for every list order.
- Line 1 is not modelled: the approval hash, the requirement kinds and reachability.

**Proposition 4.5**

- Proved at the level of the written argument: if every accepted step satisfies new B ⊆ old B, then every state's B lies inside the input's B.
- The requirement queries of Equations 4.8 and 4.9 are not modelled.

**Not covered at all**

- the Python implementation;
- the Z3 binding;
- the XACML and Rego importers (Section 4.12);
- the source-order compiler.

The thesis tests these by replay instead (Chapter 6).

## Files

| File | What it holds |
|---|---|
| `ROOT` | session `PCProof_Thesis` |
| `Regions.thy` | Equation 4.7, Propositions 4.4, 4.5 and 4.7 |
| `Expr.thy` | Propositions 4.1, 4.2 and 4.3, and Theorem 4.1 |
| `Settled.thy` | Proposition 4.6 (a), (b), (c), settled-winner existence, the three-rule example |
| `check.ps1`, `check.sh` | build scripts |
| `negative_control/` | must fail; shows that bad proofs are rejected |
| `build_output_2026-11-20.txt` | log of the passing build |
