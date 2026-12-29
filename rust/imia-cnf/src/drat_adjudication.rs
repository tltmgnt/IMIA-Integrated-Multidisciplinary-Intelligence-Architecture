//! R25 typed DRAT adjudication states.
//!
//! This module models interpretation, derivation, completion, and execution
//! separately. It does not parse DRAT bytes or implement DRAT semantics.
use serde::{Deserialize, Serialize};

#[derive(Clone, Debug, PartialEq, Eq, Serialize, Deserialize)]
pub enum Interpretation {
    Parsed {
        profile_id: String,
        grammar_version: String,
        parsed_object_digest: String,
        operation_count: usize,
    },
    /// A valid parsed prefix ended at the terminal empty clause, but raw
    /// semantic tokens remain after it and were deliberately not evaluated.
    /// Such a trace cannot be promoted to a complete refutation.
    ParsedPrefixWithUnexaminedSuffix {
        profile_id: String,
        grammar_version: String,
        parsed_object_digest: String,
        parsed_operation_count: usize,
        suffix_token_count: usize,
    },
    InvalidSyntax {
        diagnostic_code: String,
        byte_offset: Option<u64>,
    },
    UnsupportedFeature {
        feature_id: String,
        byte_offset: Option<u64>,
    },
    NotEvaluated {
        reason: String,
    },
}

#[derive(Clone, Debug, PartialEq, Eq, Serialize, Deserialize)]
pub enum Derivation {
    ValidPrefix {
        operations_evaluated: usize,
    },
    InvalidStep {
        operation_index: usize,
        rule_id: String,
        diagnostic_code: String,
    },
    NotEvaluated {
        reason: String,
    },
}

#[derive(Clone, Debug, PartialEq, Eq, Serialize, Deserialize)]
pub enum Completion {
    TerminalEmptyClause { operation_index: usize },
    NoTerminalEmptyClause,
    NotEvaluated { reason: String },
}

#[derive(Clone, Debug, PartialEq, Eq, Serialize, Deserialize)]
pub enum Execution {
    Finished { exit_code: i32, duration_ms: u64 },
    TimedOut { limit_ms: u64 },
    Crashed { signal_or_code: String },
    ResourceLimited { resource: String, limit: String },
    MissingResult { reason: String },
}

#[derive(Clone, Debug, PartialEq, Eq, Serialize, Deserialize)]
pub enum ProofOutcome {
    ValidCompleteRefutation,
    ValidDerivationPrefix,
    InvalidSyntax,
    InvalidDerivation,
    UnsupportedProfileFeature,
    Inconclusive,
}

#[derive(Clone, Debug, PartialEq, Eq, Serialize, Deserialize)]
pub struct Adjudication {
    pub outcome: ProofOutcome,
    pub diagnostics: Vec<String>,
}

/// Project layered evidence into a presentation outcome.
///
/// A complete refutation requires a parsed input, a fully evaluated valid
/// derivation, a terminal empty clause within the evaluated operation range,
/// and a finished execution. This is state-model logic only: no claim is made
/// that the underlying proof operations satisfy any DRAT profile.
pub fn adjudicate(
    interpretation: &Interpretation,
    derivation: &Derivation,
    completion: &Completion,
    execution: &Execution,
) -> Adjudication {
    let inconclusive = |message: &str| Adjudication {
        outcome: ProofOutcome::Inconclusive,
        diagnostics: vec![message.to_owned()],
    };

    match interpretation {
        Interpretation::InvalidSyntax { .. } => {
            if !matches!(derivation, Derivation::NotEvaluated { .. })
                || !matches!(completion, Completion::NotEvaluated { .. })
            {
                return inconclusive(
                    "syntax failure conflicts with downstream semantic evaluation",
                );
            }
            Adjudication {
                outcome: ProofOutcome::InvalidSyntax,
                diagnostics: vec![],
            }
        }
        Interpretation::UnsupportedFeature { .. } => {
            if !matches!(derivation, Derivation::NotEvaluated { .. })
                || !matches!(completion, Completion::NotEvaluated { .. })
            {
                return inconclusive(
                    "unsupported feature conflicts with downstream semantic evaluation",
                );
            }
            Adjudication {
                outcome: ProofOutcome::UnsupportedProfileFeature,
                diagnostics: vec![],
            }
        }
        Interpretation::NotEvaluated { reason } => {
            inconclusive(&format!("input interpretation not evaluated: {reason}"))
        }
        Interpretation::ParsedPrefixWithUnexaminedSuffix {
            suffix_token_count, ..
        } => inconclusive(&format!(
            "terminal empty clause has {suffix_token_count} unexamined semantic suffix token(s)"
        )),
        Interpretation::Parsed {
            operation_count, ..
        } => {
            match derivation {
                Derivation::InvalidStep {
                    operation_index, ..
                } => {
                    if *operation_index >= *operation_count
                        || !matches!(completion, Completion::NotEvaluated { .. })
                    {
                        return inconclusive(
                            "invalid-step index or completion state is inconsistent",
                        );
                    }
                    Adjudication {
                        outcome: ProofOutcome::InvalidDerivation,
                        diagnostics: vec![],
                    }
                }
                Derivation::NotEvaluated { reason } => {
                    inconclusive(&format!("derivation not evaluated: {reason}"))
                }
                Derivation::ValidPrefix {
                    operations_evaluated,
                } => {
                    if *operations_evaluated > *operation_count {
                        return inconclusive(
                            "evaluated operation count exceeds parsed operation count",
                        );
                    }
                    match completion {
                        Completion::TerminalEmptyClause { operation_index } => {
                            if *operation_index >= *operations_evaluated {
                                return inconclusive(
                                    "terminal empty-clause index is outside the evaluated prefix",
                                );
                            }
                            if *operations_evaluated != *operation_count {
                                return inconclusive(
                                    "terminal completion claimed before all parsed operations were evaluated",
                                );
                            }
                            // R25's post-empty-clause rule is still an open profile
                            // blocker. Until a profile explicitly defines trailing
                            // records, accept only an empty clause as the final
                            // parsed operation; do not silently ignore a suffix.
                            if operation_index.checked_add(1) != Some(*operation_count) {
                                return inconclusive(
                                    "post-terminal records require an explicit profile rule",
                                );
                            }
                            if !matches!(execution, Execution::Finished { exit_code: 0, .. }) {
                                return inconclusive(
                                    "complete-refutation evidence requires successful finished execution",
                                );
                            }
                            Adjudication {
                                outcome: ProofOutcome::ValidCompleteRefutation,
                                diagnostics: vec![],
                            }
                        }
                        Completion::NoTerminalEmptyClause => {
                            if !matches!(execution, Execution::Finished { exit_code: 0, .. }) {
                                return inconclusive(
                                    "valid-prefix evidence requires successful finished execution",
                                );
                            }
                            Adjudication {
                                outcome: ProofOutcome::ValidDerivationPrefix,
                                diagnostics: vec![],
                            }
                        }
                        Completion::NotEvaluated { reason } => {
                            inconclusive(&format!("completion not evaluated: {reason}"))
                        }
                    }
                }
            }
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn parsed(count: usize) -> Interpretation {
        Interpretation::Parsed {
            profile_id: "text-drat-research-v1".into(),
            grammar_version: "draft-1".into(),
            parsed_object_digest: "sha256:fixture".into(),
            operation_count: count,
        }
    }
    fn finished() -> Execution {
        Execution::Finished {
            exit_code: 0,
            duration_ms: 1,
        }
    }
    fn not_evaluated() -> (Derivation, Completion) {
        (
            Derivation::NotEvaluated {
                reason: "not run".into(),
            },
            Completion::NotEvaluated {
                reason: "not run".into(),
            },
        )
    }

    #[test]
    fn complete_refutation_requires_all_layers() {
        let result = adjudicate(
            &parsed(3),
            &Derivation::ValidPrefix {
                operations_evaluated: 3,
            },
            &Completion::TerminalEmptyClause { operation_index: 2 },
            &finished(),
        );
        assert_eq!(result.outcome, ProofOutcome::ValidCompleteRefutation);
    }

    #[test]
    fn nonzero_exit_code_cannot_promote_a_complete_refutation() {
        let result = adjudicate(
            &parsed(1),
            &Derivation::ValidPrefix {
                operations_evaluated: 1,
            },
            &Completion::TerminalEmptyClause { operation_index: 0 },
            &Execution::Finished {
                exit_code: 2,
                duration_ms: 1,
            },
        );
        assert_eq!(result.outcome, ProofOutcome::Inconclusive);
    }

    #[test]
    fn valid_prefix_is_not_a_complete_refutation() {
        let result = adjudicate(
            &parsed(3),
            &Derivation::ValidPrefix {
                operations_evaluated: 3,
            },
            &Completion::NoTerminalEmptyClause,
            &finished(),
        );
        assert_eq!(result.outcome, ProofOutcome::ValidDerivationPrefix);
    }

    #[test]
    fn nonzero_exit_code_cannot_promote_a_valid_prefix() {
        let result = adjudicate(
            &parsed(2),
            &Derivation::ValidPrefix {
                operations_evaluated: 2,
            },
            &Completion::NoTerminalEmptyClause,
            &Execution::Finished {
                exit_code: 2,
                duration_ms: 1,
            },
        );
        assert_eq!(result.outcome, ProofOutcome::Inconclusive);
    }

    #[test]
    fn partially_evaluated_valid_prefix_is_not_unsat_evidence() {
        let result = adjudicate(
            &parsed(4),
            &Derivation::ValidPrefix {
                operations_evaluated: 2,
            },
            &Completion::NoTerminalEmptyClause,
            &finished(),
        );
        assert_eq!(result.outcome, ProofOutcome::ValidDerivationPrefix);
    }

    #[test]
    fn syntax_failure_does_not_become_derivation_failure() {
        let (derivation, completion) = not_evaluated();
        let result = adjudicate(
            &Interpretation::InvalidSyntax {
                diagnostic_code: "bad-token".into(),
                byte_offset: Some(7),
            },
            &derivation,
            &completion,
            &finished(),
        );
        assert_eq!(result.outcome, ProofOutcome::InvalidSyntax);
    }

    #[test]
    fn unsupported_feature_is_not_invalid_derivation() {
        let (derivation, completion) = not_evaluated();
        let result = adjudicate(
            &Interpretation::UnsupportedFeature {
                feature_id: "compressed-proof".into(),
                byte_offset: None,
            },
            &derivation,
            &completion,
            &finished(),
        );
        assert_eq!(result.outcome, ProofOutcome::UnsupportedProfileFeature);
    }

    #[test]
    fn invalid_step_is_semantic_failure_after_successful_parse() {
        let result = adjudicate(
            &parsed(2),
            &Derivation::InvalidStep {
                operation_index: 1,
                rule_id: "RAT".into(),
                diagnostic_code: "pivot-failed".into(),
            },
            &Completion::NotEvaluated {
                reason: "stopped at invalid step".into(),
            },
            &finished(),
        );
        assert_eq!(result.outcome, ProofOutcome::InvalidDerivation);
    }

    #[test]
    fn invalid_step_outside_parsed_range_is_inconclusive() {
        let result = adjudicate(
            &parsed(1),
            &Derivation::InvalidStep {
                operation_index: 1,
                rule_id: "RUP".into(),
                diagnostic_code: "bad-step".into(),
            },
            &Completion::NotEvaluated {
                reason: "not reached".into(),
            },
            &finished(),
        );
        assert_eq!(result.outcome, ProofOutcome::Inconclusive);
    }

    #[test]
    fn terminal_clause_outside_evaluated_prefix_is_inconclusive() {
        let result = adjudicate(
            &parsed(3),
            &Derivation::ValidPrefix {
                operations_evaluated: 2,
            },
            &Completion::TerminalEmptyClause { operation_index: 2 },
            &finished(),
        );
        assert_eq!(result.outcome, ProofOutcome::Inconclusive);
    }

    #[test]
    fn terminal_clause_before_unexamined_suffix_is_inconclusive() {
        let result = adjudicate(
            &parsed(4),
            &Derivation::ValidPrefix {
                operations_evaluated: 3,
            },
            &Completion::TerminalEmptyClause { operation_index: 1 },
            &finished(),
        );
        assert_eq!(result.outcome, ProofOutcome::Inconclusive);
    }

    #[test]
    fn post_terminal_records_remain_inconclusive_until_profile_rule_is_frozen() {
        let result = adjudicate(
            &parsed(3),
            &Derivation::ValidPrefix {
                operations_evaluated: 3,
            },
            &Completion::TerminalEmptyClause { operation_index: 1 },
            &finished(),
        );
        assert_eq!(result.outcome, ProofOutcome::Inconclusive);
    }

    #[test]
    fn execution_failure_never_promotes_prefix_to_complete_refutation() {
        let result = adjudicate(
            &parsed(2),
            &Derivation::ValidPrefix {
                operations_evaluated: 2,
            },
            &Completion::TerminalEmptyClause { operation_index: 1 },
            &Execution::TimedOut { limit_ms: 50 },
        );
        assert_eq!(result.outcome, ProofOutcome::Inconclusive);
    }

    #[test]
    fn crash_and_missing_result_are_inconclusive() {
        for execution in [
            Execution::Crashed {
                signal_or_code: "SIGSEGV".into(),
            },
            Execution::MissingResult {
                reason: "adapter emitted no record".into(),
            },
            Execution::ResourceLimited {
                resource: "memory".into(),
                limit: "1GiB".into(),
            },
        ] {
            let result = adjudicate(
                &parsed(0),
                &Derivation::ValidPrefix {
                    operations_evaluated: 0,
                },
                &Completion::NoTerminalEmptyClause,
                &execution,
            );
            assert_eq!(result.outcome, ProofOutcome::Inconclusive);
        }
    }

    #[test]
    fn contradictory_downstream_state_after_syntax_error_is_inconclusive() {
        let result = adjudicate(
            &Interpretation::InvalidSyntax {
                diagnostic_code: "bad".into(),
                byte_offset: None,
            },
            &Derivation::ValidPrefix {
                operations_evaluated: 1,
            },
            &Completion::NoTerminalEmptyClause,
            &finished(),
        );
        assert_eq!(result.outcome, ProofOutcome::Inconclusive);
    }

    #[test]
    fn overreported_operation_count_is_inconclusive() {
        let result = adjudicate(
            &parsed(2),
            &Derivation::ValidPrefix {
                operations_evaluated: 3,
            },
            &Completion::NoTerminalEmptyClause,
            &finished(),
        );
        assert_eq!(result.outcome, ProofOutcome::Inconclusive);
    }

    #[test]
    fn typed_states_round_trip_through_json() {
        let state = Derivation::InvalidStep {
            operation_index: 4,
            rule_id: "RAT".into(),
            diagnostic_code: "failed".into(),
        };
        let json = serde_json::to_string(&state).unwrap();
        let decoded: Derivation = serde_json::from_str(&json).unwrap();
        assert_eq!(decoded, state);
    }
}
