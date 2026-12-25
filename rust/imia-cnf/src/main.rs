use std::{env, fs, process};

use imia_cnf::{parse_assignment, parse_dimacs, verify_assignment};

fn run() -> Result<bool, String> {
    let args: Vec<String> = env::args().collect();
    if args.len() != 5 || args[1] != "verify" || args[3] != "--assignment" {
        return Err("Usage: imia-cnf verify <file.cnf> --assignment <signed-literals>".into());
    }
    let input = fs::read_to_string(&args[2])
        .map_err(|e| format!("cannot read {}: {e}", args[2]))?;
    let formula = parse_dimacs(&input).map_err(|e| e.to_string())?;
    let assignment = parse_assignment(&args[4], formula.variable_count)?;
    Ok(verify_assignment(&formula, &assignment))
}

fn main() {
    match run() {
        Ok(true) => println!("ACCEPTED"),
        Ok(false) => {
            println!("REJECTED");
            process::exit(1);
        }
        Err(error) => {
            eprintln!("{error}");
            process::exit(2);
        }
    }
}
