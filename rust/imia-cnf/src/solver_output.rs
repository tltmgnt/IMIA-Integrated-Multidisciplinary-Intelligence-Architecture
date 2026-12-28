//! Strict parser for conventional SAT solver output, shared by the Rust CLI.
//! SAT assignments are checked against the exact parsed CNF. UNSAT status text
//! is rejected because it is not an independently checkable proof certificate.

/// Parse a complete SAT solver output record. Every declared variable must be
/// assigned exactly once, and each v record must end with a zero terminator.
pub fn parse_sat_solver_output(input: &str, variable_count: usize) -> Result<Vec<bool>, String> {
    let mut values = vec![None; variable_count];
    let mut saw_status = false;
    let mut saw_assignment = false;

    for (line_index, raw) in input.lines().enumerate() {
        let line_number = line_index + 1;
        let mut fields = raw.split_whitespace();
        let Some(marker) = fields.next() else {
            continue;
        };
        match marker {
            "c" => continue,
            "s" => {
                let status = fields
                    .next()
                    .ok_or_else(|| format!("missing solver status at line {line_number}"))?;
                if fields.next().is_some() || saw_status {
                    return Err(format!(
                        "invalid or duplicate solver status at line {line_number}"
                    ));
                }
                saw_status = true;
                match status {
                    "SATISFIABLE" | "SAT" => {}
                    "UNSATISFIABLE" | "UNSAT" => {
                        return Err("UNSAT status is not a checkable proof certificate".into())
                    }
                    other => return Err(format!("unsupported solver status {other}")),
                }
            }
            "v" => {
                if !saw_status {
                    return Err(format!(
                        "assignment appears before solver status at line {line_number}"
                    ));
                }
                saw_assignment = true;
                let mut terminated = false;
                while let Some(token) = fields.next() {
                    let value = token.parse::<i64>().map_err(|_| {
                        format!("invalid assignment literal {token} at line {line_number}")
                    })?;
                    if value == 0 {
                        terminated = true;
                        if fields.next().is_some() {
                            return Err(format!(
                                "tokens after assignment terminator at line {line_number}"
                            ));
                        }
                        break;
                    }
                    let variable = value.unsigned_abs();
                    if variable == 0 || variable > variable_count as u64 {
                        return Err(format!(
                            "assignment variable {variable} outside formula range"
                        ));
                    }
                    let slot = &mut values[(variable - 1) as usize];
                    if slot.is_some() {
                        return Err(format!("variable {variable} assigned more than once"));
                    }
                    *slot = Some(value > 0);
                }
                if !terminated {
                    return Err(format!(
                        "assignment line {line_number} is missing zero terminator"
                    ));
                }
            }
            other => {
                return Err(format!(
                    "unexpected solver output record {other} at line {line_number}"
                ))
            }
        }
    }
    if !saw_status {
        return Err("missing SATISFIABLE status".into());
    }
    if variable_count > 0 && !saw_assignment {
        return Err("missing assignment records".into());
    }
    values
        .into_iter()
        .enumerate()
        .map(|(index, value)| value.ok_or_else(|| format!("variable {} is missing", index + 1)))
        .collect()
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn parses_valid_single_and_multiple_assignment_lines() {
        assert_eq!(
            parse_sat_solver_output("s SATISFIABLE\nv 1 -2 0\n", 2),
            Ok(vec![true, false])
        );
        assert_eq!(
            parse_sat_solver_output("s SAT\nv 1 0\nv -2 0\n", 2),
            Ok(vec![true, false])
        );
    }

    #[test]
    fn rejects_unsat_unknown_and_missing_status() {
        assert!(parse_sat_solver_output("s UNSATISFIABLE\n", 0).is_err());
        assert!(parse_sat_solver_output("s UNKNOWN\n", 0).is_err());
        assert!(parse_sat_solver_output("v 1 0\n", 1).is_err());
    }

    #[test]
    fn rejects_duplicate_missing_out_of_range_and_unterminated_literals() {
        assert!(parse_sat_solver_output("s SATISFIABLE\nv 1 1 0\n", 1).is_err());
        assert!(parse_sat_solver_output("s SATISFIABLE\nv 1 0\n", 2).is_err());
        assert!(parse_sat_solver_output("s SATISFIABLE\nv 2 0\n", 1).is_err());
        assert!(parse_sat_solver_output("s SATISFIABLE\nv 1\n", 1).is_err());
        assert!(parse_sat_solver_output("s SATISFIABLE\nv 1 0 extra\n", 1).is_err());
    }

    #[test]
    fn handles_zero_variable_empty_formula() {
        assert_eq!(
            parse_sat_solver_output("s SATISFIABLE\n", 0),
            Ok(vec![])
        );
    }

    #[test]
    fn rejects_duplicate_status_records() {
        assert!(parse_sat_solver_output("s SATISFIABLE\ns SATISFIABLE\nv 1 0\n", 1).is_err());
    }
}
