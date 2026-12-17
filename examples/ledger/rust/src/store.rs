//! The ledger as a plain text file: one line per thing, in the order created.

use crate::ledger::{Account, AccountKind, Ledger, Transfer};
use crate::values::{format_money, parse_amount, parse_date, parse_floor, parse_name, parse_note};
use std::ffi::OsString;
use std::fs::{self, OpenOptions};
use std::io::{self, Write};
use std::path::Path;

#[derive(Debug)]
pub enum LoadError {
    /// The number of the first line that is malformed or breaks a rule.
    BadLine(usize),
    Io(io::Error),
}

/// No file is an empty ledger.
pub fn load(path: &Path) -> Result<Ledger, LoadError> {
    match fs::read(path) {
        Ok(bytes) => read_ledger(&bytes).map_err(LoadError::BadLine),
        Err(error) if error.kind() == io::ErrorKind::NotFound => Ok(Ledger::default()),
        Err(error) => Err(LoadError::Io(error)),
    }
}

/// Writes a new file beside the old one and then swaps them, so that a reader
/// or a crash never meets a half-written ledger.
pub fn save(ledger: &Ledger, path: &Path) -> io::Result<()> {
    let target = fs::canonicalize(path).unwrap_or_else(|_| path.to_path_buf()); // keep a symlink
    // Replacing a file needs only a writable folder, so ask about the file itself.
    match OpenOptions::new().write(true).open(&target) {
        Err(error) if error.kind() != io::ErrorKind::NotFound => return Err(error),
        _ => {}
    }
    let mut name = OsString::from(target.file_name().unwrap_or_default());
    name.push(format!(".{}.tmp", std::process::id()));
    let temporary = target.with_file_name(name);

    let mut file = OpenOptions::new().write(true).create_new(true).open(&temporary)?;
    let written = (|| {
        if let Ok(old) = fs::metadata(&target) {
            file.set_permissions(old.permissions())?;
        }
        file.write_all(write_ledger(ledger).as_bytes())?;
        file.sync_all()?;
        fs::rename(&temporary, &target)
    })();
    if written.is_err() {
        let _ = fs::remove_file(&temporary); // the first error is the one to report
    }
    written
}

fn read_ledger(bytes: &[u8]) -> Result<Ledger, usize> {
    let mut ledger = Ledger::default();
    if bytes.is_empty() {
        return Ok(ledger);
    }
    let lines = bytes.strip_suffix(b"\n").unwrap_or(bytes).split(|&byte| byte == b'\n');
    for (index, line) in lines.enumerate() {
        read_line(&mut ledger, line).ok_or(index + 1)?;
    }
    Ok(ledger)
}

/// Repeats what created the line, so every rule is checked again by the ledger.
fn read_line(ledger: &mut Ledger, line: &[u8]) -> Option<()> {
    let line = std::str::from_utf8(line).ok()?;
    let (word, rest) = line.split_once(' ')?;
    match word {
        "account" => ledger.open(parse_name(rest)?).ok(),
        "limited" => {
            let (name, floor) = rest.split_once(' ')?;
            ledger.open_limited(parse_name(name)?, parse_floor(floor)?).ok()
        }
        "transfer" => {
            let mut parts = rest.splitn(5, ' ');
            let on = parse_date(parts.next()?)?;
            let from = parts.next()?;
            let to = parts.next()?;
            let amount = parse_amount(parts.next()?)?;
            let note = match parts.next() {
                Some(text) => Some(parse_note(text)?),
                None => None,
            };
            ledger.transfer(from, to, amount, on, note).ok()
        }
        _ => None,
    }
}

fn write_ledger(ledger: &Ledger) -> String {
    let accounts = ledger.accounts.iter().map(|account| (account.id, account_line(account)));
    let transfers = ledger.transfers.iter().map(|transfer| (transfer.id, transfer_line(ledger, transfer)));
    let mut lines: Vec<(usize, String)> = accounts.chain(transfers).collect();
    lines.sort_by_key(|(id, _)| *id);
    lines.into_iter().map(|(_, line)| line + "\n").collect()
}

fn account_line(account: &Account) -> String {
    match account.kind {
        AccountKind::Plain => format!("account {}", account.name),
        AccountKind::Limited { floor } => format!("limited {} {}", account.name, format_money(floor)),
    }
}

fn transfer_line(ledger: &Ledger, transfer: &Transfer) -> String {
    let from = &ledger.account(transfer.from).name;
    let to = &ledger.account(transfer.to).name;
    let line = format!("transfer {} {from} {to} {}", transfer.on, format_money(transfer.amount));
    match &transfer.note {
        Some(note) => format!("{line} {note}"),
        None => line,
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn what_is_read_is_written_back() {
        let text = "account bank\nlimited alice -10.00\ntransfer 2026-02-28 bank alice 5.00\n\
                    account bob\ntransfer 2026-01-01 alice bob 15.00  two  spaces \n";
        assert_eq!(write_ledger(&read_ledger(text.as_bytes()).unwrap()), text);
        assert_eq!(write_ledger(&read_ledger(b"").unwrap()), "");
        assert_eq!(write_ledger(&read_ledger(b"limited a -5\n").unwrap()), "limited a -5.00\n");
    }

    #[test]
    fn the_first_bad_line_is_found() {
        let start = "account a\nlimited b -1.00\n";
        for line in [
            "", "account", "account a", "account b", "account C", "account c ", "limited c", "limited c 1.00",
            "limited c -1.00 ", "Account c", "transfer 2026-01-01 a b", "transfer 2026-01-01 a b 1.00 ",
            "transfer 2026-01-01 a c 1.00", "transfer 2026-01-01 a a 1.00", "transfer 2026-01-01 b a 1.01",
            "transfer 2026-02-30 a b 1.00", "transfer 2026-01-01  a b 1.00", "transfer 2026-01-01 a b 0.00",
            "transfer 2026-01-01 a b 1.00\r", "transfer 2026-01-01 a b 1.00 x\0y",
        ] {
            let text = format!("{start}{line}\nnonsense\n");
            assert_eq!(read_ledger(text.as_bytes()).err(), Some(3), "{line:?}");
        }
        assert_eq!(read_ledger(b"account a\n\xff\n").err(), Some(2));
    }
}
