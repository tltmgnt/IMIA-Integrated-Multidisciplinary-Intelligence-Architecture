//! E25-06 Linux process-group containment and inherited resource limits.
//!
//! This is a bounded process-control layer, not a complete OS sandbox.
//! Process groups do not prevent a hostile process from escaping with setsid().

use crate::e25_runner::{SolverInvocation, SolverProcessResult};
use std::{
    io::{Read, Write},
    process::{Command, Stdio},
    sync::{mpsc, Arc, Mutex},
    thread,
    time::{Duration, Instant},
};

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct SolverResourceLimits {
    /// Cumulative CPU time in seconds (RLIMIT_CPU).
    pub cpu_time_seconds: u64,
    /// Maximum virtual address space in bytes (RLIMIT_AS).
    pub address_space_bytes: u64,
    /// Maximum size of an individual file in bytes (RLIMIT_FSIZE).
    pub file_size_bytes: u64,
    /// Maximum number of open file descriptors (RLIMIT_NOFILE).
    pub open_files: u64,
}

impl SolverResourceLimits {
    pub fn validate(self) -> Result<(), SolverIsolationError> {
        if self.cpu_time_seconds == 0
            || self.address_space_bytes == 0
            || self.file_size_bytes == 0
            || self.open_files == 0
        {
            return Err(SolverIsolationError::InvalidLimits(
                "all resource limits must be greater than zero".into(),
            ));
        }
        Ok(())
    }
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct IsolatedSolverProcessResult {
    pub process: SolverProcessResult,
    pub timed_out: bool,
    pub stdout_truncated: bool,
    pub stderr_truncated: bool,
    pub process_group_terminated: bool,
}

#[derive(Debug)]
pub enum SolverIsolationError {
    InvalidInvocation(String),
    InvalidLimits(String),
    UnsupportedPlatform,
    Spawn(String),
    Wait(String),
    StdinWrite(String),
}

impl std::fmt::Display for SolverIsolationError {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        match self {
            Self::InvalidInvocation(s) => write!(f, "invalid isolated invocation: {s}"),
            Self::InvalidLimits(s) => write!(f, "invalid solver resource limits: {s}"),
            Self::UnsupportedPlatform => {
                write!(f, "E25-06 isolated runner is supported only on Linux")
            }
            Self::Spawn(s) => write!(f, "isolated solver spawn failed: {s}"),
            Self::Wait(s) => write!(f, "isolated solver wait failed: {s}"),
            Self::StdinWrite(s) => write!(f, "isolated solver stdin write failed: {s}"),
        }
    }
}
impl std::error::Error for SolverIsolationError {}

#[derive(Default)]
struct Capture {
    bytes: Vec<u8>,
    truncated: bool,
}

fn drain<R: Read>(mut reader: R, cap: usize, out: Arc<Mutex<Capture>>) -> std::io::Result<()> {
    let mut buffer = [0u8; 8192];
    loop {
        let n = reader.read(&mut buffer)?;
        if n == 0 {
            break;
        }
        let mut capture = out.lock().unwrap_or_else(|e| e.into_inner());
        let keep = cap.saturating_sub(capture.bytes.len()).min(n);
        capture.bytes.extend_from_slice(&buffer[..keep]);
        capture.truncated |= keep != n;
    }
    Ok(())
}

#[cfg(target_os = "linux")]
fn to_rlim(value: u64, name: &str) -> Result<libc::rlim_t, SolverIsolationError> {
    let converted = value as libc::rlim_t;
    if converted as u64 != value {
        return Err(SolverIsolationError::InvalidLimits(format!(
            "{name} exceeds platform rlimit range"
        )));
    }
    Ok(converted)
}

#[cfg(target_os = "linux")]
fn child_exited_without_reaping(pid: libc::pid_t) -> Result<bool, SolverIsolationError> {
    loop {
        // WNOWAIT observes termination while keeping the group-leader PID
        // reserved, preventing process-group ID reuse before cleanup.
        let mut info = unsafe { std::mem::zeroed::<libc::siginfo_t>() };
        let result = unsafe {
            libc::waitid(
                libc::P_PID,
                pid as libc::id_t,
                &mut info,
                libc::WEXITED | libc::WNOHANG | libc::WNOWAIT,
            )
        };
        if result == 0 {
            // SAFETY: successful waitid initialized siginfo_t for P_PID.
            return Ok(unsafe { info.si_pid() } != 0);
        }
        let error = std::io::Error::last_os_error();
        if error.kind() == std::io::ErrorKind::Interrupted {
            continue;
        }
        return Err(SolverIsolationError::Wait(error.to_string()));
    }
}

#[cfg(target_os = "linux")]
fn kill_process_group(pgid: u32) -> Result<(), SolverIsolationError> {
    // A process group can already be gone after normal completion.
    let result = unsafe { libc::kill(-(pgid as libc::pid_t), libc::SIGKILL) };
    if result == 0 {
        return Ok(());
    }
    let error = std::io::Error::last_os_error();
    if error.raw_os_error() == Some(libc::ESRCH) {
        Ok(())
    } else {
        Err(SolverIsolationError::Wait(error.to_string()))
    }
}

/// Run a solver in a new process group with inherited per-process rlimits.
///
/// The complete group is terminated on wall-clock expiry, output-pipe drain
/// expiry, and direct-child completion. Output capture is capped independently
/// for stdout and stderr. Existing E25-04/E25-05 entry points are untouched.
/// The returned process status is execution evidence only; this function does
/// not validate SAT witnesses or UNSAT certificates.
#[cfg(target_os = "linux")]
pub fn run_solver_process_isolated(
    invocation: &SolverInvocation,
    timeout: Duration,
    max_output_bytes_per_stream: usize,
    limits: SolverResourceLimits,
) -> Result<IsolatedSolverProcessResult, SolverIsolationError> {
    if invocation.executable.as_os_str().is_empty() {
        return Err(SolverIsolationError::InvalidInvocation(
            "executable path is empty".into(),
        ));
    }
    if !invocation.working_directory.is_dir() {
        return Err(SolverIsolationError::InvalidInvocation(
            "working directory is missing or not a directory".into(),
        ));
    }
    if timeout.is_zero() {
        return Err(SolverIsolationError::InvalidInvocation(
            "timeout must be greater than zero".into(),
        ));
    }
    limits.validate()?;

    let cpu = to_rlim(limits.cpu_time_seconds, "cpu_time_seconds")?;
    let address = to_rlim(limits.address_space_bytes, "address_space_bytes")?;
    let file_size = to_rlim(limits.file_size_bytes, "file_size_bytes")?;
    let open_files = to_rlim(limits.open_files, "open_files")?;

    let mut command = Command::new(&invocation.executable);
    command
        .args(&invocation.arguments)
        .current_dir(&invocation.working_directory)
        .env_clear()
        .envs(&invocation.environment)
        .stdin(Stdio::piped())
        .stdout(Stdio::piped())
        .stderr(Stdio::piped());

    // SAFETY: this hook runs in the child after fork and before exec. It uses
    // only async-signal-safe libc calls and stack-local rlimit values.
    unsafe {
        use std::os::unix::process::CommandExt;
        command.pre_exec(move || {
            if libc::setpgid(0, 0) != 0 {
                return Err(std::io::Error::last_os_error());
            }
            let settings = [
                (libc::RLIMIT_CPU, cpu),
                (libc::RLIMIT_AS, address),
                (libc::RLIMIT_FSIZE, file_size),
                (libc::RLIMIT_NOFILE, open_files),
            ];
            for (resource, value) in settings {
                let limit = libc::rlimit {
                    rlim_cur: value,
                    rlim_max: value,
                };
                if libc::setrlimit(resource, &limit) != 0 {
                    return Err(std::io::Error::last_os_error());
                }
            }
            Ok(())
        });
    }

    let started = Instant::now();
    let mut child = command
        .spawn()
        .map_err(|e| SolverIsolationError::Spawn(e.to_string()))?;
    let pid = child.id();
    let stdout = match child.stdout.take() {
        Some(pipe) => pipe,
        None => {
            let _ = kill_process_group(pid);
            let _ = child.wait();
            return Err(SolverIsolationError::Wait("stdout pipe unavailable".into()));
        }
    };
    let stderr = match child.stderr.take() {
        Some(pipe) => pipe,
        None => {
            let _ = kill_process_group(pid);
            let _ = child.wait();
            return Err(SolverIsolationError::Wait("stderr pipe unavailable".into()));
        }
    };
    let out = Arc::new(Mutex::new(Capture::default()));
    let err = Arc::new(Mutex::new(Capture::default()));
    let (out_tx, out_rx) = mpsc::channel();
    let (err_tx, err_rx) = mpsc::channel();
    let out_thread = {
        let out = Arc::clone(&out);
        thread::spawn(move || {
            let _ = out_tx.send(drain(stdout, max_output_bytes_per_stream, out));
        })
    };
    let err_thread = {
        let err = Arc::clone(&err);
        thread::spawn(move || {
            let _ = err_tx.send(drain(stderr, max_output_bytes_per_stream, err));
        })
    };

    let mut stdin = match child.stdin.take() {
        Some(pipe) => pipe,
        None => {
            let _ = kill_process_group(pid);
            let _ = child.wait();
            return Err(SolverIsolationError::StdinWrite(
                "stdin pipe unavailable".into(),
            ));
        }
    };
    let input = invocation.stdin.clone();
    let (write_tx, write_rx) = mpsc::channel();
    let write_thread = thread::spawn(move || {
        let _ = write_tx.send(stdin.write_all(&input));
    });

    let mut timed_out = loop {
        match child_exited_without_reaping(pid as libc::pid_t) {
            Ok(true) => break false,
            Ok(false) if started.elapsed() < timeout => {
                thread::sleep(Duration::from_millis(5));
            }
            Ok(false) => {
                kill_process_group(pid)?;
                break true;
            }
            Err(error) => {
                let _ = kill_process_group(pid);
                let _ = child.wait();
                return Err(error);
            }
        }
    };
    let mut io_failure = None;
    if !timed_out {
        let remaining = timeout.saturating_sub(started.elapsed());
        match write_rx.recv_timeout(remaining) {
            Ok(Ok(())) => {}
            Ok(Err(error)) => {
                io_failure = Some(SolverIsolationError::StdinWrite(error.to_string()));
            }
            Err(mpsc::RecvTimeoutError::Timeout) => timed_out = true,
            Err(mpsc::RecvTimeoutError::Disconnected) => {
                io_failure = Some(SolverIsolationError::StdinWrite(
                    "stdin writer terminated without a result".into(),
                ));
            }
        }
        if !timed_out && io_failure.is_none() {
            let remaining = timeout.saturating_sub(started.elapsed());
            match out_rx.recv_timeout(remaining) {
                Ok(Ok(())) => {}
                Ok(Err(error)) => {
                    io_failure = Some(SolverIsolationError::Wait(format!(
                        "stdout drain failed: {error}"
                    )));
                }
                Err(mpsc::RecvTimeoutError::Timeout) => timed_out = true,
                Err(mpsc::RecvTimeoutError::Disconnected) => {
                    io_failure = Some(SolverIsolationError::Wait(
                        "stdout drain terminated without a result".into(),
                    ));
                }
            }
        }
        if !timed_out && io_failure.is_none() {
            let remaining = timeout.saturating_sub(started.elapsed());
            match err_rx.recv_timeout(remaining) {
                Ok(Ok(())) => {}
                Ok(Err(error)) => {
                    io_failure = Some(SolverIsolationError::Wait(format!(
                        "stderr drain failed: {error}"
                    )));
                }
                Err(mpsc::RecvTimeoutError::Timeout) => timed_out = true,
                Err(mpsc::RecvTimeoutError::Disconnected) => {
                    io_failure = Some(SolverIsolationError::Wait(
                        "stderr drain terminated without a result".into(),
                    ));
                }
            }
        }
    }
    // Terminate any remaining descendants after pipe-drain completion. If a
    // descendant retained a pipe, the drain deadline above first records the
    // timeout; this kill then closes that inherited descriptor and the group.
    if let Err(error) = kill_process_group(pid) {
        let _ = child.wait();
        return Err(error);
    }
    // Reap only after the process-group signal has been delivered while the
    // group-leader PID is still reserved by the unreaped child.
    let status = child
        .wait()
        .map_err(|e| SolverIsolationError::Wait(e.to_string()))?;
    if let Some(error) = io_failure {
        return Err(error);
    }
    drop(write_thread);
    drop(out_thread);
    drop(err_thread);

    let out = out.lock().unwrap_or_else(|e| e.into_inner());
    let err = err.lock().unwrap_or_else(|e| e.into_inner());
    let result = IsolatedSolverProcessResult {
        process: SolverProcessResult {
            exit_code: status.code(),
            success: !timed_out && status.success(),
            stdout: out.bytes.clone(),
            stderr: err.bytes.clone(),
            duration: started.elapsed(),
        },
        timed_out,
        stdout_truncated: out.truncated,
        stderr_truncated: err.truncated,
        process_group_terminated: true,
    };
    Ok(result)
}

#[cfg(not(target_os = "linux"))]
pub fn run_solver_process_isolated(
    _invocation: &SolverInvocation,
    _timeout: Duration,
    _max_output_bytes_per_stream: usize,
    _limits: SolverResourceLimits,
) -> Result<IsolatedSolverProcessResult, SolverIsolationError> {
    Err(SolverIsolationError::UnsupportedPlatform)
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::{collections::BTreeMap, ffi::OsString, path::PathBuf};

    fn invocation(args: &[&str]) -> SolverInvocation {
        SolverInvocation {
            executable: PathBuf::from("/bin/sh"),
            arguments: args.iter().map(OsString::from).collect(),
            working_directory: std::env::temp_dir(),
            environment: BTreeMap::new(),
            stdin: Vec::new(),
        }
    }
    fn limits() -> SolverResourceLimits {
        SolverResourceLimits {
            cpu_time_seconds: 2,
            address_space_bytes: 512 * 1024 * 1024,
            file_size_bytes: 1024 * 1024,
            open_files: 32,
        }
    }

    #[test]
    fn rejects_zero_resource_limits() {
        let invalid = SolverResourceLimits {
            open_files: 0,
            ..limits()
        };
        assert!(matches!(
            invalid.validate(),
            Err(SolverIsolationError::InvalidLimits(_))
        ));
        assert!(matches!(
            run_solver_process_isolated(
                &invocation(&["-c", "exit 0"]),
                Duration::from_secs(1),
                64,
                SolverResourceLimits {
                    cpu_time_seconds: 0,
                    ..limits()
                }
            ),
            Err(SolverIsolationError::InvalidLimits(_))
        ));
    }

    #[cfg(target_os = "linux")]
    #[test]
    fn observes_child_exit_without_reaping_before_process_group_cleanup() {
        let mut child = Command::new("/bin/sh")
            .args(["-c", "exit 7"])
            .spawn()
            .unwrap();
        let pid = libc::pid_t::try_from(child.id()).unwrap();
        let deadline = Instant::now() + Duration::from_secs(2);
        while !child_exited_without_reaping(pid).unwrap() {
            assert!(
                Instant::now() < deadline,
                "child did not exit before deadline"
            );
            thread::sleep(Duration::from_millis(5));
        }
        assert!(child_exited_without_reaping(pid).unwrap());
        assert_eq!(child.wait().unwrap().code(), Some(7));
    }

    #[cfg(target_os = "linux")]
    #[test]
    fn isolated_runner_completes_normally_and_caps_both_streams() {
        let result = run_solver_process_isolated(
            &invocation(&["-c", "printf 123456; printf abcdef >&2"]),
            Duration::from_secs(2),
            4,
            limits(),
        )
        .unwrap();
        assert!(!result.timed_out);
        assert!(result.process.success);
        assert_eq!(result.process.stdout, b"1234");
        assert_eq!(result.process.stderr, b"abcd");
        assert!(result.stdout_truncated);
        assert!(result.stderr_truncated);
        assert!(result.process_group_terminated);
    }

    #[cfg(target_os = "linux")]
    #[test]
    fn isolated_runner_kills_descendant_holding_output_pipe() {
        let started = Instant::now();
        let result = run_solver_process_isolated(
            &invocation(&["-c", "(sleep 5) & printf parent-exit"]),
            Duration::from_millis(300),
            128,
            limits(),
        )
        .unwrap();
        assert!(result.timed_out);
        assert!(!result.process.success);
        assert_eq!(result.process.stdout, b"parent-exit");
        assert!(started.elapsed() < Duration::from_secs(2));
    }

    #[cfg(target_os = "linux")]
    #[test]
    fn isolated_runner_enforces_cpu_limit() {
        let result = run_solver_process_isolated(
            &invocation(&["-c", "while :; do :; done"]),
            Duration::from_secs(4),
            128,
            SolverResourceLimits {
                cpu_time_seconds: 1,
                ..limits()
            },
        )
        .unwrap();
        assert!(!result.process.success);
        assert_ne!(result.process.exit_code, Some(0));
    }

    #[cfg(target_os = "linux")]
    #[test]
    fn isolated_runner_applies_all_inherited_resource_limits() {
        let result = run_solver_process_isolated(
            &invocation(&[
                "-c",
                "printf '%s\\n' \"$(ulimit -t)\" \"$(ulimit -v)\" \"$(ulimit -f)\" \"$(ulimit -n)\"",
            ]),
            Duration::from_secs(2),
            128,
            limits(),
        )
        .unwrap();
        assert!(result.process.success);
        let values = String::from_utf8(result.process.stdout)
            .unwrap()
            .lines()
            .map(str::to_owned)
            .collect::<Vec<_>>();
        assert_eq!(values.len(), 4);
        assert_eq!(values[0], "2");
        assert!(values[1].parse::<u64>().unwrap() <= 512 * 1024);
        assert!(values[2].parse::<u64>().unwrap() <= 2048);
        assert_eq!(values[3], "32");
    }

    #[cfg(target_os = "linux")]
    #[test]
    fn isolated_runner_surfaces_stdin_broken_pipe() {
        let mut request = invocation(&["-c", "exit 0"]);
        request.stdin = vec![b'x'; 1024 * 1024];
        let result = run_solver_process_isolated(&request, Duration::from_secs(2), 128, limits());
        assert!(matches!(result, Err(SolverIsolationError::StdinWrite(_))));
    }
}
