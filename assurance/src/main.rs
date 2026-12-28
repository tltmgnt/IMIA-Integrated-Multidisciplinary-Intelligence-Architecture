use imia_assurance::{verify_governance_approval, Assessment, Decision, Evidence, Gate, Status};
use std::{env, fs, path::{Path, PathBuf}, process::{Command, Stdio}, io::Write};

#[derive(Debug)]
struct Spec { gate: Gate, agent: String, cwd: String, program: String, args: Vec<String>, independent: bool }

fn parse_specs(path: &Path) -> Result<Vec<Spec>, String> {
    let body = fs::read_to_string(path).map_err(|e| format!("read config: {e}"))?;
    let mut out = Vec::new();
    for (n, line) in body.lines().enumerate() {
        let line = line.trim();
        if line.is_empty() || line.starts_with('#') { continue; }
        let p: Vec<_> = line.split('\t').collect();
        if p.len() != 6 { return Err(format!("{}:{}: expected 6 tab-separated fields", path.display(), n + 1)); }
        let gate = p[0].parse::<Gate>()?;
        if gate == Gate::Governance { return Err("governance is a signed human approval, never a command-configured gate".into()); }
        let args = if p[4].is_empty() { vec![] } else { p[4].split(';').map(str::to_owned).collect() };
        if out.iter().any(|s: &Spec| s.gate == gate) { return Err(format!("duplicate gate {}", gate.id())); }
        out.push(Spec { gate, agent: p[1].into(), cwd: p[2].into(), program: p[3].into(), args, independent: p[5] == "true" });
    }
    for gate in Gate::TECHNICAL {
        if !out.iter().any(|s| s.gate == gate) { return Err(format!("missing required technical gate: {}", gate.id())); }
    }
    if out.len() != Gate::TECHNICAL.len() { return Err("configuration must contain exactly the seven technical gates".into()); }
    Ok(out)
}
fn quote(s: &str) -> String { format!("\"{}\"", s.replace('\\', "\\\\").replace('"', "\\\"").replace('\n', "\\n").replace('\r', "\\r")) }
fn write_report(path: &Path, commit: &str, assessment: &Assessment) -> Result<(), String> {
    let mut s = format!("{{\n  \"commit\": {},\n  \"score\": {},\n  \"decision\": {},\n  \"missing_gates\": [",
        quote(commit), assessment.score(), quote(&format!("{:?}", assessment.decision())));
    for (i, g) in assessment.missing().iter().enumerate() { if i > 0 { s.push(','); } s.push_str(&quote(g.id())); }
    s.push_str("],\n  \"evidence\": [");
    for (i, e) in assessment.records().values().enumerate() {
        if i > 0 { s.push(','); }
        s.push_str(&format!("\n    {{\"gate\":{},\"agent\":{},\"command\":{},\"exit_code\":{},\"artifact\":{},\"independent\":{},\"status\":{}}}",
            quote(e.gate.id()), quote(&e.agent), quote(&e.command), e.exit_code.map(|x| x.to_string()).unwrap_or("null".into()),
            quote(&e.artifact), e.independent, quote(&format!("{:?}", e.status))));
    }
    s.push_str("\n  ]\n}\n");
    fs::write(path, s).map_err(|e| format!("write report: {e}"))
}
fn run(repo: &Path, commit: &str, config: &Path, out: &Path, approval: Option<&Path>, manifest: Option<&Path>) -> Result<Decision, String> {
    let head = Command::new("git").arg("-C").arg(repo).args(["rev-parse", "HEAD"])
        .output().map_err(|e| format!("git rev-parse: {e}"))?;
    if !head.status.success() { return Err("unable to read repository HEAD".into()); }
    let actual = String::from_utf8_lossy(&head.stdout).trim().to_ascii_lowercase();
    if actual != commit.to_ascii_lowercase() { return Err(format!("HEAD mismatch: expected {commit}, found {actual}; no agents executed")); }
    let specs = parse_specs(config)?;
    let mut assessment = Assessment::new(commit)?;
    let evidence_dir = out.parent().unwrap_or(Path::new(".")).join("imia-assurance-evidence");
    fs::create_dir_all(&evidence_dir).map_err(|e| format!("create evidence directory: {e}"))?;
    for spec in specs {
        let cwd = repo.join(&spec.cwd);
        let command_text = format!("{} {}", spec.program, spec.args.join(" "));
        let output = Command::new(&spec.program).args(&spec.args).current_dir(&cwd)
            .env("IMIA_ASSURANCE_COMMIT", commit).env("IMIA_ASSURANCE_AGENT", &spec.agent)
            .stdout(Stdio::piped()).stderr(Stdio::piped()).output()
            .map_err(|e| format!("{} launch failed: {e}", spec.gate.id()))?;
        let log = evidence_dir.join(format!("{}.log", spec.gate.id()));
        let mut file = fs::File::create(&log).map_err(|e| format!("create log: {e}"))?;
        file.write_all(&output.stdout).and_then(|_| file.write_all(&output.stderr)).map_err(|e| format!("write log: {e}"))?;
        let status = if output.status.success() { Status::Pass } else { Status::Fail };
        assessment.record(Evidence { gate: spec.gate, commit: commit.into(), agent: spec.agent, command: command_text,
            exit_code: output.status.code(), artifact: log.display().to_string(), independent: spec.independent, status })?;
        println!("{}: {:?}", spec.gate.id(), status);
    }
    if assessment.decision() != Decision::EligibleForGovernance {
        write_report(out, commit, &assessment)?;
        return Ok(assessment.decision());
    }
    match (approval, manifest) {
        (None, None) => {
            write_report(out, commit, &assessment)?;
            println!("score: {}/100; decision: {:?} (technical gates passed; governance certification not requested)",
                assessment.score(), assessment.decision());
            Ok(assessment.decision())
        }
        (Some(approval), Some(manifest)) => {
            let auth = match verify_governance_approval(repo, commit, approval, manifest) {
                Ok(auth) => auth,
                Err(error) => { write_report(out, commit, &assessment)?; return Err(error); }
            };
            println!("governance: verified signed approval by {} ({})", auth.approver_id(), auth.role());
            assessment.authorize_governance(auth)?;
            write_report(out, commit, &assessment)?;
            println!("score: {}/100; decision: {:?}", assessment.score(), assessment.decision());
            Ok(assessment.decision())
        }
        _ => {
            write_report(out, commit, &assessment)?;
            Err("approval.tsv and evidence-manifest must be supplied together; omit both for a technical-only run".into())
        }
    }
}
fn usage() {
    eprintln!("IMIA Ω∞ assurance orchestrator\n  imia-assure plan\n  imia-assure run <repo> <full-commit-sha> <gates.tsv> <report.json> [<approval.tsv> <evidence-manifest>]");
}
fn main() {
    let args: Vec<String> = env::args().collect();
    if args.get(1).map(String::as_str) == Some("plan") {
        for g in Gate::TECHNICAL { println!("{}\tweight={}\tcritical", g.id(), g.weight()); }
        println!("{}\tweight={}\toptional-release-certification", Gate::Governance.id(), Gate::Governance.weight());
        return;
    }
    let result = match args.get(1).map(String::as_str) {
        Some("run") if args.len() == 6 => run(&PathBuf::from(&args[2]), &args[3], &PathBuf::from(&args[4]),
            &PathBuf::from(&args[5]), None, None),
        Some("run") if args.len() == 8 => run(&PathBuf::from(&args[2]), &args[3], &PathBuf::from(&args[4]),
            &PathBuf::from(&args[5]), Some(Path::new(&args[6])), Some(Path::new(&args[7]))),
        _ => { usage(); std::process::exit(64); }
    };
    match result {
        Ok(Decision::Certified | Decision::EligibleForGovernance) => std::process::exit(0),
        Ok(_) => std::process::exit(2),
        Err(e) => { eprintln!("assurance error: {e}"); std::process::exit(1); }
    }
}


#[cfg(test)]
mod tests {
    use super::*;
    use std::time::{SystemTime, UNIX_EPOCH};

    fn temp_file(contents: &str) -> PathBuf {
        let nonce = SystemTime::now().duration_since(UNIX_EPOCH).unwrap().as_nanos();
        let path = std::env::temp_dir().join(format!("imia-gates-{}-{nonce}.tsv", std::process::id()));
        fs::write(&path, contents).unwrap();
        path
    }
    fn seven_gates() -> String {
        Gate::TECHNICAL.iter().map(|g| format!("{}\tagent-{}\t.\ttrue\t\tfalse\n", g.id(), g.id())).collect()
    }
    #[test]
    fn config_accepts_exactly_seven_technical_gates() {
        let path = temp_file(&seven_gates());
        let parsed = parse_specs(&path).unwrap();
        assert_eq!(parsed.len(), 7);
        let _ = fs::remove_file(path);
    }
    #[test]
    fn config_rejects_command_based_governance() {
        let path = temp_file(&(seven_gates() + "governance\tfake-human\t.\ttrue\t\ttrue\n"));
        assert!(parse_specs(&path).unwrap_err().contains("signed human approval"));
        let _ = fs::remove_file(path);
    }
    #[test]
    fn config_rejects_missing_technical_gate() {
        let path = temp_file("lean_formal\tlean-agent\t.\ttrue\t\tfalse\n");
        assert!(parse_specs(&path).unwrap_err().contains("missing required technical gate"));
        let _ = fs::remove_file(path);
    }
}
