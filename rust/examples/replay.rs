use std::env;
use std::fs;

fn main() {
    let path = env::args().nth(1).expect("usage: replay <trace.txt>");
    let text = fs::read_to_string(&path).expect("read trace");
    let mut lines = text.lines();
    let header = lines
        .next()
        .expect("trace header")
        .split_whitespace()
        .map(|value| value.parse::<u32>().expect("integer header"))
        .collect::<Vec<_>>();
    assert!(header.len() >= 3, "header must be: seed world stage");
    let inputs = lines
        .filter_map(|line| {
            let line = line.trim();
            if line.is_empty() {
                None
            } else {
                Some(line.parse::<u32>().expect("integer input mask"))
            }
        })
        .collect::<Vec<_>>();
    let hash = lumentera_guest::replay_hash(header[0], header[1] as u8, header[2] as u8, &inputs);
    println!("{hash}");
}
