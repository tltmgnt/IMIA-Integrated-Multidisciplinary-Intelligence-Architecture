#!/usr/bin/env bash
set -euo pipefail

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT

cargo build --manifest-path "$repo_root/rust/imia-cnf/Cargo.toml"
rust_checker="$repo_root/rust/imia-cnf/target/debug/imia-cnf"
if [[ ! -x "$rust_checker" ]]; then rust_checker="$repo_root/target/debug/imia-cnf"; fi
if [[ ! -x "$rust_checker" ]]; then echo "Rust imia-cnf binary not found after cargo build" >&2; exit 1; fi

"${CXX:-c++}" -std=c++17 -Wall -Wextra -Werror -pedantic \
  "$repo_root/cpp/imia-cnf/verify_sat.cpp" -o "$tmp/cpp-checker"

cat > "$tmp/sat.cnf" <<'EOF'
c shared cross-language fixture
p cnf 2 2
1 -2 0
2 0
EOF
cat > "$tmp/valid.out" <<'EOF'
s SATISFIABLE
v 1 2 0
EOF
cat > "$tmp/invalid.out" <<'EOF'
s SATISFIABLE
v -1 -2 0
EOF
cat > "$tmp/unsat-status.out" <<'EOF'
s UNSATISFIABLE
EOF
cat > "$tmp/incomplete.out" <<'EOF'
s SATISFIABLE
v 1 0
EOF
cat > "$tmp/duplicate.out" <<'EOF'
s SATISFIABLE
v 1 0
v -1 2 0
EOF
cat > "$tmp/assignment-before-status.out" <<'EOF'
v 1 2 0
s SATISFIABLE
EOF

check_case() {
  local label="$1" output="$2" expected="$3"
  local rust_status=0 cpp_status=0
  "$rust_checker" verify-sat-output "$tmp/sat.cnf" "$output" >/dev/null 2>&1 || rust_status=$?
  "$tmp/cpp-checker" "$tmp/sat.cnf" "$output" >/dev/null 2>&1 || cpp_status=$?
  local rust_accept=0 cpp_accept=0
  [[ "$rust_status" -eq 0 ]] && rust_accept=1
  [[ "$cpp_status" -eq 0 ]] && cpp_accept=1
  if [[ "$rust_accept" -ne "$cpp_accept" || "$rust_accept" -ne "$expected" ]]; then
    echo "FAIL: $label rust=$rust_status cpp=$cpp_status expected_accept=$expected" >&2
    exit 1
  fi
  echo "PASS: $label (Rust and C++ agree)"
}

check_case valid-witness "$tmp/valid.out" 1
check_case false-witness "$tmp/invalid.out" 0
check_case unsat-status-only "$tmp/unsat-status.out" 0
check_case incomplete-witness "$tmp/incomplete.out" 0
check_case duplicate-variable "$tmp/duplicate.out" 0
check_case assignment-before-status "$tmp/assignment-before-status.out" 0
echo "PASS: cross-language SAT witness differential fixtures"
