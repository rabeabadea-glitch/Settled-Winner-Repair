# Settled-winner selection for checked repair of access-control policies

Code, inputs and run records for the paper
"Settled-Winner Selection for Checked Repair of Access-Control Policies"
by Rabea Badei, Mu'awya Al-Dala'ien and Mohammad Alhajeid (submitted to IEEE Transactions on Dependable and
Secure Computing).

When rules from several sources conflict and an owner fixes which source takes priority, a repair can narrow a
losing rule with a winner that will itself still lose to a third rule. Settled-winner selection uses a winner
only after its region is final. The paper characterizes the accepted regions, shows that the sequence of edits
does not depend on the input rule order, and compares the method with input-order selection, priority sorting
and precedence compilation.

## Layout

| Folder | Contents |
|---|---|
| `implementation/` | The checking core and the repair transaction (`src/`), one script per study (`studies/`), the frozen 12-case repair challenge (`data/challenge/`), the cross-source regulatory corpus (`data/policies/`), and the results of the chain, order, retirement and case studies (`results/`). `implementation/README.md` gives setup, unit tests and the command of each study. |
| `paper/` | Comparisons and records added for the paper: priority sorting, the Stanford backbone chain, PoliVer detection and repair, the 54-rule regulatory extension, HIPAA against GLBA in Rego, and the Isabelle/HOL theories. `paper/README.md` maps every table and figure to its files. |
| `tools/` | `make_replication_zip.py`, which rebuilds the archive read by `paper/priority_comparison/run_priority.py`. |

## Quick start

```bash
cd implementation
python -m pip install -r requirements.txt
cd src && python -m unittest discover -s tests          # 60 tests
```

Set `Z3_LIBRARY` to the Z3 4.15 library (`libz3.so` or `libz3.dll`) before running a study; see
`implementation/README.md`.

## What is not included

- Continue-A, KMarket and GEYSERS, three third-party XACML policies whose licences are unclear, and the
  sentence-embedding model. They are used only by thesis studies that this paper does not report;
  `implementation/README.md` still lists those studies.
- Results of other thesis studies (native replay, workflow regression, screening at scale, conversion).
- The 16 Stanford router configurations; `paper/priority_comparison/verification_summary.json` gives their
  source revision and SHA-256 digests.

The files under `implementation/` are byte-identical to the archived thesis replication package, so the code
hashes recorded in `implementation/results/chain_study/protocol.json` still match. `.gitattributes` turns off
line-ending conversion to keep it that way.

## Licence

MIT (see `LICENSE`). The PoliVer policies in `paper/poliver_study/converted/` are derived from Rosati's dataset,
also MIT-licensed (`paper/poliver_study/LICENSE_PoliVer_dataset_MIT.txt`).
