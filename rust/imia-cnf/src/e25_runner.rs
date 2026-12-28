//! E25-04 controlled solver process invocation.
//!
//! This module creates a direct child process without a command shell, starts it
//! in a caller-provided working directory, clears inherited environment
//! variables, and captures its input/output. It is a process boundary, NOT an OS
//! sandbox: hard timeouts, memory/CPU limits, process-tree containment, and
//! bounded output capture are deliberately deferred to later E25 slices.

use std::{
    collections::BTreeMap,
    ffi::OsString,
    io::Write,
    path::PathBuf,
    process::{Command, ExitStatus, Stdio},
    thread,
    time::{Duration, Instant},
};

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct SolverInvocation {
    /// Executable path. Prefer an absolute, independently pinned path.
    pub executable: PathBuf,
    /// Arguments passed directly to the executable; no shell expansion occurs.
    pub arguments: Vec<OsString>,
    /// Existing per-run directory. The runner does not create or delete it.
    pub working_directory: PathBuf,
    /// Exact environment allowlist. The inherited environment is cleared.
    pub environment: BTreeMap<OsString, OsString>,
    /// Bytes written to the child's standard input.
    pub stdin: Vec<u8>,
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct SolverProcessResult {
    pub exit_code: Option<i32>,
    pub success: bool,
    pub stdout: Vec<u8>,
    pub stderr: Vec<u8>,
    pub duration: Duration,
}

#[derive(Debug)]
pub enum SolverRunnerError {
    InvalidInvocation(String),
    Spawn(String),
    StdinWrite(String),
    Wait(String),
}

impl std::fmt::Display for SolverRunnerError {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        match self {
            Self::InvalidInvocation(message) => write!(f, "invalid solver invocation: {message}"),
            Self::Spawn(message) => write!(f, "solver process could not start: {message}"),
            Self::StdinWrite(message) => write!(f, "solver stdin write failed: {message}"),
            Self::Wait(message) => write!(f, "solver process wait failed: {message}"),
        }
    }
}

impl std::error::Error for SolverRunnerError {}

fn validate(invocation: &SolverInvocation) -> Result<(), SolverRunnerError> {
    if invocation.executable.as_os_str().is_empty() {
        return Err(SolverRunnerError::InvalidInvocation(
            "executable path is empty".into(),
        ));
    }
    if !invocation.working_directory.is_dir() {
        return Err(SolverRunnerError::InvalidInvocation(
            "working directory does not exist or is not a directory".into(),
        ));
    }
    for key in invocation.environment.keys() {
        if key.is_empty() || key.to_string_lossy().contains('=') {
            return Err(SolverRunnerError::InvalidInvocation(
                "environment keys must be nonempty and cannot contain '='".into(),
            ));
        }
    }
    Ok(())
}

/// Run one solver executable as a direct child process.
///
/// No shell is involved. Inherited environment variables are removed before
/// the explicit allowlist is applied. The child is waited for without a
/// deadline in this E25-04 slice; callers must not treat this as timeout-safe.
/// Output is captured in memory and is not yet size-bounded.
pub fn run_solver_process(
    invocation: &SolverInvocation,
) -> Result<SolverProcessResult, SolverRunnerError> {
    validate(invocation)?;

    let mut command = Command::new(&invocation.executable);
    command
        .args(&invocation.arguments)
        .current_dir(&invocation.working_directory)
        .env_clear()
        .envs(&invocation.environment)
        .stdin(Stdio::piped())
        .stdout(Stdio::piped())
        .stderr(Stdio::piped());

    let started = Instant::now();
    let mut child = command
        .spawn()
        .map_err(|error| SolverRunnerError::Spawn(error.to_string()))?;

    // Drain stdout/stderr while stdin is written to avoid pipe-capacity
    // deadlocks when a solver emits output before consuming all input.
    let mut stdin = child.stdin.take().ok_or_else(|| {
        SolverRunnerError::StdinWrite("child stdin pipe was not available".into())
    })?;
    let input = invocation.stdin.clone();
    let writer = thread::spawn(move || stdin.write_all(&input));

    let output = child
        .wait_with_output()
        .map_err(|error| SolverRunnerError::Wait(error.to_string()))?;

    match writer.join() {
        Ok(Ok(())) => {}
        Ok(Err(error)) => {
            return Err(SolverRunnerError::StdinWrite(error.to_string()));
        }
        Err(_) => {
            return Err(SolverRunnerError::StdinWrite(
                "stdin writer thread panicked".into(),
            ));
        }
    }

    Ok(SolverProcessResult {
        exit_code: output.status.code(),
        success: output.status.success(),
        stdout: output.stdout,
        stderr: output.stderr,
        duration: started.elapsed(),
    })
}

/// Convert an ExitStatus into the stable optional numeric representation.
pub fn exit_code(status: ExitStatus) -> Option<i32> {
    status.code()
}

#[cfg(test)]
mod tests {
    use super::*;

    fn invocation(executable: &str, arguments: &[&str]) -> SolverInvocation {
        SolverInvocation {
            executable: PathBuf::from(executable),
            arguments: arguments.iter().map(OsString::from).collect(),
            working_directory: std::env::temp_dir(),
            environment: BTreeMap::new(),
            stdin: Vec::new(),
        }
    }

    #[cfg(unix)]
    #[test]
    fn captures_stdout_stderr_and_nonzero_exit_without_shell_interpolation() {
        let run = run_solver_process(&invocation(
            "/bin/sh",
            &["-c", "printf 'out'; printf 'err' >&2; exit 7"],
        ))
        .unwrap();
        assert_eq!(run.stdout, b"out");
        assert_eq!(run.stderr, b"err");
        assert_eq!(run.exit_code, Some(7));
        assert!(!run.success);
    }

    #[cfg(unix)]
    #[test]
    fn inherited_environment_is_cleared_and_allowlist_is_applied() {
        let mut call = invocation("/bin/sh", &["-c", "printf '%s' \"$E25_ALLOWED\""]);
        call.environment
            .insert(OsString::from("E25_ALLOWED"), OsString::from("only-this"));
        let run = run_solver_process(&call).unwrap();
        assert_eq!(run.stdout, b"only-this");
    }

    #[cfg(unix)]
    #[test]
    fn stdin_is_delivered_to_child() {
        let mut call = invocation("/bin/sh", &["-c", "cat"]);
        call.stdin = b"deterministic-input".to_vec();
        let run = run_solver_process(&call).unwrap();
        assert_eq!(run.stdout, b"deterministic-input");
        assert!(run.success);
    }

    #[test]
    fn rejects_missing_working_directory_before_spawning() {
        let mut call = invocation("not-used", &[]);
        call.working_directory = PathBuf::from(
            std::env::temp_dir().join("imia-e25-directory-that-must-not-exist"),
        );
        assert!(matches!(
            run_solver_process(&call),
            Err(SolverRunnerError::InvalidInvocation(_))
        ));
    }
}
