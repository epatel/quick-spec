//! The command layer: reads arguments, calls the ledger, and puts results and errors into text.

use crate::ledger::{Fail, Ledger};
use crate::store::{self, LoadError};
use crate::values::{format_money, parse_amount, parse_date, parse_floor, parse_name, parse_note};
use crate::values::{Cents, Date};
use std::ffi::OsString;
use std::fmt;
use std::io;
use std::path::PathBuf;

const OPEN: &str = "open <name> [--floor <money>]";
const TRANSFER: &str = "transfer <from> <to> <amount> <date> [note]";
const BALANCE: &str = "balance [name]";
const LOG: &str = "log <name>";
const ANY: &str = "open | transfer | balance | log";

/// A command with arguments that are all well formed.
enum Command<'a> {
    Open { name: &'a str, floor: Option<Cents> },
    Transfer { from: &'a str, to: &'a str, amount: Cents, on: Date, note: Option<&'a str> },
    Balance { name: &'a str },
    Balances,
    Log { name: &'a str },
}

#[derive(Debug)]
pub enum Error {
    Fail(Fail),
    /// Holds the form the arguments should have had.
    Usage(&'static str),
    BadLine(usize),
    Io(io::Error),
}

/// Runs one command and returns what it prints.
pub fn run(args: Vec<OsString>) -> Result<String, Error> {
    let (path, words) = split_file_option(args)?;
    let words: Vec<&str> = words.iter().map(String::as_str).collect();
    let command = read_command(&words)?;

    let mut ledger = store::load(&path)?;
    match command {
        Command::Open { name, floor: None } => ledger.open(name)?,
        Command::Open { name, floor: Some(floor) } => ledger.open_limited(name, floor)?,
        Command::Transfer { from, to, amount, on, note } => ledger.transfer(from, to, amount, on, note)?,
        Command::Balance { name } => {
            return Ok(format!("{}\n", format_money(ledger.account_named(name)?.balance)));
        }
        Command::Balances => return Ok(print_balances(&ledger)),
        Command::Log { name } => return print_log(&ledger, name),
    }
    store::save(&ledger, &path)?;
    Ok(String::new())
}

/// The option comes before the command. A path may be any bytes; the other arguments are text.
fn split_file_option(mut args: Vec<OsString>) -> Result<(PathBuf, Vec<String>), Error> {
    let mut path = PathBuf::from("ledger.txt");
    if args.first().is_some_and(|arg| arg == "--file") {
        if args.len() < 2 || args[1].is_empty() {
            return Err(Error::Usage(ANY));
        }
        path = PathBuf::from(args.drain(..2).nth(1).unwrap_or_default());
    }
    let command = args.first().and_then(|arg| arg.to_str()).map_or(ANY, usage_of);
    let words: Result<Vec<String>, OsString> = args.into_iter().map(OsString::into_string).collect();
    Ok((path, words.map_err(|_| Error::Usage(command))?))
}

fn read_command<'a>(words: &[&'a str]) -> Result<Command<'a>, Error> {
    let usage = words.first().map_or(ANY, |word| usage_of(word));
    parse_command(words).ok_or(Error::Usage(usage))
}

/// Arguments count by position only, since "--floor" is also a valid account name.
fn parse_command<'a>(words: &[&'a str]) -> Option<Command<'a>> {
    Some(match *words {
        ["open", name] => Command::Open { name: parse_name(name)?, floor: None },
        ["open", name, "--floor", floor] => {
            Command::Open { name: parse_name(name)?, floor: Some(parse_floor(floor)?) }
        }
        ["transfer", from, to, amount, on] => parse_transfer(from, to, amount, on, None)?,
        ["transfer", from, to, amount, on, note] => parse_transfer(from, to, amount, on, Some(parse_note(note)?))?,
        ["balance"] => Command::Balances,
        ["balance", name] => Command::Balance { name: parse_name(name)? },
        ["log", name] => Command::Log { name: parse_name(name)? },
        _ => return None,
    })
}

fn parse_transfer<'a>(
    from: &'a str,
    to: &'a str,
    amount: &str,
    on: &str,
    note: Option<&'a str>,
) -> Option<Command<'a>> {
    Some(Command::Transfer {
        from: parse_name(from)?,
        to: parse_name(to)?,
        amount: parse_amount(amount)?,
        on: parse_date(on)?,
        note,
    })
}

fn usage_of(command: &str) -> &'static str {
    match command {
        "open" => OPEN,
        "transfer" => TRANSFER,
        "balance" => BALANCE,
        "log" => LOG,
        _ => ANY,
    }
}

fn print_balances(ledger: &Ledger) -> String {
    let mut rows: Vec<(&str, String)> =
        ledger.accounts.iter().map(|account| (account.name.as_str(), format_money(account.balance))).collect();
    rows.sort();
    let name_width = rows.iter().map(|(name, _)| name.len()).max().unwrap_or(0);
    let balance_width = rows.iter().map(|(_, balance)| balance.len()).max().unwrap_or(0);
    rows.iter().map(|(name, balance)| format!("{name:<name_width$} {balance:>balance_width$}\n")).collect()
}

fn print_log(ledger: &Ledger, name: &str) -> Result<String, Error> {
    let log = ledger.log(ledger.account_named(name)?);
    let lines = log.iter().map(|entry| {
        let (change, balance) = (format_money(entry.change), format_money(entry.balance_so_far));
        format!("{} {} {change} {balance}\n", entry.on, entry.other.name)
    });
    Ok(lines.collect())
}

impl Error {
    pub fn exit_status(&self) -> u8 {
        match self {
            Error::Fail(_) => 1,
            Error::Usage(_) => 2,
            Error::BadLine(_) => 3,
            Error::Io(_) => 4,
        }
    }
}

impl fmt::Display for Error {
    fn fmt(&self, f: &mut fmt::Formatter) -> fmt::Result {
        match self {
            Error::Fail(Fail::Exists { name }) => write!(f, "error exists: Account {name} already exists"),
            Error::Fail(Fail::UnknownAccount { name }) => write!(f, "error unknown_account: No account named {name}"),
            Error::Fail(Fail::SameAccount) => write!(f, "error same_account: Cannot transfer to the same account"),
            Error::Fail(Fail::TooLow { from }) => write!(f, "error too_low: Not enough money in {from}"),
            Error::Usage(form) => write!(f, "usage: ledger [--file <path>] {form}"),
            Error::BadLine(line) => write!(f, "error bad_file: line {line}"),
            Error::Io(error) => write!(f, "error io: {error}"),
        }
    }
}

impl From<Fail> for Error {
    fn from(fail: Fail) -> Self {
        Error::Fail(fail)
    }
}

impl From<io::Error> for Error {
    fn from(error: io::Error) -> Self {
        Error::Io(error)
    }
}

impl From<LoadError> for Error {
    fn from(error: LoadError) -> Self {
        match error {
            LoadError::BadLine(line) => Error::BadLine(line),
            LoadError::Io(error) => Error::Io(error),
        }
    }
}
