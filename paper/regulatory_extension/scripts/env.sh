# source this file (Git Bash) before running the scripts
T="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.."; pwd)"
ARC="$T/9_Archive/Thesis_Development_2026-09_to_11-20/Research_Completion"
export Z3_LIBRARY="$T/3_Research_Code_and_Evidence/External_Dataset_Study_2026-09/experiments/new_datasets/runtime/python_packages/z3/lib/libz3.dll"
export OPA="$(cygpath -w "$ARC/tools/opa/opa_windows_amd64.exe")"
export BALANA_CP="$(cygpath -w "$ARC/tools/xacml/classes");$(cygpath -w "$ARC/tools/xacml/lib")\*"
export PATH="$ARC/tools/xacml/azul_jdk/zulu21.52.203-ca-jdk21.0.12.1-win_x64/bin:$PATH"
export SMT="$T/3_Research_Code_and_Evidence/smt-access-control-conflicts"
