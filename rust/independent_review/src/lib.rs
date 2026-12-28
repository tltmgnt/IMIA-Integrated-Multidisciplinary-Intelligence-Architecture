//! IRRL-Ω: Independent Research Review Layer contracts.
//! These contracts validate records; they do not authenticate identities,
//! prove theorems, or authorize TECT-X claim-state transitions.
use sha2::{Digest, Sha256};
use std::collections::{BTreeMap, BTreeSet};

pub mod assurance_manifest;
pub mod certificate;
pub mod e14_dependency_export;
pub mod e14_source_inventory;
undefined