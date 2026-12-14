Supplement to Settled-Winner Selection for Checked Repair of Access-Control Policies

This analysis reproduces the case counts in Section V-D and Table III. It enumerates
every input permutation of the 20 archived policies with a finite evaluator. All
320,328 completed results match the archived target on every request. Of these,
224,144 differ from the settled solution on at least one rule. In 19 of the 20
policies, more than one tuple of final regions occurs.

Empty counts permutations for which a proposed subtraction would leave the loser
empty. Same and Different count completed permutations compared with the full tuple of
settled rule regions in equation (2). Tuples counts distinct completed tuples within a
policy. K03, K05 and K06 are the only policies for which equation (3) identifies an
exposed rule. Those rules are S5_r1, S5_r2 and S5_r1, respectively.

Each policy contributes the factorial of its number of rules. K06 alone contributes
362,880 permutations. The pooled counts describe the enumerated orders and should not
be used to estimate the probability of failure on a new policy.

Reproducing the counts

Python 3.10 or later with assertions enabled (do not use python -O). The program uses
only the Python standard library and reads the archived implementation as a ZIP,
without extracting or running its code. Build that ZIP from ../../implementation
first, then pass its path, from this folder:

    python ../../tools/make_replication_zip.py <work folder>
    python audit_orders.py <work folder>/0_PSUT_Submission_2026-12-01_Revised/Replication_Package.zip

The program verifies the 20 case hashes against `protocol.json`, checks the 72
requests and every target, then compares the two selectors against all 480 stored run
records. It compares the regions of completed outputs directly against the conditions
in the 144 archived output files. The new enumeration is a finite set calculation. It
does not rerun the solver, approval, exporter or engine stages.

The program writes recomputed/orders.csv and recomputed/patterns.json beside itself
and compares them with the files of the same names in results/. On 14 December 2026,
run on a ZIP rebuilt from this repository in this way, it enumerated 481,608 orders
and printed "Matched orders.csv" and "Matched patterns.json".

In patterns.json, each completed tuple lists an example order, a frequency and one
hexadecimal mask per rule. Bit 0 corresponds to the first request in the case's
expected_truth_table.json. A null region map represents the aggregate of stopped
orders.
