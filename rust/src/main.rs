use std::io::{self, Read};

use pause_effect_rs::{scan_pauses, scan_result_to_json};

fn main() {
    let mut input = String::new();
    if io::stdin().read_to_string(&mut input).is_err() {
        eprintln!("Failed to read stdin");
        std::process::exit(1);
    }
    let res = scan_pauses(&input, "auto", 3);
    println!("{}", scan_result_to_json(&res));
}
