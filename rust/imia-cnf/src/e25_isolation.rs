//! E25-06 Linux process-group isolation and per-process resource limits.
//!
//! This is a defense-in-depth runner primitive, not a complete hostile-code
//! sandbox. It uses a dedicated process group and inherited POSIX rlimits.
//! Container/VM isolation, namespaces, seccomp, cgroups, filesystem policy,
//! network policy, and aggregate process-tree accounting remain external duties.

use std::{
    io::{Read, Write},
    os::unix::process::CommandExt,
    process::{Child, Command, Stdio},
    sync::{mpsc, Arc, Mutex},
    thread,
    time::{Duration, Instant},
};

use crate::e25_runner::{BoundedSolverProcessResult, SolverInvocation, SolverProcessResult};

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct SolverResourceLimits {
    /// CPU seconds per process (soft and hard limit).
    pub cpu_seconds: u64,
    /// Virtual address-space bytes per process.
    pub address_space_bytes: u64,
    /// Maximum size of an individual file created by a process.
    pub file_size_bytes: u64,
    /// Maximum number of simultaneously open file descriptors per process.
    pub open_files: u64,
}

impl SolverResourceLimits {
    fn validate(&self) -> Result<(), String> {
        if self.cpu_seconds == 0
            || self.address_space_bytes == 0
            || self.file_size_bytes == 0
            || self.open_files == 0
        {
            return Err("all Linux resource limits must be greater than zero".into());
        }
        Ok(())
    }
}

#[derive(Default)]
struct Capture {
    bytes: Vec<u8>,
    truncated: bool,
}

fn drain<R: Read>(
    mut reader: R,
    limit: usize,
    capture: Arc<Mutex<Capture>>,
) -> std::io::Result<()> {
    let mut buffer = [0u8; 8192];
    loop {
        let count = reader.read(&mut buffer)?;
        if count == 0 {
            return Ok(());
        }
        let mut output = capture.lock().unwrap_or_else(|p| p.into_inner());
        let remaining = limit.saturating_sub(output.bytes.len());
        let keep = remaining.min(count);
        output.bytes.extend_from_slice(&buffer[..keep]);
        output.truncated |= keep < count;
    }
}

struct ProcessGroupGuard {
    pgid: i32,
    armed: bool,
}

impl ProcessGroupGuard {
    fn terminate(&mut self) -> std::io::Result<()> {
        // SAFETY: a negative pid targets the dedicated process group created
        // in the pre-exec hook; it cannot target an unrelated positive PID.
        let result = unsafe { libc::kill(-self.pgid, libc::SIGKILL) };
        if result == 0 {
            self.armed = false;
            return Ok(());
        }
        let error = std::io::Error::last_os_error();
        if error.raw_os_error() == Some(libc::ESRCH) {
            self.armed = false;
            Ok(())
        } else {
            Err(error)
        }
    }
}

impl Drop for ProcessGroupGuard {
    fn drop(&mut self) {
        if self.armed {
            // Best-effort fail-closed cleanup on every early-return path.
            // SAFETY: pgid belongs to the dedicated group created for this run.
            unsafe {
                libc::kill(-self.pgid, libc::SIGKILL);
            }
        }
    }
}

fn configure_limit(
    resource: libc::__rlimit_resource_t,
    value: u64,
) -> Result<(libc::__rlimit_resource_t, libc::rlim_t), String> {
    let converted = libc::rlim_t::try_from(value)
        .map_err(|_| format!("resource limit {value} exceeds platform rlim_t"))?;
    Ok((resource, converted))
}

fn child_exited_without_reaping(pid: libc::pid_t) -> std::io::Result<bool> {
    loop {
        // WNOWAIT observes termination without releasing the PID. Keeping the
        // child unreaped prevents PGID reuse before the process group is killed.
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
            // SAFETY: waitid succeeded and initialized siginfo_t for P_PID.
            return Ok(unsafe { info.si_pid() } != 0);
        }
        let error = std::io::Error::last_os_error();
        if error.kind() == std::io::ErrorKind::Interrupted {
            continue;
        }
        return Err(error);
    }
}

fn spawn_isolated(
    invocation: &SolverInvocation,
    limits: &SolverResourceLimits,
) -> Result<Child, std::io::Error> {
    let configured = [
        configure_limit(libc::RLIMIT_CPU, limits.cpu_seconds),
        configure_limit(libc::RLIMIT_AS, limits.address_space_bytes),
        configure_limit(libc::RLIMIT_FSIZE, limits.file_size_bytes),
        configure_limit(libc::RLIMIT_NOFILE, limits.open_files),
    ];
    let mut resource_limits = Vec::with_capacity(configured.len());
    for limit in configured {
        match limit {
            Ok(value) => resource_limits.push(value),
            Err(message) => {
                return Err(std::io::Error::new(
                    std::io::ErrorKind::InvalidInput,
                    message,
                ))
            }
        }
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

    // SAFETY: the hook performs only async-signal-safe syscalls and uses
    // precomputed scalar data. It runs in the child between fork and exec.
    unsafe {
        command.pre_exec(move || {
            if libc::setpgid(0, 0) != 0 {
                return Err(std::io::Error::last_os_error());
            }
            for (resource, value) in &resource_limits {
                let limit = libc::rlimit {
                    rlim_cur: *value,
                    rlim_max: *value,
                };
                if libc::setrlimit(*resource, &limit) != 0 {
                    return Err(std::io::Error::last_os_error());
                }
            }
            Ok(())
        });
    }
    command.spawn()
}

/// Run a solver in a dedicated Linux process group with per-process rlimits.
///
/// Timeout or pipe-drain deadline kills the entire process group, not only the
/// direct child. Output retention is independently bounded for stdout/stderr.
/// The child is reaped. This does not provide aggregate tree memory/CPU quotas,
/// namespace isolation, seccomp, filesystem/network restrictions, or protection
/// against a descendant deliberately escaping its process group.
pub fn run_solver_process_isolated(
    invocation: &SolverInvocation,
    timeout: Duration,
    max_output_bytes_per_stream: usize,
    limits: &SolverResourceLimits,
) -> Result<BoundedSolverProcessResult, crate::e25_runner::SolverRunnerError> {
    use crate::e25_runner::SolverRunnerError;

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
    if timeout.is_zero() {
        return Err(SolverRunnerError::InvalidInvocation(
            "solver timeout must be greater than zero".into(),
        ));
    }
    limits
        .validate()
        .map_err(SolverRunnerError::InvalidInvocation)?;

    let started = Instant::now();
    let mut child = spawn_isolated(invocation, limits)
        .map_err(|error| SolverRunnerError::Spawn(error.to_string()))?;
    let pgid = i32::try_from(child.id()).map_err(|_| {
        SolverRunnerError::Spawn("child PID exceeds Linux process-group range".into())
    })?;
    let mut group = ProcessGroupGuard { pgid, armed: true };

    macro_rules! abort_run {
        ($error:expr) => {{
            let _ = group.terminate();
            let _ = child.kill();
            let _ = child.wait();
            return Err($error);
        }};
    }

    let stdout = match child.stdout.take() {
        Some(pipe) => pipe,
        None => abort_run!(SolverRunnerError::Wait(
            "child stdout pipe was not available".into()
        )),
    };
    let stderr = match child.stderr.take() {
        Some(pipe) => pipe,
        None => abort_run!(SolverRunnerError::Wait(
            "child stderr pipe was not available".into()
        )),
    };
    let stdout_capture = Arc::new(Mutex::new(Capture::default()));
    let stderr_capture = Arc::new(Mutex::new(Capture::default()));
    let (stdout_tx, stdout_rx) = mpsc::channel();
    let (stderr_tx, stderr_rx) = mpsc::channel();
    let stdout_worker = {
        let capture = Arc::clone(&stdout_capture);
        thread::spawn(move || {
            let _ = stdout_tx.send(drain(stdout, max_output_bytes_per_stream, capture));
        })
    };
    let stderr_worker = {
        let capture = Arc::clone(&stderr_capture);
        thread::spawn(move || {
            let _ = stderr_tx.send(drain(stderr, max_output_bytes_per_stream, capture));
        })
    };

    let mut stdin = match child.stdin.take() {
        Some(pipe) => pipe,
        None => abort_run!(SolverRunnerError::StdinWrite(
            "child stdin pipe was not available".into()
        )),
    };
    let input = invocation.stdin.clone();
    let (writer_tx, writer_rx) = mpsc::channel();
    let writer_worker = thread::spawn(move || {
        let _ = writer_tx.send(stdin.write_all(&input));
    });

    let mut timed_out = loop {
        match child_exited_without_reaping(pgid) {
            Ok(true) => break false,
            Ok(false) if started.elapsed() < timeout => {
                thread::sleep(Duration::from_millis(5));
            }
            Ok(false) => break true,
            Err(error) => abort_run!(SolverRunnerError::Wait(error.to_string())),
        }
    };

    if !timed_out {
        let remaining = timeout.saturating_sub(started.elapsed());
        match writer_rx.recv_timeout(remaining) {
            Ok(Ok(())) => {}
            Ok(Err(error)) => abort_run!(SolverRunnerError::StdinWrite(error.to_string())),
            Err(mpsc::RecvTimeoutError::Timeout) => timed_out = true,
            Err(mpsc::RecvTimeoutError::Disconnected) => {
                abort_run!(SolverRunnerError::StdinWrite(
                    "stdin writer terminated".into()
                ));
            }
        }
        if !timed_out {
            let remaining = timeout.saturating_sub(started.elapsed());
            match stdout_rx.recv_timeout(remaining) {
                Ok(Ok(())) => {}
                Ok(Err(error)) => abort_run!(SolverRunnerError::Wait(error.to_string())),
                Err(mpsc::RecvTimeoutError::Timeout) => timed_out = true,
                Err(mpsc::RecvTimeoutError::Disconnected) => {
                    abort_run!(SolverRunnerError::Wait("stdout reader terminated".into()));
                }
            }
        }
        if !timed_out {
            let remaining = timeout.saturating_sub(started.elapsed());
            match stderr_rx.recv_timeout(remaining) {
                Ok(Ok(())) => {}
                Ok(Err(error)) => abort_run!(SolverRunnerError::Wait(error.to_string())),
                Err(mpsc::RecvTimeoutError::Timeout) => timed_out = true,
                Err(mpsc::RecvTimeoutError::Disconnected) => {
                    abort_run!(SolverRunnerError::Wait("stderr reader terminated".into()));
                }
            }
        }
    }

    // Kill any same-group descendants even after a clean direct-child exit;
    // a solver must not leave background workers behind on the success path.
    if let Err(error) = group.terminate() {
        abort_run!(SolverRunnerError::Wait(error.to_string()));
    }
    // The process group is terminated while the direct child remains an
    // unreaped zombie, preventing its PID/PGID from being reused by another
    // process group before the negative-PID signal is delivered.
    let status = match child.wait() {
        Ok(status) => status,
        Err(error) => abort_run!(SolverRunnerError::Wait(error.to_string())),
    };

    drop(writer_worker);
    drop(stdout_worker);
    drop(stderr_worker);

    let stdout = stdout_capture.lock().unwrap_or_else(|p| p.into_inner());
    let stderr = stderr_capture.lock().unwrap_or_else(|p| p.into_inner());
    let result = BoundedSolverProcessResult {
        process: SolverProcessResult {
            exit_code: status.code(),
            success: !timed_out && status.success(),
            stdout: stdout.bytes.clone(),
            stderr: stderr.bytes.clone(),
            duration: started.elapsed(),
        },
        timed_out,
        stdout_truncated: stdout.truncated,
        stderr_truncated: stderr.truncated,
    };
    Ok(result)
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
            cpu_seconds: 2,
            address_space_bytes: 512 * 1024 * 1024,
            file_size_bytes: 1024 * 1024,
            open_files: 64,
        }
    }

    #[test]
    fn observes_exit_without_reaping_until_process_group_cleanup() {
        let mut child = std::process::Command::new("/bin/sh")
            .args(["-c", "exit 7"])
            .spawn()
            .unwrap();
        let pid = child.id() as libc::pid_t;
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

    #[test]
    fn kills_descendant_processes_when_direct_child_exits_but_pipe_remains_open() {
        let started = Instant::now();
        let result = run_solver_process_isolated(
            &invocation(&["-c", "(sleep 5) & printf done"]),
            Duration::from_millis(120),
            1024,
            &limits(),
        )
        .unwrap();
        assert!(result.timed_out);
        assert!(!result.process.success);
        assert_eq!(result.process.stdout, b"done");
        assert!(started.elapsed() < Duration::from_secs(2));
    }

    #[test]
    fn enforces_output_retention_limit_and_completes_normally() {
        let result = run_solver_process_isolated(
            &invocation(&["-c", "printf 123456789"]),
            Duration::from_secs(2),
            4,
            &limits(),
        )
        .unwrap();
        assert!(!result.timed_out);
        assert!(result.process.success);
        assert_eq!(result.process.stdout, b"1234");
        assert!(result.stdout_truncated);
    }

    #[test]
    fn drains_stdout_and_stderr_after_each_retention_cap_is_reached() {
        let result = run_solver_process_isolated(
            &invocation(&[
                "-c",
                "head -c 131072 /dev/zero; head -c 131072 /dev/zero >&2",
            ]),
            Duration::from_secs(3),
            4,
            &limits(),
        )
        .unwrap();

        assert!(!result.timed_out);
        assert!(result.process.success);
        assert_eq!(result.process.stdout, vec![0; 4]);
        assert_eq!(result.process.stderr, vec![0; 4]);
        assert!(result.stdout_truncated);
        assert!(result.stderr_truncated);
    }

    #[test]
    fn rejects_zero_for_each_resource_limit_before_spawn() {
        for field in ["cpu", "address_space", "file_size", "open_files"] {
            let mut invalid = limits();
            match field {
                "cpu" => invalid.cpu_seconds = 0,
                "address_space" => invalid.address_space_bytes = 0,
                "file_size" => invalid.file_size_bytes = 0,
                "open_files" => invalid.open_files = 0,
                _ => unreachable!("test enumerates known resource fields"),
            }

            let result = run_solver_process_isolated(
                &invocation(&["-c", "exit 0"]),
                Duration::from_secs(1),
                1024,
                &invalid,
            );
            assert!(
                matches!(
                    result,
                    Err(crate::e25_runner::SolverRunnerError::InvalidInvocation(_))
                ),
                "zero {field} limit must be rejected before spawn"
            );
        }
    }

    #[test]
    fn cpu_limit_is_applied_to_child() {
        let mut strict = limits();
        strict.cpu_seconds = 1;
        let result = run_solver_process_isolated(
            &invocation(&["-c", "while :; do :; done"]),
            Duration::from_secs(4),
            1024,
            &strict,
        )
        .unwrap();
        assert!(!result.timed_out);
        assert!(
            !result.process.success,
            "CPU rlimit should terminate the busy child"
        );
    }

    #[test]
    fn address_space_and_open_file_limits_are_inherited_by_solver() {
        let mut configured = limits();
        configured.address_space_bytes = 128 * 1024 * 1024;
        configured.open_files = 32;
        let result = run_solver_process_isolated(
            &invocation(&["-c", "printf '%s:%s' \"$(ulimit -v)\" \"$(ulimit -n)\""]),
            Duration::from_secs(2),
            128,
            &configured,
        )
        .unwrap();
        assert!(!result.timed_out);
        assert!(result.process.success);
        assert_eq!(result.process.stdout, b"131072:32");
    }

    #[test]
    fn file_size_limit_is_enforced_by_kernel_for_solver_descendants() {
        let mut configured = limits();
        configured.file_size_bytes = 4096;
        let result = run_solver_process_isolated(
            &invocation(&[
                "-c",
                "f=$(mktemp); dd if=/dev/zero of=\"$f\" bs=8192 count=1 2>/dev/null; wc -c < \"$f\"; rm -f \"$f\"",
            ]),
            Duration::from_secs(2),
            128,
            &configured,
        )
        .unwrap();
        assert!(!result.timed_out);
        assert!(result.process.success);
        assert_eq!(
            String::from_utf8_lossy(&result.process.stdout).trim(),
            "4096"
        );
    }
}
