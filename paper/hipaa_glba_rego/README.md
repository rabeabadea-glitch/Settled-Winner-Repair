# HIPAA against GLBA in Rego: the complete method (29 Nov 2026)

**Purpose:** HIPAA against GLBA is one of the six main datasets. This study runs the complete method on it, in Rego only.

**Input (read only):** the 696 Rego pair policies of Dataset v2, in `Dataset_v2_2026-11-27/part2_regulatory_extension/E4_privacylfp_rego/{literal,bridged}/`.
- The rules are PrivacyLFP's HIPAA and GLBA formulas (CMU-CyLab-10-007), transcribed into the thesis model: 58 HIPAA Permit rules and 6 GLBA Deny rules.
- They were written as Rego by the thesis generator.
- The family has 305 attributes. The importer accepts 64 per policy, so every HIPAA rule is paired with every GLBA rule in its own policy: 348 pairs per variant.

**Code:** the thesis code, run unchanged. The study script is `scripts/run_e4_rego_full_method.py`.

**Run:**
```
py -I -B scripts/run_e4_rego_full_method.py 4
```
- It took 872 s with 4 workers.
- Log: `run_log.txt`.
- Results: `results/summary.json` and `results/rows.json`.
- Repaired Rego: `results/repaired_rego/<order>/<variant>/<pair>/`.

## Results (measured)

| Step | Literal (348 pairs) | Bridged (348 pairs) |
|---|---|---|
| Rego intake (`research.rego.roundtrip`) | 348 accepted, all equal to the saved model; median 0.11 s | 348 accepted, all equal; median 0.12 s |
| Exhaustive check (Z3) | 348 conflicts; median 0.08 s | 232 conflicts, 116 free of conflict; median 0.08 s |
| Serial screen (archived code)¹ | kept 0 of 348 (E 285, N 0, G 348) | kept 0 of 232 (E 198, N 0, G 232) |
| Repair, HIPAA over GLBA | listed and settled ACCEPTED 348/348 | ACCEPTED 232/232 |
| Repair, GLBA over HIPAA | ACCEPTED 348/348 | ACCEPTED 232/232 |
| After repair | 0 conflicts left, 0 rules retired, settled = listed = source-order compilation (Z3) | same |
| OPA output | 696 outputs compile; 2,088/2,088 probes agree | 464 compile; 1,392/1,392 agree |
| Checked transaction time | median 0.6 s, max 1.9 s | median 0.6 s, max 1.3 s |

¹ The screening numbers come from `Final_Dataset_Review_2026-11-28/screen_check_results.json`, an earlier run on the same pair models. The Rego intake returns exactly those models (348 + 348 equal), so the screen result is the same.

**OPA probes:** three requests per output, each found by Z3 on the input:
- one in the overlap;
- one that only the higher rule governs;
- one that only the lower rule governs.

The expected decision is written from the order. Each probe must match both the output model (`pcproof.model.evaluate`) and OPA.

## What this does and does not show

- **Requirements:** each order has two requirements. Overlap requests go to the higher law, and requests only the lower rule governs keep the lower rule's decision. These follow from the order itself, so they test that the repair does what the order says. They are not independent legal requirements.
- **Priority:** neither order is claimed to be legally right, which is why both were run.
- **Policy size:** each policy has 2 rules. The data therefore cannot test rule-order effects (K1) or retirement (K2); no rule lies wholly inside the other.
- **Who wrote the Rego:** the thesis generator, not an outside author. Only the formulas are published, in PrivacyLFP.
- **Screening:** it fails because of the N gate (shared-entity Jaccard; the highest score is 0.143, below the 0.25 threshold). This is evidence for K4, not a defect of the data.
- **Pending:** a second-person check of the transcription and a review by a lawyer.
