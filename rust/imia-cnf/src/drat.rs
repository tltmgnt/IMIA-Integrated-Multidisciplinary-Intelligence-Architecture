//! DRAT certificate verification for exact DIMACS CNF byte sources.
//! Implements RUP, RAT (first literal as pivot), and clause deletion.
//! This is an executable checker; Lean correspondence is a separate obligation.
use sha2::{Digest, Sha256};
use std::collections::BTreeSet;

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct DratReport {
    pub status: &'static str,
    pub source_dimacs_sha256: String,
    pub proof_sha256: String,
    pub additions: usize,
    pub deletions: usize,
    pub final_empty_clause: bool,
}
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct DratError(pub String);
impl std::fmt::Display for DratError {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result { f.write_str(&self.0) }
}
impl std::error::Error for DratError {}

fn digest(bytes: &[u8]) -> String {
    format!("{:x}", Sha256::digest(bytes))
}
fn parse_clause(line: &str, vars: usize, line_no: usize) -> Result<Vec<i64>, DratError> {
    let mut out = Vec::new();
    let mut ended = false;
    for token in line.split_whitespace() {
        let n = token.parse::<i64>().map_err(|_| DratError(format!("line {line_no}: malformed literal {token}")))?;
        if n == 0 {
            if ended { return Err(DratError(format!("line {line_no}: multiple terminators"))); }
            ended = true;
            continue;
        }
        if ended { return Err(DratError(format!("line {line_no}: tokens after terminator"))); }
        if n.unsigned_abs() > vars as u64 { return Err(DratError(format!("line {line_no}: literal outside DIMACS variable range"))); }
        if out.contains(&n) { continue; }
        if out.contains(&-n) { return Ok(vec![i64::MIN]); } // tautology sentinel
        out.push(n);
    }
    if !ended { return Err(DratError(format!("line {line_no}: missing zero terminator"))); }
    Ok(out)
}
fn unit_propagates_unsat(db: &[Vec<i64>], assumptions: &[i64], vars: usize) -> bool {
    let mut values = vec![0i8; vars + 1];
    for &lit in assumptions {
        let v = lit.unsigned_abs() as usize;
        if v == 0 || v > vars { return false; }
        let val = if lit > 0 { 1 } else { -1 };
        if values[v] == -val { return true; }
        values[v] = val;
    }
    loop {
        let mut changed = false;
        for clause in db {
            if clause.first() == Some(&i64::MIN) { continue; }
            let mut satisfied = false;
            let mut unassigned = 0;
            let mut last = 0;
            for &lit in clause {
                let val = values[lit.unsigned_abs() as usize];
                if val != 0 && ((lit > 0 && val == 1) || (lit < 0 && val == -1)) { satisfied = true; break; }
                if val == 0 { unassigned += 1; last = lit; }
            }
            if satisfied { continue; }
            if unassigned == 0 { return true; }
            if unassigned == 1 {
                let v = last.unsigned_abs() as usize;
                let val = if last > 0 { 1 } else { -1 };
                if values[v] == -val { return true; }
                if values[v] == 0 { values[v] = val; changed = true; }
            }
        }
        if !changed { return false; }
    }
}
fn is_rup(db: &[Vec<i64>], clause: &[i64], vars: usize) -> bool {
    let assumptions: Vec<i64> = clause.iter().map(|x| -*x).collect();
    unit_propagates_unsat(db, &assumptions, vars)
}
fn is_rat(db: &[Vec<i64>], clause: &[i64], vars: usize) -> bool {
    let Some(&pivot) = clause.first() else { return is_rup(db, clause, vars); };
    for other in db {
        if other.first() == Some(&i64::MIN) || !other.contains(&-pivot) { continue; }
        let mut resolvent: Vec<i64> = clause.iter().copied().filter(|x| *x != pivot).collect();
        resolvent.extend(other.iter().copied().filter(|x| *x != -pivot));
        let set: BTreeSet<i64> = resolvent.iter().copied().collect();
        if resolvent.iter().any(|x| set.contains(&-*x)) { continue; }
        if !is_rup(db, &resolvent, vars) { return false; }
    }
    true
}

/// Verify DRAT proof bytes against exact DIMACS source bytes. An optional expected
/// digest prevents a proof from being replayed against a substituted source.
pub fn verify_drat(dimacs: &[u8], proof: &[u8], expected_source_sha256: Option<&str>) -> Result<DratReport, DratError> {
    let source_hash = digest(dimacs);
    if expected_source_sha256.is_some_and(|expected| expected != source_hash) {
        return Err(DratError("source DIMACS SHA-256 mismatch".into()));
    }
    let text = std::str::from_utf8(dimacs).map_err(|e| DratError(format!("DIMACS is not UTF-8: {e}")))?;
    let formula = crate::parse_dimacs(text).map_err(|e| DratError(e.to_string()))?;
    if !crate::is_well_formed(&formula) { return Err(DratError("ill-formed DIMACS formula".into())); }
    let vars = formula.variable_count;
    let mut db: Vec<Vec<i64>> = formula.clauses.iter().map(|c| c.iter().map(|l| if l.positive {(l.variable_index+1) as i64} else {-((l.variable_index+1) as i64)}).collect()).collect();
    let proof_text = std::str::from_utf8(proof).map_err(|e| DratError(format!("proof is not UTF-8: {e}")))?;
    let mut additions = 0usize;
    let mut deletions = 0usize;
    let mut final_empty = false;
    let lines: Vec<&str> = proof_text.lines().collect();
    for (idx, raw) in lines.iter().enumerate() {
        let line_no = idx + 1;
        let line = raw.trim();
        if line.is_empty() || line.starts_with('c') { continue; }
        if final_empty { return Err(DratError(format!("line {line_no}: proof continues after empty clause"))); }
        let deletion = line.starts_with('d') && line.split_whitespace().next() == Some("d");
        let body = if deletion { line[1..].trim() } else { line };
        let clause = parse_clause(body, vars, line_no)?;
        if clause.first() == Some(&i64::MIN) {
            if deletion { return Err(DratError(format!("line {line_no}: tautological deletion"))); }
        }
        if deletion {
            let pos = db.iter().position(|c| *c == clause).ok_or_else(|| DratError(format!("line {line_no}: deleting clause not present")))?;
            db.remove(pos); deletions += 1;
        } else {
            if !is_rup(&db, &clause, vars) && !is_rat(&db, &clause, vars) {
                return Err(DratError(format!("line {line_no}: addition is neither RUP nor RAT")));
            }
            final_empty = clause.is_empty();
            db.push(clause); additions += 1;
        }
    }
    if !final_empty { return Err(DratError("incomplete DRAT proof: final empty clause not derived".into())); }
    Ok(DratReport { status: "verified_unsat_certificate", source_dimacs_sha256: source_hash, proof_sha256: digest(proof), additions, deletions, final_empty_clause: true })
}

#[cfg(test)]
mod tests {
    use super::*;
    const UNSAT: &[u8] = b"p cnf 1 2\n1 0\n-1 0\n";
    const PROOF: &[u8] = b"0\n";
    #[test] fn accepts_rup_empty_clause_and_binds_source() {
        let hash = digest(UNSAT);
        let r = verify_drat(UNSAT, PROOF, Some(&hash)).unwrap();
        assert!(r.final_empty_clause);
        assert_eq!(r.status, "verified_unsat_certificate");
    }
    #[test] fn rejects_source_substitution() {
        assert!(verify_drat(b"p cnf 1 1\n1 0\n", PROOF, Some(&digest(UNSAT))).is_err());
    }
    #[test] fn rejects_invalid_addition() {
        assert!(verify_drat(b"p cnf 1 0\n", b"1 0\n0\n", None).is_err());
    }
    #[test] fn rejects_invalid_deletion() {
        assert!(verify_drat(UNSAT, b"d 1 0\n0\n", None).is_err());
    }
    #[test] fn rejects_malformed_and_incomplete_proofs() {
        assert!(verify_drat(UNSAT, b"1 x 0\n", None).is_err());
        assert!(verify_drat(UNSAT, b"1 0\n", None).is_err());
    }
    #[test] fn accepts_deletion_and_then_final_empty_clause() {
        let cnf = b"p cnf 1 2\n1 0\n-1 0\n";
        let proof = b"d 1 0\n0\n";
        assert!(verify_drat(cnf, proof, None).is_ok());
    }
}
