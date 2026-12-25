"""How values and the ledger look as text, and the store file."""

import datetime
import os
import re
import tempfile
from typing import Optional

from ledger_model import (Account, Fail, Ledger, Limited, Transfer, valid_amount,
                          valid_floor, valid_name, valid_note, valid_on)

MONEY_PATTERN = re.compile(r"-?[0-9]+(\.[0-9]{2})?")
DATE_PATTERN = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")
ENCODING = "utf-8"
ERRORS = "surrogateescape"  # bytes that are not UTF-8 get through reading, so that the right line is reported
MONEY_DIGITS = 18  # far more than any limit allows; Python itself refuses to convert thousands of digits


class StoreError(Exception):
    """The store cannot be read or written; reason is in the system's own words."""

    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


class BadFile(Exception):
    """A stored line is malformed or breaks a constraint or rule."""

    def __init__(self, line: int) -> None:
        super().__init__(f"line {line}")
        self.line = line


# --- values -------------------------------------------------------------------

def parse_money(text: str) -> Optional[int]:
    """'-12.50' or '12' to cents; None if the text is not money."""
    if MONEY_PATTERN.fullmatch(text) is None:
        return None
    negative = text.startswith("-")
    whole, _, cents = text.lstrip("-").partition(".")
    whole = whole.lstrip("0") or "0"
    if len(whole) > MONEY_DIGITS:
        return None
    value = int(whole) * 100 + int(cents or "0")
    return -value if negative else value


def format_money(cents: int) -> str:
    sign = "-" if cents < 0 else ""
    whole, part = divmod(abs(cents), 100)
    return f"{sign}{whole}.{part:02d}"


def parse_date(text: str) -> Optional[datetime.date]:
    if DATE_PATTERN.fullmatch(text) is None:
        return None
    try:
        return datetime.date(int(text[0:4]), int(text[5:7]), int(text[8:10]))
    except ValueError:
        return None


def format_date(on: datetime.date) -> str:
    return f"{on.year:04d}-{on.month:02d}-{on.day:02d}"


# --- lines ----------------------------------------------------------------------

def format_line(entry: object) -> str:
    if isinstance(entry, Limited):
        return f"limited {entry.name} {format_money(entry.floor)}"
    if isinstance(entry, Account):
        return f"account {entry.name}"
    assert isinstance(entry, Transfer)
    line = (f"transfer {format_date(entry.on)} {entry.transfer_from.name} "
            f"{entry.to.name} {format_money(entry.amount)}")
    return line if entry.note is None else f"{line} {entry.note}"


def load_line(ledger: Ledger, line: str) -> bool:
    """Replay one stored line through the dos; False if it is malformed or breaks a constraint."""
    kind, _, rest = line.partition(" ")
    if kind == "account":
        if not valid_name(rest):
            return False
        ledger.open(rest)
        return True
    if kind == "limited":
        parts = rest.split(" ")
        if len(parts) != 2:
            return False
        floor = parse_money(parts[1])
        if not valid_name(parts[0]) or floor is None or not valid_floor(floor):
            return False
        ledger.open_limited(parts[0], floor)
        return True
    if kind == "transfer":
        parts = rest.split(" ", 4)
        if len(parts) < 4:
            return False
        on = parse_date(parts[0])
        amount = parse_money(parts[3])
        note = parts[4] if len(parts) == 5 else None
        if (on is None or not valid_on(on) or not valid_name(parts[1])
                or not valid_name(parts[2]) or amount is None
                or not valid_amount(amount) or not valid_note(note)):
            return False
        ledger.transfer(parts[1], parts[2], amount, on, note)
        return True
    return False


def parse_ledger(text: str) -> Ledger:
    ledger = Ledger()
    lines = text.split("\n")
    if lines[-1] == "":
        lines.pop()  # the newline after the last line
    for number, line in enumerate(lines, start=1):
        try:
            ok = load_line(ledger, line)
        except Fail:  # a duplicate name, an unknown account, or a broken rule
            ok = False
        if not ok:
            raise BadFile(number)
    return ledger


def format_ledger(ledger: Ledger) -> str:
    return "".join(format_line(entry) + "\n" for entry in ledger.entries())


# --- the file ---------------------------------------------------------------------

def _reason(error: OSError) -> str:
    return error.strerror or str(error)


def load(path: str) -> Ledger:
    """No file is an empty ledger."""
    try:
        with open(os.path.realpath(path), "rb") as file:
            data = file.read()
    except FileNotFoundError:
        return Ledger()
    except OSError as error:
        raise StoreError(_reason(error)) from error
    return parse_ledger(data.decode(ENCODING, ERRORS))


def save(path: str, ledger: Ledger) -> None:
    """Replace the file as a whole, or leave it as it was."""
    target = os.path.realpath(path)
    data = format_ledger(ledger).encode(ENCODING, ERRORS)
    try:
        mode = _writable_mode(target)
        fd, temporary = tempfile.mkstemp(dir=os.path.dirname(target),
                                         prefix="." + os.path.basename(target) + ".")
    except OSError as error:
        raise StoreError(_reason(error)) from error
    try:
        with os.fdopen(fd, "wb") as file:
            file.write(data)
            file.flush()
            os.fsync(file.fileno())
        os.chmod(temporary, mode)
        os.replace(temporary, target)
    except OSError as error:
        try:
            os.unlink(temporary)
        except OSError:
            pass
        raise StoreError(_reason(error)) from error


def _writable_mode(target: str) -> int:
    """The mode for the new file; raises if an existing file may not be written."""
    try:
        status = os.stat(target)
    except FileNotFoundError:
        umask = os.umask(0)
        os.umask(umask)
        return 0o666 & ~umask
    os.close(os.open(target, os.O_WRONLY | os.O_NONBLOCK))
    return status.st_mode & 0o7777
