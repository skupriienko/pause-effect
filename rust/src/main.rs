#![forbid(unsafe_code)]

use pause_effect_rs::{scan_pauses, scan_result_to_json};
use std::env;
use std::io::{self, BufReader, BufWriter, Read, Write};

fn read_exact_or_eof<R: Read>(reader: &mut R, buf: &mut [u8]) -> io::Result<bool> {
    let mut read = 0usize;
    while read < buf.len() {
        match reader.read(&mut buf[read..]) {
            Ok(0) => {
                if read == 0 {
                    return Ok(false);
                }
                return Err(io::Error::new(
                    io::ErrorKind::UnexpectedEof,
                    "truncated frame header",
                ));
            }
            Ok(n) => read += n,
            Err(e) if e.kind() == io::ErrorKind::Interrupted => continue,
            Err(e) => return Err(e),
        }
    }
    Ok(true)
}

fn read_u32_le(slice: &[u8], offset: &mut usize) -> Result<u32, &'static str> {
    if *offset + 4 > slice.len() {
        return Err("truncated_u32");
    }
    let bytes: [u8; 4] = slice[*offset..*offset + 4]
        .try_into()
        .map_err(|_| "slice_u32")?;
    *offset += 4;
    Ok(u32::from_le_bytes(bytes))
}

fn write_response<W: Write>(writer: &mut W, status: u8, data: &[u8]) -> io::Result<()> {
    writer.write_all(&[status])?;
    writer.write_all(&(data.len() as u32).to_le_bytes())?;
    writer.write_all(data)?;
    writer.flush()
}

fn handle_scan(payload: &[u8]) -> Result<String, &'static str> {
    let mut offset = 0usize;
    let max_phrase_words = (read_u32_le(payload, &mut offset)? as usize).max(1);
    let lang_len = read_u32_le(payload, &mut offset)? as usize;
    if offset + lang_len > payload.len() {
        return Err("truncated_lang");
    }
    let lang = std::str::from_utf8(&payload[offset..offset + lang_len]).map_err(|_| "bad_lang")?;
    offset += lang_len;
    let text = std::str::from_utf8(&payload[offset..]).map_err(|_| "bad_text")?;
    let res = scan_pauses(text, lang, max_phrase_words);
    Ok(scan_result_to_json(&res))
}

fn run_worker() -> io::Result<()> {
    let stdin = io::stdin();
    let stdout = io::stdout();
    let mut reader = BufReader::new(stdin.lock());
    let mut writer = BufWriter::new(stdout.lock());

    let mut header = [0u8; 5];
    while read_exact_or_eof(&mut reader, &mut header)? {
        let op = header[0];
        let len = u32::from_le_bytes([header[1], header[2], header[3], header[4]]) as usize;
        let mut payload = vec![0u8; len];
        if len > 0 && !read_exact_or_eof(&mut reader, &mut payload)? {
            break;
        }
        if op == 1 {
            match handle_scan(&payload) {
                Ok(json) => write_response(&mut writer, 0, json.as_bytes())?,
                Err(err) => write_response(&mut writer, 1, err.as_bytes())?,
            }
        } else {
            write_response(&mut writer, 1, b"unknown_op")?;
        }
    }
    Ok(())
}

fn main() {
    let args: Vec<String> = env::args().collect();
    if args.iter().any(|a| a == "--worker") {
        if let Err(err) = run_worker() {
            eprintln!("pause-effect-rs worker error: {err}");
            std::process::exit(1);
        }
        return;
    }
    let mut input = String::new();
    if io::stdin().read_to_string(&mut input).is_err() {
        eprintln!("Failed to read stdin");
        std::process::exit(1);
    }
    let res = scan_pauses(&input, "auto", 3);
    println!("{}", scan_result_to_json(&res));
}
