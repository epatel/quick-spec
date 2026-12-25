"""The command layer: read arguments, call the do, print. Only here do fails become text."""

import errno
import os
import sys
from typing import List, NoReturn, Optional

from ledger_model import (Fail, Ledger, valid_amount, valid_floor, valid_name,
                          valid_note, valid_on)
from ledger_store import (BadFile, StoreError, format_date, format_money, load,
                          parse_date, parse_money, save)

PROGRAM = "ledger"
DEFAULT_FILE = "ledger.txt"
USAGES = {
    "open": "open <name> [--floor <money>]",
    "transfer": "transfer <from> <to> <amount> <date> [note]",
    "balance": "balance [name]",
    "log": "log <name>",
}


class Usage(Exception):
    def __init__(self, command: Optional[str] = None) -> None:
        super().__init__(command)
        self.command = command


def _usage_line(command: Optional[str]) -> str:
    what = USAGES.get(command or "", "open|transfer|balance|log ...")
    return f"usage: {PROGRAM} [--file <path>] {what}"


# --- reading arguments (exit 2), before anything else ---------------------------

def _name(text: str, command: str) -> str:
    if not valid_name(text):
        raise Usage(command)
    return text


def _money(text: str, command: str) -> int:
    value = parse_money(text)
    if value is None:
        raise Usage(command)
    return value


def parse_arguments(args: List[str]) -> tuple:
    """Returns (path, command, arguments) or raises Usage."""
    path = DEFAULT_FILE
    if args and args[0] == "--file":
        if len(args) < 2 or args[1] == "":
            raise Usage()
        path, args = args[1], args[2:]
    if not args or args[0] not in USAGES:
        raise Usage()
    command, rest = args[0], args[1:]

    if command == "open":
        if len(rest) == 1:
            return path, command, (_name(rest[0], command), None)
        if len(rest) == 3 and rest[1] == "--floor":
            floor = _money(rest[2], command)
            if not valid_floor(floor):
                raise Usage(command)
            return path, command, (_name(rest[0], command), floor)
        raise Usage(command)

    if command == "transfer":
        if len(rest) not in (4, 5):
            raise Usage(command)
        source, target = _name(rest[0], command), _name(rest[1], command)
        amount = _money(rest[2], command)
        on = parse_date(rest[3])
        note = rest[4] if len(rest) == 5 else None
        if not valid_amount(amount) or on is None or not valid_on(on) or not valid_note(note):
            raise Usage(command)
        return path, command, (source, target, amount, on, note)

    if command == "balance":
        if len(rest) > 1:
            raise Usage(command)
        return path, command, tuple(_name(r, command) for r in rest)

    # log
    if len(rest) != 1:
        raise Usage(command)
    return path, command, (_name(rest[0], command),)


# --- running ------------------------------------------------------------------

def balance_lines(ledger: Ledger, name: Optional[str]) -> List[str]:
    if name is not None:
        return [format_money(ledger.find(name).balance)]
    accounts = sorted(ledger.accounts, key=lambda a: a.name)
    if not accounts:
        return []
    balances = [format_money(a.balance) for a in accounts]
    name_width = max(len(a.name) for a in accounts)
    balance_width = max(len(b) for b in balances)
    return [f"{a.name.ljust(name_width)} {b.rjust(balance_width)}"
            for a, b in zip(accounts, balances)]


def log_lines(ledger: Ledger, name: str) -> List[str]:
    account = ledger.find(name)
    lines = []
    so_far = 0
    for t in ledger.log(account):
        going_out = t.transfer_from is account
        other = t.to if going_out else t.transfer_from
        change = -t.amount if going_out else t.amount
        so_far += change
        lines.append(f"{format_date(t.on)} {other.name} {format_money(change)} {format_money(so_far)}")
    return lines


def run(command: str, arguments: tuple, path: str) -> List[str]:
    """Runs one command; returns the lines to print."""
    ledger = load(path)
    if command == "open":
        name, floor = arguments
        if floor is None:
            ledger.open(name)
        else:
            ledger.open_limited(name, floor)
        save(path, ledger)
        return []
    if command == "transfer":
        ledger.transfer(*arguments)
        save(path, ledger)
        return []
    if command == "balance":
        return balance_lines(ledger, arguments[0] if arguments else None)
    return log_lines(ledger, arguments[0])


def _print(lines: List[str]) -> None:
    if not lines:
        return
    if sys.stdout is None:  # standard output was closed before the start
        raise StoreError(os.strerror(errno.EBADF))
    try:
        sys.stdout.write("".join(line + "\n" for line in lines))
        sys.stdout.flush()
    except OSError as error:
        # Stop Python from trying, and complaining, again at exit.
        try:
            devnull = os.open(os.devnull, os.O_WRONLY)
            os.dup2(devnull, sys.stdout.fileno())
            os.close(devnull)
        except (OSError, ValueError):
            pass
        raise StoreError(error.strerror or str(error)) from error


def _exit(status: int, message: str) -> NoReturn:
    if sys.stderr is not None:
        try:
            sys.stderr.write(message + "\n")
            sys.stderr.flush()
        except OSError:
            pass
    sys.exit(status)


def _arguments() -> List[str]:
    """The arguments as given, bytes that are not UTF-8 kept, for the checks to refuse."""
    return [os.fsencode(a).decode("utf-8", "surrogateescape") for a in sys.argv[1:]]


def main() -> None:
    try:
        path, command, arguments = parse_arguments(_arguments())
    except Usage as usage:
        _exit(2, _usage_line(usage.command))
    try:
        _print(run(command, arguments, path))
    except Fail as fail:
        _exit(1, f"error {fail.code}: {fail.message}")
    except BadFile as bad:
        _exit(3, f"error bad_file: line {bad.line}")
    except StoreError as error:
        _exit(4, f"error io: {error.reason}")
    sys.exit(0)
