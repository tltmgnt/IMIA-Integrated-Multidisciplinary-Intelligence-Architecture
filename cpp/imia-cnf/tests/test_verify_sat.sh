#!/usr/bin/env bash
set -euo pipefail

root="$(cd "$(dirname "\${BASH_SOURCE[0]}")/.." && pwd)"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT

"\${CXX:-c++}" -std=c++17 -Wall -Wextra -Werror -pedantic \
  "$root/verify_sat.cpp" -o "$tmp/imia-cnf-verify"

cat > "$tmp/sat.cnf" <<'EOF'
c two-clause satisfiable fixture
p cnf 2 2
1 -2 0
2 0
EOF
cat > "$tmp/sat.assignment" <<'EOF'
s SATISFIABLE
v 1 2 0
EOF
"$tmp/imia-cnf-verify" "$tmp/sat.cnf" "$tmp/sat.assignment"

cat > "$tmp/unsat.assignment" <<'EOF'
s UNSATISFIABLE
EOF
if "$tmp/imia-cnf-verify" "$tmp/sat.cnf" "$tmp/unsat.assignment"; then
  echo "ERROR: UNSAT status was incorrectly accepted" >&2
  exit 1
fi

cat > "$tmp/false.assignment" <<'EOF'
s SATISFIABLE
v -1 -2 0
EOF
if "$tmp/imia-cnf-verify" "$tmp/sat.cnf" "$tmp/false.assignment"; then
  echo "ERROR: non-satisfying assignment was incorrectly accepted" >&2
  exit 1
fi

cat > "$tmp/out-of-range.cnf" <<'EOF'
p cnf 1 1
2 0
EOF
if "$tmp/imia-cnf-verify" "$tmp/out-of-range.cnf" "$tmp/sat.assignment"; then
  echo "ERROR: out-of-range CNF literal was incorrectly accepted" >&2
  exit 1
fi

cat > "$tmp/incomplete.assignment" <<'EOF'
s SATISFIABLE
v 1 0
EOF
if "$tmp/imia-cnf-verify" "$tmp/sat.cnf" "$tmp/incomplete.assignment"; then
  echo "ERROR: incomplete assignment was incorrectly accepted" >&2
  exit 1
fi

echo "PASS: C++ SAT witness checker positive and adversarial fixtures"
