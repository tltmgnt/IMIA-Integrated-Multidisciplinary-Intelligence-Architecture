#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../../.." && pwd)"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
c++ -std=c++17 -Wall -Wextra -Werror -pedantic "$ROOT/cpp/imia-cnf/verify_drat.cpp" -o "$TMP/check"
printf 'p cnf 1 2\n1 0\n-1 0\n' >"$TMP/u.cnf"
printf '0\n' >"$TMP/empty.drat"
"$TMP/check" "$TMP/u.cnf" "$TMP/empty.drat" | grep -q '^VERIFIED_UNSAT'
printf 'p cnf 4 5\n1 2 0\n1 -2 0\n-1 2 0\n-1 -2 0\n-3 2 0\n' >"$TMP/rat.cnf"
printf '3 4 0\n1 0\n-1 0\n0\n' >"$TMP/rat.drat"
"$TMP/check" "$TMP/rat.cnf" "$TMP/rat.drat" | grep -q '^VERIFIED_UNSAT'
printf 'p cnf 2 3\n1 0\n-1 0\n2 0\n' >"$TMP/d.cnf"
printf 'd 2 0\n0\n' >"$TMP/d.drat"
"$TMP/check" "$TMP/d.cnf" "$TMP/d.drat" | grep -q '^VERIFIED_UNSAT'
printf 'p cnf 1 1\n1 0\n' >"$TMP/s.cnf"
if "$TMP/check" "$TMP/s.cnf" "$TMP/empty.drat" >/dev/null 2>&1; then exit 1; fi
printf '1\n' >"$TMP/truncated.drat"
if "$TMP/check" "$TMP/u.cnf" "$TMP/truncated.drat" >/dev/null 2>&1; then exit 1; fi
printf '2 0\n0\n' >"$TMP/range.drat"
if "$TMP/check" "$TMP/u.cnf" "$TMP/range.drat" >/dev/null 2>&1; then exit 1; fi
printf 'x 0\n0\n' >"$TMP/bad.drat"
if "$TMP/check" "$TMP/u.cnf" "$TMP/bad.drat" >/dev/null 2>&1; then exit 1; fi
printf 'c comment\n3\n4 0\n1 0\n-1 0\n0\n' >"$TMP/multi.drat"
"$TMP/check" "$TMP/rat.cnf" "$TMP/multi.drat" | grep -q '^VERIFIED_UNSAT'
echo "PASS: independent C++ DRAT verifier fixtures"