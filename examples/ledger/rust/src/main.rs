//! Moving money between accounts, as a command line program.

mod commands;
mod ledger;
mod store;
mod values;

use std::fs::File;
use std::io::Write;
use std::os::fd::AsFd;
use std::process::ExitCode;

fn main() -> ExitCode {
    let args = std::env::args_os().skip(1).collect();
    match commands::run(args).and_then(|output| print(&output)) {
        Ok(()) => ExitCode::SUCCESS,
        Err(error) => {
            // Nothing is left to tell if standard error is closed too.
            let _ = writeln!(std::io::stderr(), "{error}");
            ExitCode::from(error.exit_status())
        }
    }
}

/// Writes through a plain file, because `Stdout` hides the error of a descriptor that cannot be written.
fn print(output: &str) -> Result<(), commands::Error> {
    if output.is_empty() {
        return Ok(());
    }
    let mut stdout = File::from(std::io::stdout().as_fd().try_clone_to_owned()?);
    Ok(stdout.write_all(output.as_bytes())?)
}
