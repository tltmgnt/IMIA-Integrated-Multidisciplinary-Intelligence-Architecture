//! E25-04/E25-05 controlled solver process invocation.
//!
//! The runner creates a direct child process without a command shell, clears
//! inherited environment variables, and applies an explicit environment
//! allowlist. E25-05 adds a deadline and per-stream bounded output capture.
//! This remains a process invocation control, NOT an OS sandbox: CPU/memory
//! limits and process-tree containment require platform-specific isolation.

use std::{
    collections::BTreeMap,
    ffi::OsString,
    io::{Read, Write},
    path::PathBuf,
    process::{Command, ExitStatus, Stdio},
    sync::{Arc, Mutex},
    thread,
    time::{Duration, Instant},
};

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct SolverInvocation {
    pub executable: PathBuf,
    pub arguments: Vec<OsString>,
    pub working_directory: PathBuf,
    pub environment: BTreeMap<OsString, OsString>,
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

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct BoundedSolverProcessResult {
    pub process: SolverProcessResult,
    pub timed_out: bool,
    pub stdout_truncated: bool,
    pub stderr_truncated: bool,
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

#[derive(Default)]
struct OutputCapture {
    bytes: Vec<u8>,
    truncated: bool,
}

fn drain_bounded<R: Read>(
    mut reader: R,
    limit: usize,
    capture: Arc<Mutex<OutputCapture>>,
) -> std::io::Result<()> {
    let mut buffer = [0u8; 8192];
    loop {
        let count = reader.read(&mut buffer)?;
        if count == 0 {
            break;
        }
        let mut output = capture
            .lock()
            .unwrap_or_else(|poisoned| poisoned.into_inner());
        let remaining = limit.saturating_sub(output.bytes.len());
        let keep = remaining.min(count);
        output.bytes.extend_from_slice(&buffer[..keep]);
        output.truncated |= keep < count;
    }
    Ok(())
}

/// E25-04 compatibility API. It has no deadline or output bound.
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
        Ok(Err(error)) => return Err(SolverRunnerError::StdinWrite(error.to_string())),
        Err(_) => {
            return Err(SolverRunnerError::StdinWrite(
                "stdin writer thread panicked".into(),
            ))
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

/// Execute with a wall-clock deadline and independently bounded output streams.
///
/// Readers continue draining after reaching the retention limit, preventing
/// pipe back-pressure from blocking a noisy direct child. On deadline the
/// direct child is killed and reaped. Descendant processes are not contained
/// and may outlive the direct child. Pipe draining is bounded by the same
/// deadline, including when descendants inherit output descriptors; this is
/// not an OS sandbox.
pub fn run_solver_process_bounded(
    invocation: &SolverInvocation,
    timeout: Duration,
    max_output_bytes_per_stream: usize,
) -> Result<BoundedSolverProcessResult, SolverRunnerError> {
    validate(invocation)?;
    if timeout.is_zero() {
        return Err(SolverRunnerError::InvalidInvocation(
            "solver timeout must be greater than zero".into(),
        ));
    }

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
    let stdout = child
        .stdout
        .take()
        .ok_or_else(|| SolverRunnerError::Wait("child stdout pipe was not available".into()))?;
    let stderr = child
        .stderr
        .take()
        .ok_or_else(|| SolverRunnerError::Wait("child stderr pipe was not available".into()))?;
    let stdout_capture = Arc::new(Mutex::new(OutputCapture::default()));
    let stderr_capture = Arc::new(Mutex::new(OutputCapture::default()));
    let (stdout_tx, stdout_rx) = std::sync::mpsc::channel();
    let (stderr_tx, stderr_rx) = std::sync::mpsc::channel();
    let stdout_reader = {
        let capture = Arc::clone(&stdout_capture);
        thread::spawn(move || {
            let result = drain_bounded(stdout, max_output_bytes_per_stream, capture);
            let _ = stdout_tx.send(result);
        })
    };
    let stderr_reader = {
        let capture = Arc::clone(&stderr_capture);
        thread::spawn(move || {
            let result = drain_bounded(stderr, max_output_bytes_per_stream, capture);
            let _ = stderr_tx.send(result);
        })
    };

    let mut stdin = child.stdin.take().ok_or_else(|| {
        SolverRunnerError::StdinWrite("child stdin pipe was not available".into())
    })?;
    let input = invocation.stdin.clone();
    let (writer_tx, writer_rx) = std::sync::mpsc::channel();
    let writer = thread::spawn(move || {
        let result = stdin.write_all(&input);
        let _ = writer_tx.send(result);
    });

    let (status, timed_out) = loop {
        match child.try_wait() {
            Ok(Some(status)) => break (status, false),
            Ok(None) if started.elapsed() < timeout => {
                thread::sleep(Duration::from_millis(5));
            }
            Ok(None) => {
                child
                    .kill()
                    .map_err(|error| SolverRunnerError::Wait(error.to_string()))?;
                let status = child
                    .wait()
                    .map_err(|error| SolverRunnerError::Wait(error.to_string()))?;
                break (status, true);
            }
            Err(error) => return Err(SolverRunnerError::Wait(error.to_string())),
        }
    };

    let mut timed_out = timed_out;
    if !timed_out {
        // A descendant may inherit stdout/stderr after the direct child exits.
        // Bound pipe-drain completion by the same deadline rather than joining
        // workers indefinitely.
        let remaining = timeout.saturating_sub(started.elapsed());
        match writer_rx.recv_timeout(remaining) {
            Ok(Ok(())) => {}
            Ok(Err(error)) => {
                return Err(SolverRunnerError::StdinWrite(error.to_string()));
            }
            Err(_) => timed_out = true,
        }
        if !timed_out {
            let remaining = timeout.saturating_sub(started.elapsed());
            match stdout_rx.recv_timeout(remaining) {
                Ok(Ok(())) => {}
                Ok(Err(error)) => return Err(SolverRunnerError::Wait(error.to_string())),
                Err(_) => timed_out = true,
            }
        }
        if !timed_out {
            let remaining = timeout.saturating_sub(started.elapsed());
            match stderr_rx.recv_timeout(remaining) {
                Ok(Ok(())) => {}
                Ok(Err(error)) => return Err(SolverRunnerError::Wait(error.to_string())),
                Err(_) => timed_out = true,
            }
        }
    }

    // Finished workers are harmless to detach; on timeout, descendants may
    // still hold pipe descriptors, so joining any worker could block forever.
    drop(writer);
    drop(stdout_reader);
    drop(stderr_reader);

    let stdout = stdout_capture
        .lock()
        .unwrap_or_else(|poisoned| poisoned.into_inner());
    let stderr = stderr_capture
        .lock()
        .unwrap_or_else(|poisoned| poisoned.into_inner());
    let stdout_bytes = stdout.bytes.clone();
    let stdout_truncated = stdout.truncated;
    let stderr_bytes = stderr.bytes.clone();
    let stderr_truncated = stderr.truncated;
    drop(stdout);
    drop(stderr);

    Ok(BoundedSolverProcessResult {
        process: SolverProcessResult {
            exit_code: status.code(),
            success: !timed_out && status.success(),
            stdout: stdout_bytes,
            stderr: stderr_bytes,
            duration: started.elapsed(),
        },
        timed_out,
        stdout_truncated,
        stderr_truncated,
    })
}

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
        call.working_directory =
            std::env::temp_dir().join("imia-e25-directory-that-must-not-exist");
        assert!(matches!(
            run_solver_process(&call),
            Err(SolverRunnerError::InvalidInvocation(_))
        ));
    }

    #[cfg(unix)]
    #[test]
    fn bounded_runner_kills_child_after_deadline() {
        let run = run_solver_process_bounded(
            &invocation("/bin/sh", &["-c", "printf before; sleep 2"]),
            Duration::from_millis(40),
            1024,
        )
        .unwrap();
        assert!(run.timed_out);
        assert!(!run.process.success);
        assert_eq!(run.process.stdout, b"before");
    }

    #[cfg(unix)]
    #[test]
    fn bounded_runner_caps_each_output_stream_and_reports_truncation() {
        let run = run_solver_process_bounded(
            &invocation("/bin/sh", &["-c", "printf 123456789; printf abcdef >&2"]),
            Duration::from_secs(2),
            4,
        )
        .unwrap();
        assert!(!run.timed_out);
        assert_eq!(run.process.stdout, b"1234");
        assert_eq!(run.process.stderr, b"abcd");
        assert!(run.stdout_truncated);
        assert!(run.stderr_truncated);
    }

    #[test]
    fn bounded_runner_rejects_zero_timeout() {
        let error =
            run_solver_process_bounded(&invocation("not-used", &[]), Duration::ZERO, 1024)
                .unwrap_err();
        assert!(matches!(error, SolverRunnerError::InvalidInvocation(_)));
    }

    #[cfg(unix)]
    #[test]
    fn bounded_runner_deadlines_when_descendant_keeps_output_pipe_open() {
        let started = Instant::now();
        let run = run_solver_process_bounded(
            &invocation("/bin/sh", &["-c", "(sleep 2) & printf complete"]),
            Duration::from_millis(80),
            1024,
        )
        .unwrap();
        assert!(run.timed_out);
        assert!(!run.process.success);
        assert!(started.elapsed() < Duration::from_millis(800));
    }

    #[cfg(unix)]
    #[test]
    fn bounded_runner_returns_completed_status_when_child_finishes_in_time() {
        let run = run_solver_process_bounded(
            &invocation("/bin/sh", &["-c", "printf complete"]),
            Duration::from_secs(2),
            1024,
        )
        .unwrap();
        assert!(!run.timed_out);
        assert!(run.process.success);
        assert_eq!(run.process.stdout, b"complete");
        assert!(!run.stdout_truncated);
        assert!(!run.stderr_truncated);
    }
}
