//! E25-07 typed solver termination and output-status classification.
//!
//! This module deliberately separates process execution from solver claims.
//! A zero exit status plus a SAT/UNSAT status line is only a reported result;
//! SAT still requires assignment validation and UNSAT still requires a checked
//! proof certificate. Existing E25-04/E25-05 result structs remain unchanged.

use std::process::ExitStatus;

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum ProcessTermination {
    Exited { code: i32 },
    Signaled { signal: i32, core_dumped: bool },
    Unknown,
}

impl ProcessTermination {
    /// Preserve the distinction between a normal exit and a signal termination.
    pub fn from_exit_status(status: &ExitStatus) -> Self {
        if let Some(code) = status.code() {
            return Self::Exited { code };
        }
        #[cfg(unix)]
        {
            use std::os::unix::process::ExitStatusExt;
            if let Some(signal) = status.signal() {
                return Self::Signaled {
                    signal,
                    core_dumped: status.core_dumped(),
                };
            }
        }
        Self::Unknown
    }
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum ReportedSolverStatus {
    Sat,
    Unsat,
    Unknown,
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub enum SolverOutputError {
    InvalidUtf8,
    MissingStatus,
    DuplicateStatus,
    MissingStatusValue { line: usize },
    ExtraStatusTokens { line: usize },
    UnsupportedStatus { line: usize, value: String },
    UnexpectedRecord { line: usize, marker: String },
}

impl std::fmt::Display for SolverOutputError {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        match self {
            Self::InvalidUtf8 => f.write_str("solver output is not valid UTF-8"),
            Self::MissingStatus => f.write_str("solver output has no status record"),
            Self::DuplicateStatus => f.write_str("solver output has duplicate status records"),
            Self::MissingStatusValue { line } => {
                write!(f, "missing solver status at line {line}")
            }
            Self::ExtraStatusTokens { line } => {
                write!(f, "extra tokens in status at line {line}")
            }
            Self::UnsupportedStatus { line, value } => {
                write!(f, "unsupported solver status {value} at line {line}")
            }
            Self::UnexpectedRecord { line, marker } => {
                write!(f, "unexpected solver output record {marker} at line {line}")
            }
        }
    }
}

impl std::error::Error for SolverOutputError {}

/// Parse exactly one conventional status record. Comment and assignment lines
/// are permitted; assignment semantics are checked by the SAT verifier later.
pub fn parse_solver_status(output: &[u8]) -> Result<ReportedSolverStatus, SolverOutputError> {
    let text = std::str::from_utf8(output).map_err(|_| SolverOutputError::InvalidUtf8)?;
    let mut found = None;
    for (index, raw) in text.lines().enumerate() {
        let line = index + 1;
        let mut fields = raw.split_whitespace();
        let Some(marker) = fields.next() else {
            continue;
        };
        match marker {
            "c" | "v" => continue,
            "s" => {
                let value = fields
                    .next()
                    .ok_or(SolverOutputError::MissingStatusValue { line })?;
                if fields.next().is_some() {
                    return Err(SolverOutputError::ExtraStatusTokens { line });
                }
                if found.is_some() {
                    return Err(SolverOutputError::DuplicateStatus);
                }
                found = Some(match value {
                    "SAT" | "SATISFIABLE" => ReportedSolverStatus::Sat,
                    "UNSAT" | "UNSATISFIABLE" => ReportedSolverStatus::Unsat,
                    "UNKNOWN" => ReportedSolverStatus::Unknown,
                    other => {
                        return Err(SolverOutputError::UnsupportedStatus {
                            line,
                            value: other.to_owned(),
                        });
                    }
                });
            }
            other => {
                return Err(SolverOutputError::UnexpectedRecord {
                    line,
                    marker: other.to_owned(),
                });
            }
        }
    }
    found.ok_or(SolverOutputError::MissingStatus)
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub enum SolverRunDisposition {
    TimedOut,
    OutputTruncated,
    Signaled { signal: i32, core_dumped: bool },
    NonZeroExit { code: i32 },
    UnknownTermination,
    MalformedOutput(SolverOutputError),
    ReportedSat,
    ReportedUnsatUnverified,
    ReportedUnknown,
}

/// Classify execution without upgrading solver text into verified evidence.
/// Timeout/truncation/abnormal termination take precedence over output claims.
pub fn classify_solver_run(
    termination: ProcessTermination,
    timed_out: bool,
    output_truncated: bool,
    stdout: &[u8],
) -> SolverRunDisposition {
    if timed_out {
        return SolverRunDisposition::TimedOut;
    }
    if output_truncated {
        return SolverRunDisposition::OutputTruncated;
    }
    match termination {
        ProcessTermination::Signaled {
            signal,
            core_dumped,
        } => {
            return SolverRunDisposition::Signaled {
                signal,
                core_dumped,
            };
        }
        ProcessTermination::Unknown => return SolverRunDisposition::UnknownTermination,
        ProcessTermination::Exited { code: 0 } => {}
        ProcessTermination::Exited { code } => {
            return SolverRunDisposition::NonZeroExit { code };
        }
    }
    match parse_solver_status(stdout) {
        Ok(ReportedSolverStatus::Sat) => SolverRunDisposition::ReportedSat,
        Ok(ReportedSolverStatus::Unsat) => SolverRunDisposition::ReportedUnsatUnverified,
        Ok(ReportedSolverStatus::Unknown) => SolverRunDisposition::ReportedUnknown,
        Err(error) => SolverRunDisposition::MalformedOutput(error),
    }
}

/// Classify a native process exit status without discarding Unix signal data.
pub fn classify_exit_status(
    status: &ExitStatus,
    timed_out: bool,
    output_truncated: bool,
    stdout: &[u8],
) -> SolverRunDisposition {
    classify_solver_run(
        ProcessTermination::from_exit_status(status),
        timed_out,
        output_truncated,
        stdout,
    )
}

#[cfg(test)]
mod tests {
    use super::*;

    #[cfg(unix)]
    #[test]
    fn extracts_signal_termination_from_unix_exit_status() {
        use std::os::unix::process::ExitStatusExt;

        let status = ExitStatus::from_raw(9);
        assert_eq!(
            ProcessTermination::from_exit_status(&status),
            ProcessTermination::Signaled {
                signal: 9,
                core_dumped: false,
            }
        );
    }

    #[test]
    fn parses_each_supported_status_and_ignores_comments_and_assignment_lines() {
        assert_eq!(
            parse_solver_status(b"c run\ns SATISFIABLE\nv 1 -2 0\n"),
            Ok(ReportedSolverStatus::Sat)
        );
        assert_eq!(
            parse_solver_status(b"s UNSATISFIABLE\n"),
            Ok(ReportedSolverStatus::Unsat)
        );
        assert_eq!(
            parse_solver_status(b"s UNKNOWN\n"),
            Ok(ReportedSolverStatus::Unknown)
        );
    }

    #[test]
    fn accepts_crlf_status_records_without_weakening_token_validation() {
        assert_eq!(
            parse_solver_status(b"c solver comment\r\ns SATISFIABLE\r\nv 1 0\r\n"),
            Ok(ReportedSolverStatus::Sat)
        );
    }

    #[test]
    fn rejects_missing_duplicate_unsupported_and_malformed_status() {
        assert_eq!(
            parse_solver_status(b"c no status\n"),
            Err(SolverOutputError::MissingStatus)
        );
        assert_eq!(
            parse_solver_status(b"s SAT\ns UNSAT\n"),
            Err(SolverOutputError::DuplicateStatus)
        );
        assert!(matches!(
            parse_solver_status(b"s MAYBE\n"),
            Err(SolverOutputError::UnsupportedStatus { .. })
        ));
        assert!(matches!(
            parse_solver_status(b"s SAT extra\n"),
            Err(SolverOutputError::ExtraStatusTokens { .. })
        ));
        assert_eq!(
            parse_solver_status(&[0xff]),
            Err(SolverOutputError::InvalidUtf8)
        );
    }

    #[test]
    fn rejects_missing_status_values_and_unexpected_records() {
        assert_eq!(
            parse_solver_status(b"s\n"),
            Err(SolverOutputError::MissingStatusValue { line: 1 })
        );
        assert_eq!(
            parse_solver_status(b"solver banner\ns SAT\n"),
            Err(SolverOutputError::UnexpectedRecord {
                line: 1,
                marker: "solver".into(),
            })
        );
    }

    #[cfg(unix)]
    #[test]
    fn classifies_native_exit_status_without_losing_signal_information() {
        use std::os::unix::process::ExitStatusExt;

        let normal = ExitStatus::from_raw(0);
        assert_eq!(
            classify_exit_status(&normal, false, false, b"s SAT\n"),
            SolverRunDisposition::ReportedSat
        );

        let nonzero = ExitStatus::from_raw(7 << 8);
        assert_eq!(
            classify_exit_status(&nonzero, false, false, b"s SAT\n"),
            SolverRunDisposition::NonZeroExit { code: 7 }
        );

        let signaled = ExitStatus::from_raw(9);
        assert_eq!(
            classify_exit_status(&signaled, false, false, b"s SAT\n"),
            SolverRunDisposition::Signaled {
                signal: 9,
                core_dumped: false,
            }
        );
    }

    #[test]
    fn abnormal_termination_precedes_solver_status_text() {
        assert_eq!(
            classify_solver_run(
                ProcessTermination::Exited { code: 7 },
                false,
                false,
                b"s SAT\n"
            ),
            SolverRunDisposition::NonZeroExit { code: 7 }
        );
        assert_eq!(
            classify_solver_run(
                ProcessTermination::Signaled {
                    signal: 9,
                    core_dumped: false,
                },
                false,
                false,
                b"s UNSAT\n"
            ),
            SolverRunDisposition::Signaled {
                signal: 9,
                core_dumped: false,
            }
        );
    }

    #[test]
    fn distinguishes_nonzero_exit_signal_and_unknown_from_output_errors() {
        assert_eq!(
            classify_solver_run(
                ProcessTermination::Exited { code: 9 },
                false,
                false,
                b"s SAT\n"
            ),
            SolverRunDisposition::NonZeroExit { code: 9 }
        );
        assert_eq!(
            classify_solver_run(
                ProcessTermination::Signaled {
                    signal: 9,
                    core_dumped: false
                },
                false,
                false,
                b"s SAT\n"
            ),
            SolverRunDisposition::Signaled {
                signal: 9,
                core_dumped: false
            }
        );
        assert_eq!(
            classify_solver_run(ProcessTermination::Unknown, false, false, b"s SAT\n"),
            SolverRunDisposition::UnknownTermination
        );
        assert!(matches!(
            classify_solver_run(
                ProcessTermination::Exited { code: 0 },
                false,
                false,
                b"s MAYBE\n"
            ),
            SolverRunDisposition::MalformedOutput(_)
        ));
    }

    #[test]
    fn timeout_and_truncation_never_promote_partial_solver_text() {
        assert_eq!(
            classify_solver_run(
                ProcessTermination::Exited { code: 0 },
                true,
                false,
                b"s SAT\n"
            ),
            SolverRunDisposition::TimedOut
        );
        assert_eq!(
            classify_solver_run(
                ProcessTermination::Exited { code: 0 },
                false,
                true,
                b"s SAT\n"
            ),
            SolverRunDisposition::OutputTruncated
        );
    }

    #[test]
    fn sat_and_unsat_are_reported_but_never_claimed_verified() {
        assert_eq!(
            classify_solver_run(
                ProcessTermination::Exited { code: 0 },
                false,
                false,
                b"s SATISFIABLE\n"
            ),
            SolverRunDisposition::ReportedSat
        );
        assert_eq!(
            classify_solver_run(
                ProcessTermination::Exited { code: 0 },
                false,
                false,
                b"s UNSATISFIABLE\n"
            ),
            SolverRunDisposition::ReportedUnsatUnverified
        );
    }

    #[test]
    fn all_nonzero_exit_codes_are_classified_without_match_guards() {
        for code in [i32::MIN, -1, 1, i32::MAX] {
            assert_eq!(
                classify_solver_run(
                    ProcessTermination::Exited { code },
                    false,
                    false,
                    b"s SAT\n"
                ),
                SolverRunDisposition::NonZeroExit { code }
            );
        }
    }
}
