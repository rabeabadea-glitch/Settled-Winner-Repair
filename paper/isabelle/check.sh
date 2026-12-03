#!/bin/bash
# Build and check every theory in this folder with Isabelle/HOL.
# Run from the Isabelle Cygwin shell, or through check.ps1.
cd "$(dirname "$0")" || exit 1
isabelle build -v -c -D . 2>&1
