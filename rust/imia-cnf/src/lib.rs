//! Executable companion to IMIA's Lean CNF serialization and certificate model.
//!
//! The bit-level format intentionally mirrors:
//! - encodeUnaryNat n = n true bits followed by false;
//! - literal = unary variable index + polarity bit;
//! - clause = unary literal count + encoded literals;
//! - formula = unary variable count + unary clause count + encoded clauses.
//!
//! This crate provides executable behavior. The Lean development remains the
//! source of machine-checked mathematical claims; this crate does not itself
//! prove asymptotic runtime bounds or P vs NP results.

pub mod drat;
pub mod drat_adjudication;
pub mod e25;
#[cfg(target_os = "linux")]
pub mod e25_isolation;
pub mod e25_runner;
pub mod e25_status;
pub mod eventuality;
pub mod eventuality_journal;
pub mod experiment;
pub mod solver_output;
