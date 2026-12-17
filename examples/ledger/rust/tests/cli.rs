//! Runs the built program the way a user would. `cargo test` runs everything.

use std::fs;
use std::path::PathBuf;
use std::process::{Command, Stdio};

/// A directory of its own for one test, removed afterwards.
struct Desk(PathBuf);

impl Desk {
    fn new(test: &str) -> Desk {
        let path = std::env::temp_dir().join(format!("ledger-{}-{test}", std::process::id()));
        fs::create_dir_all(&path).unwrap();
        Desk(path)
    }

    /// Exit status, standard output, standard error.
    fn ledger(&self, args: &[&str]) -> (i32, String, String) {
        let output = Command::new(env!("CARGO_BIN_EXE_ledger")).args(args).current_dir(&self.0).output().unwrap();
        let text = |bytes| String::from_utf8(bytes).unwrap();
        (output.status.code().unwrap(), text(output.stdout), text(output.stderr))
    }

    fn ok(&self, args: &[&str]) -> String {
        let (status, stdout, stderr) = self.ledger(args);
        assert_eq!((status, stderr.as_str()), (0, ""), "{args:?}");
        stdout
    }

    fn fails(&self, args: &[&str], status: i32, message: &str) {
        assert_eq!(self.ledger(args), (status, String::new(), format!("{message}\n")), "{args:?}");
    }

    fn file(&self) -> PathBuf {
        self.0.join("ledger.txt")
    }
}

impl Drop for Desk {
    fn drop(&mut self) {
        let _ = fs::remove_dir_all(&self.0);
    }
}

#[test]
fn a_whole_story() {
    let desk = Desk::new("story");
    assert_eq!(desk.ok(&["balance"]), "");
    assert!(!desk.file().exists());

    assert_eq!(desk.ok(&["open", "bank"]), "");
    assert_eq!(desk.ok(&["open", "alice", "--floor", "-10"]), "");
    assert_eq!(desk.ok(&["transfer", "bank", "alice", "100", "2026-02-28", "pay  day "]), "");
    desk.ok(&["open", "bo"]);
    desk.ok(&["transfer", "alice", "bo", "12.50", "2026-01-31"]);
    let stored = "account bank\nlimited alice -10.00\ntransfer 2026-02-28 bank alice 100.00 pay  day \n\
                  account bo\ntransfer 2026-01-31 alice bo 12.50\n";
    assert_eq!(fs::read_to_string(desk.file()).unwrap(), stored);

    assert_eq!(desk.ok(&["balance", "alice"]), "87.50\n");
    assert_eq!(desk.ok(&["balance"]), "alice   87.50\nbank  -100.00\nbo      12.50\n");
    assert_eq!(desk.ok(&["log", "alice"]), "2026-01-31 bo -12.50 -12.50\n2026-02-28 bank 100.00 87.50\n");

    desk.fails(&["open", "bo"], 1, "error exists: Account bo already exists");
    desk.fails(&["balance", "zed"], 1, "error unknown_account: No account named zed");
    desk.fails(&["log", "zed"], 1, "error unknown_account: No account named zed");
    desk.fails(&["transfer", "bo", "bo", "1", "2026-01-01"], 1, "error same_account: Cannot transfer to the same account");
    desk.fails(&["transfer", "alice", "bo", "97.51", "2026-01-01"], 1, "error too_low: Not enough money in alice");
    assert_eq!(fs::read_to_string(desk.file()).unwrap(), stored);
    assert_eq!(fs::read_dir(&desk.0).unwrap().count(), 1, "no temporary file is left");
}

#[test]
fn bad_arguments_are_found_before_a_bad_file() {
    let desk = Desk::new("usage");
    fs::write(desk.file(), "account a\nnonsense\n").unwrap();
    let cases: [(&[&str], &str); 12] = [
        (&[], "open | transfer | balance | log"),
        (&["close", "a"], "open | transfer | balance | log"),
        (&["--file"], "open | transfer | balance | log"),
        (&["open"], "open <name> [--floor <money>]"),
        (&["open", "A"], "open <name> [--floor <money>]"),
        (&["open", "a", "--floor"], "open <name> [--floor <money>]"),
        (&["open", "a", "--floor", "0.01"], "open <name> [--floor <money>]"),
        (&["transfer", "a", "b", "0", "2026-01-01"], "transfer <from> <to> <amount> <date> [note]"),
        (&["transfer", "a", "b", "1", "2026-02-29"], "transfer <from> <to> <amount> <date> [note]"),
        (&["transfer", "a", "b", "1", "2026-01-01", ""], "transfer <from> <to> <amount> <date> [note]"),
        (&["balance", "a", "b"], "balance [name]"),
        (&["log", "a", "--file", "x"], "log <name>"),
    ];
    for (args, form) in cases {
        desk.fails(args, 2, &format!("usage: ledger [--file <path>] {form}"));
    }
    for args in [&["open", "b"][..], &["balance"], &["log", "zed"]] {
        desk.fails(args, 3, "error bad_file: line 2");
    }
    assert_eq!(fs::read_to_string(desk.file()).unwrap(), "account a\nnonsense\n");
}

#[test]
fn another_file() {
    let desk = Desk::new("file");
    desk.ok(&["--file", "other.txt", "open", "a"]);
    assert!(!desk.file().exists());
    assert_eq!(desk.ok(&["--file", "other.txt", "balance"]), "a 0.00\n");
}

#[test]
fn files_that_cannot_be_used() {
    let desk = Desk::new("io");
    for args in [&["--file", ".", "balance"][..], &["--file", "no/such", "open", "a"]] {
        let (status, stdout, stderr) = desk.ledger(args);
        assert_eq!((status, stdout.as_str()), (4, ""), "{args:?}");
        assert!(stderr.starts_with("error io: "), "{stderr}");
    }
}

#[test]
fn output_that_cannot_be_written() {
    let desk = Desk::new("output");
    desk.ok(&["open", "a"]);
    let (reader, broken_pipe) = std::io::pipe().unwrap();
    drop(reader);
    let read_only = fs::File::open("/dev/null").unwrap();
    for stdout in [Stdio::from(broken_pipe), Stdio::from(read_only)] {
        let output = Command::new(env!("CARGO_BIN_EXE_ledger"))
            .arg("balance")
            .current_dir(&desk.0)
            .stdout(stdout)
            .stderr(Stdio::piped())
            .output()
            .unwrap();
        assert_eq!(output.status.code(), Some(4));
        assert!(output.stderr.starts_with(b"error io: "));
    }
}

#[test]
fn a_locked_file_is_not_replaced() {
    let desk = Desk::new("locked");
    desk.ok(&["open", "a"]);
    let mut permissions = fs::metadata(desk.file()).unwrap().permissions();
    permissions.set_readonly(true);
    fs::set_permissions(desk.file(), permissions).unwrap();

    let (status, stdout, stderr) = desk.ledger(&["open", "b"]);
    assert_eq!((status, stdout.as_str()), (4, ""));
    assert!(stderr.starts_with("error io: "), "{stderr}");
    assert_eq!(desk.ok(&["balance"]), "a 0.00\n");
    assert_eq!(fs::read_dir(&desk.0).unwrap().count(), 1, "no temporary file is left");
}
