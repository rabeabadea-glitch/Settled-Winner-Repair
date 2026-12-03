TDSC settled-winner comparison
3 December 2026

Manuscript
TDSC_Settled_Winner_Official_Template.docx and its matching PDF use the IEEE
Template Selector's Word file for TDSC Original Research (publication 145,
article 1, assignment 300). verification_summary.json gives the official download
and catalog URLs and hashes of the template and both manuscript files.

Generated cases
The input archive is 0_PSUT_Submission_2026-12-01_Revised/Replication_Package.zip
in the project root. run_priority.py extracts the archived implementation and
20 frozen cases, checks original study hashes, and verifies that sorting each
case's 12 input orders yields one canonical order. It executes listed repair on
that canonical order and settled repair on lowest-first order. This gives 40
fresh checked transactions. priority_results.json gives case-level outputs,
hashes, decisions, edits and rule retirement. Compare the earlier 240 run draws
per selector in results/chain_study/summary.json inside the original archive.
Timing fields are diagnostics and should not be treated as performance benchmarks.

Public chain
test_public_chain.py reads the 16 *_rtr_config.txt files in the Stanford_backbone
subdirectory of the archived ATPG project. Download those configuration files
from the pinned source in verification_summary.json and check their SHA-256
digests against input_checksums. The measured scope is complete numbered ACLs
with exactly three alternating actionable entries, contiguous IPv4 wildcard or
prefix domains, IP protocol, no further qualifier and a common matching class.
Remarks have no effect. Eight snapshots contained the identical ordered policy.
One source rank per entry models the specified first-match semantics. Native
device execution, independent owners and prevalence across deployments were
outside the experiment. The reference truth table is evaluated from the
original ordered predicates, independently of the repair output.

stanford_results.json contains the exact file hashes, ACL IDs, original line
numbers, three matched-rule patterns and expected first-match decisions, and
per-run checked results for every permutation. Rule regions use zero-based
indices into the corresponding atoms array. All 144 runs completed. No raw
router configurations are needed for inspecting the reported results.

Reproduction
Make a fresh working directory, copy the two run scripts there, and supply the
project root as the sole argument to run_priority.py followed by
test_public_chain.py. The first script prepares the original replication code.
Put the 16 public snapshots beside the scripts before starting the second.
Each script writes its own result JSON in that working directory. The default
solver location is the project's archived Windows Z3 library. Alternatively,
set Z3_LIBRARY to a compatible library. The original paper's PoliVer evidence
remains in the adjacent PoliVer_Comparison folder.

References
reference_checks.json contains publisher, DOI-registry and institutional
verification records. Additional primary records used to verify the final
citations include Rosati's original title page at the University of Calgary,
García-Alfaro's publications entry for SSI 2005 (https://scn.telecom-sudparis.eu/joaquin/publications.html),
and the public ATPG archive commit recorded in verification_summary.json.

