// SPDX-License-Identifier: MIT
//! Offline D08 comparison of two immediate directory listings. No payload reads.
use std::env;
use std::fmt::Write;
use std::fs;
use std::io::{self, Write as _};
use std::os::unix::ffi::OsStrExt;
use std::path::Path;
use std::process::ExitCode;

fn listing(root: &Path) -> io::Result<String> {
    if !root.symlink_metadata()?.is_dir() {
        return Err(io::Error::other("expected a directory"));
    }
    let mut rows = Vec::new();
    for item in fs::read_dir(root)? {
        if rows.len() == 256 {
            return Err(io::Error::other("directory exceeds fixture limit"));
        }
        let entry = item?;
        let ty = entry.file_type()?;
        let kind = if ty.is_dir() {
            'D'
        } else if ty.is_file() {
            'F'
        } else if ty.is_symlink() {
            'L'
        } else {
            'O'
        };
        rows.push((entry.file_name(), kind));
    }
    rows.sort_unstable();
    let mut result = String::new();
    for (name, kind) in rows {
        write!(result, "{kind} ").unwrap();
        // Escape controls, backslashes and non-ASCII bytes without a lossy UTF-8 conversion.
        for &byte in name.as_bytes() {
            for c in std::ascii::escape_default(byte) {
                result.push(char::from(c));
            }
        }
        result.push('\n');
    }
    Ok(result)
}

#[cfg(with_rustyfiles)]
fn first(mut a: &[u8], mut b: &[u8]) -> io::Result<Option<u64>> {
    filediff::first_difference(&mut a, &mut b, &|| false)
}

#[cfg(not(with_rustyfiles))]
fn first(a: &[u8], b: &[u8]) -> io::Result<Option<u64>> {
    let offset = a.iter().zip(b).position(|(x, y)| x != y);
    Ok(offset
        .or_else(|| (a.len() != b.len()).then_some(a.len().min(b.len())))
        .map(|i| i as u64))
}

fn browse() -> io::Result<()> {
    let args: Vec<_> = env::args_os().skip(1).collect();
    if !matches!(args.as_slice(), [a, b] if a == "left" && b == "right") {
        return Err(io::Error::other("expected left right"));
    }
    let a = listing(Path::new("left"))?;
    let b = listing(Path::new("right"))?;
    let comparison = match first(a.as_bytes(), b.as_bytes())? {
        Some(index) => format!("first difference at byte {index}"),
        None => "equal listings".to_owned(),
    };
    write!(io::stdout().lock(), "[left]\n{a}[right]\n{b}{comparison}\n")
}

fn main() -> ExitCode {
    match browse() {
        Ok(()) => ExitCode::SUCCESS,
        Err(e) => {
            eprintln!("browse failed: {e}");
            ExitCode::FAILURE
        }
    }
}
