use std::{env, fs, process};

use imia_cnf::{parse_assignment, parse_dimacs, verify_assignment, verify_lean_fixtures};

fn run() -> Result<i32, String> {
    let args: Vec<String> = env::args().collect();
    if args.len() == 3 && args[1] == "verify-lean-fixtures" {
        let input = fs::read_to_string(&args[2])
            .map_err(|error| format!("cannot read {}: {error}", args[2]))?;
        let count = verify_lean_fixtures(&input)?;
        println!("VERIFIED {count} Lean-generated CNF fixtures");
        return Ok(0);
    }
    if args.len() != 5 || args[1] != "verify" || args[3] != "--assignment" {
        return Err(
            "Usage: imia-cnf verify <file.cnf> --assignment <signed-literals>\n       imia-cnf verify-lean-fixtures <fixture-file>"
                .into(),
        );
    }

    let input = fs::read_to_string(&args[2])
        .map_err(|error| format!("cannot read {}: {error}", args[2]))?;
    let formula = parse_dimacs(&input).map_err(|error| error.to_string())?;
    let assignment = parse_assignment(&args[4], formula.variable_count)?;
    if !imia_cnf::is_well_formed(&formula) {
        return Err("formula contains an out-of-range variable index".into());
    }
    Ok(if verify_assignment(&formula, &assignment) {
        0
    } else {
        1
    })
}

fn main() {
    match run() {
        Ok(0) => {
            if env::args().nth(1).as_deref() == Some("verify") {
                println!("ACCEPTED");
            }
        }
        Ok(1) => {
            println!("REJECTED");
            process::exit(1);
        }
        Ok(code) => process::exit(code),
        Err(error) => {
            eprintln!("{error}");
            process::exit(2);
        }
    }
}
