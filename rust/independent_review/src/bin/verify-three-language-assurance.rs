use imia_independent_review::assurance_manifest::validate_assurance_manifest;
use serde_json::Value;
use std::{env,fs,process};
fn main(){
 let Some(path)=env::args_os().nth(1)else{eprintln!("usage: verify-three-language-assurance <manifest.json>");process::exit(2)};
 let result=fs::read(path).map_err(|e|e.to_string()).and_then(|b|serde_json::from_slice::<Value>(&b).map_err(|e|e.to_string())).and_then(|v|validate_assurance_manifest(&v));
 match result{Ok(())=>println!(r#"{{"schema":"imia.three_language_assurance.v1","valid":true}}"#),Err(e)=>{eprintln!("THREE_LANGUAGE_ASSURANCE: FAIL: {e}");process::exit(2)}}
}
